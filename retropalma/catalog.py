import hashlib
from pathlib import Path
import sqlite3

from .fixture import DOCUMENTS, PROPOSALS


def initialize(workspace: Path) -> None:
    (workspace / 'blobs').mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(workspace / 'catalog.sqlite3')
    try:
        db.executescript('''
            CREATE TABLE IF NOT EXISTS job (
                id INTEGER PRIMARY KEY, area TEXT NOT NULL, year_from INTEGER NOT NULL,
                year_to INTEGER NOT NULL, objective TEXT NOT NULL, status TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS job_event (
                id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES job(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS job_execution (
                job_id INTEGER PRIMARY KEY REFERENCES job(id),
                limits TEXT NOT NULL, usage TEXT NOT NULL, pending TEXT
            );
            CREATE TABLE IF NOT EXISTS source (name TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS evidence (
                id TEXT PRIMARY KEY, description TEXT NOT NULL,
                year_from INTEGER, year_to INTEGER, coverage TEXT,
                rights TEXT NOT NULL, sha256 TEXT UNIQUE,
                CHECK ((rights = 'reference_only' AND sha256 IS NULL)
                    OR (rights = 'cleared' AND sha256 IS NOT NULL))
            );
            CREATE TABLE IF NOT EXISTS acquisition (
                evidence_id TEXT NOT NULL REFERENCES evidence(id),
                source TEXT NOT NULL REFERENCES source(name), url TEXT NOT NULL,
                acquired_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (evidence_id, source, url)
            );
            CREATE TABLE IF NOT EXISTS proposal (
                id TEXT PRIMARY KEY, claim TEXT NOT NULL, justification TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
            );
            CREATE TABLE IF NOT EXISTS job_proposal (
                job_id INTEGER NOT NULL REFERENCES job(id),
                proposal_id TEXT PRIMARY KEY REFERENCES proposal(id)
            );
            CREATE TABLE IF NOT EXISTS proposal_evidence (
                proposal_id TEXT NOT NULL REFERENCES proposal(id),
                evidence_id TEXT NOT NULL REFERENCES evidence(id),
                PRIMARY KEY (proposal_id, evidence_id)
            );
            CREATE TABLE IF NOT EXISTS review_decision (
                id INTEGER PRIMARY KEY,
                proposal_id TEXT NOT NULL REFERENCES proposal(id),
                action TEXT NOT NULL CHECK (action IN
                    ('accepted', 'corrected', 'rejected', 'unresolvable')),
                reason TEXT NOT NULL, corrected_claim TEXT, confidence TEXT, uncertainty TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CHECK ((action = 'corrected' AND corrected_claim IS NOT NULL)
                    OR (action != 'corrected' AND corrected_claim IS NULL))
            );
            CREATE TABLE IF NOT EXISTS research_snapshot (
                id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES job(id),
                version INTEGER NOT NULL, created_at TEXT NOT NULL, crs TEXT NOT NULL,
                sha256 TEXT NOT NULL UNIQUE, path TEXT NOT NULL UNIQUE,
                report_path TEXT NOT NULL UNIQUE, UNIQUE(job_id, version)
            );
        ''')
    finally:
        db.close()


def import_documents(db: sqlite3.Connection, workspace: Path) -> None:
    """Import only evidence, within the caller's transaction."""
    for doc in DOCUMENTS:
        digest = None
        if doc.rights == 'cleared' and doc.original is not None:
            data = doc.original.encode('utf-8')
            digest = hashlib.sha256(data).hexdigest()
            blob = workspace / 'blobs' / digest
            if blob.exists():
                if blob.read_bytes() != data:
                    raise ValueError(f'Contenido dañado: {digest}')
            else:
                with blob.open('xb') as output:
                    output.write(data)
        existing = db.execute('SELECT id FROM evidence WHERE sha256 = ? OR '
                              '(id = ? AND sha256 IS NULL AND ? IS NULL)',
                              (digest, doc.id, digest)).fetchone()
        evidence_id = existing['id'] if existing else doc.id
        if not existing:
            db.execute('INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (doc.id, doc.description, *(doc.years or (None, None)),
                        doc.coverage, doc.rights, digest))
        db.execute('INSERT OR IGNORE INTO source VALUES (?)', (doc.source,))
        db.execute('''
            INSERT INTO acquisition(evidence_id, source, url) VALUES (?, ?, ?)
            ON CONFLICT(evidence_id, source, url) DO NOTHING
        ''', (evidence_id, doc.source, doc.url))


def import_fixture(db: sqlite3.Connection, workspace: Path) -> None:
    with db:
        import_documents(db, workspace)
        for proposal_id, claim, reason, references in PROPOSALS:
            db.execute('INSERT INTO proposal(id, claim, justification) VALUES (?, ?, ?) '
                       'ON CONFLICT(id) DO NOTHING', (proposal_id, claim, reason))
            db.executemany('INSERT OR IGNORE INTO proposal_evidence VALUES (?, ?)',
                           [(proposal_id, ref) for ref in references])


def list_evidence(db: sqlite3.Connection) -> list[dict[str, object]]:
    return [dict(row) for row in db.execute(
        'SELECT id, description, rights, sha256 FROM evidence ORDER BY id')]


def show_evidence(db: sqlite3.Connection, evidence_id: str) -> dict[str, object]:
    row = db.execute('SELECT * FROM evidence WHERE id = ?', (evidence_id,)).fetchone()
    if row is None:
        raise ValueError(f'Evidencia no encontrada: {evidence_id}')
    item = dict(row)
    years = [item.pop('year_from'), item.pop('year_to')]
    item['years'] = None if years == [None, None] else years
    item['acquisitions'] = [dict(a) for a in db.execute('''
        SELECT source, url, acquired_at FROM acquisition
        WHERE evidence_id = ? ORDER BY source, url
    ''', (evidence_id,))]
    item['proposals'] = [show_proposal(db, row[0]) for row in db.execute(
        'SELECT proposal_id FROM proposal_evidence WHERE evidence_id = ? ORDER BY proposal_id',
        (evidence_id,))]
    return item


def show_proposal(db: sqlite3.Connection, proposal_id: str) -> dict[str, object]:
    proposal = db.execute('SELECT * FROM proposal WHERE id = ?', (proposal_id,)).fetchone()
    refs = db.execute('SELECT evidence_id FROM proposal_evidence '
                      'WHERE proposal_id = ? ORDER BY evidence_id', (proposal_id,))
    decisions = db.execute('''
        SELECT id, action, reason, corrected_claim, confidence, uncertainty, created_at
        FROM review_decision WHERE proposal_id = ? ORDER BY id
    ''', (proposal_id,))
    return {**dict(proposal), 'evidence': [ref[0] for ref in refs],
            'decisions': [dict(decision) for decision in decisions]}
