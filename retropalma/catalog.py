import hashlib
import json
from pathlib import Path
import sqlite3

from .fixture import DOCUMENTS, PROPOSALS, Document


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
            CREATE TABLE IF NOT EXISTS candidate (
                id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL REFERENCES job(id),
                provider TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL,
                origin TEXT NOT NULL, evidence_id TEXT REFERENCES evidence(id),
                reused INTEGER NOT NULL DEFAULT 0, UNIQUE(job_id, provider, url, origin)
            );
            CREATE TABLE IF NOT EXISTS candidate_metadata (
                candidate_id INTEGER PRIMARY KEY REFERENCES candidate(id), payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS evidence_restriction (
                evidence_id TEXT PRIMARY KEY REFERENCES evidence(id),
                kind TEXT NOT NULL CHECK (kind IN ('private', 'restricted', 'unknown', 'reference_only')),
                reason TEXT NOT NULL
            );
            CREATE VIEW IF NOT EXISTS catalog_evidence AS
                SELECT e.id, e.description, e.year_from, e.year_to, e.coverage, e.sha256,
                       COALESCE(r.kind, e.rights) AS rights, r.reason AS restriction
                FROM evidence e LEFT JOIN evidence_restriction r ON e.id = r.evidence_id;
            CREATE VIEW IF NOT EXISTS reusable_evidence AS
                SELECT * FROM catalog_evidence WHERE rights = 'cleared' AND sha256 IS NOT NULL;
            CREATE TABLE IF NOT EXISTS transfer_grant (
                job_id INTEGER NOT NULL REFERENCES job(id),
                evidence_id TEXT NOT NULL REFERENCES evidence(id), sha256 TEXT NOT NULL,
                PRIMARY KEY (job_id, evidence_id)
            );
            CREATE TABLE IF NOT EXISTS acquisition (
                evidence_id TEXT NOT NULL REFERENCES evidence(id),
                source TEXT NOT NULL REFERENCES source(name), url TEXT NOT NULL,
                acquired_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (evidence_id, source, url)
            );
            CREATE TABLE IF NOT EXISTS map_crop (
                candidate_id INTEGER PRIMARY KEY REFERENCES candidate(id),
                evidence_id TEXT NOT NULL REFERENCES evidence(id),
                acquired_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL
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
            CREATE TABLE IF NOT EXISTS manual_proposal (
                proposal_id TEXT PRIMARY KEY REFERENCES proposal(id), payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS visual_proposal (
                proposal_id TEXT PRIMARY KEY REFERENCES proposal(id), payload TEXT NOT NULL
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
        with db:
            for doc in DOCUMENTS:
                if doc.restriction:
                    db.execute('''
                        INSERT OR IGNORE INTO evidence_restriction
                        SELECT id, rights, ? FROM evidence WHERE id = ? AND rights = 'reference_only'
                    ''', (doc.restriction, doc.id))
    finally:
        db.close()


def store_blob(workspace: Path, original: str | bytes) -> str:
    data = original.encode('utf-8') if isinstance(original, str) else original
    digest = hashlib.sha256(data).hexdigest()
    blob = workspace / 'blobs' / digest
    if blob.exists():
        if blob.read_bytes() != data:
            raise ValueError(f'Contenido dañado: {digest}')
    else:
        with blob.open('xb') as output:
            output.write(data)
    return digest


def import_documents(db: sqlite3.Connection, workspace: Path, *,
                     documents: tuple[Document, ...] = DOCUMENTS) -> None:
    """Import only evidence, within the caller's transaction."""
    for doc in documents:
        if doc.rights == 'cleared' and doc.restriction:
            raise ValueError('Una Evidencia con restricciones no puede declararse autorizada')
        digest = None
        if doc.rights == 'cleared' and doc.original is not None:
            digest = store_blob(workspace, doc.original)
        existing = db.execute('SELECT id FROM evidence WHERE sha256 = ? OR '
                              '(id = ? AND sha256 IS NULL AND ? IS NULL)',
                              (digest, doc.id, digest)).fetchone()
        evidence_id = existing['id'] if existing else doc.id
        if not existing:
            db.execute('INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (doc.id, doc.description, *(doc.years or (None, None)),
                        doc.coverage, doc.rights, digest))
        if doc.restriction:
            db.execute('INSERT OR IGNORE INTO evidence_restriction VALUES (?, ?, ?)',
                       (evidence_id, doc.rights, doc.restriction))
        db.execute('INSERT OR IGNORE INTO source VALUES (?)', (doc.source,))
        db.execute('''
            INSERT INTO acquisition(evidence_id, source, url) VALUES (?, ?, ?)
            ON CONFLICT(evidence_id, source, url) DO NOTHING
        ''', (evidence_id, doc.source, doc.url))


def import_fixture(db: sqlite3.Connection, workspace: Path) -> None:
    with db:
        import_documents(db, workspace)
        for proposal_id, claim, reason, references in PROPOSALS:
            if not all(reusable(db, ref) for ref in references):
                continue
            db.execute('INSERT INTO proposal(id, claim, justification) VALUES (?, ?, ?) '
                       'ON CONFLICT(id) DO NOTHING', (proposal_id, claim, reason))
            db.executemany('INSERT OR IGNORE INTO proposal_evidence VALUES (?, ?)',
                           [(proposal_id, ref) for ref in references])


RESTRICTIONS = ('private', 'restricted', 'unknown')


def restrict(db: sqlite3.Connection, evidence_id: str, kind: str, reason: str) -> None:
    if kind not in RESTRICTIONS or not reason.strip():
        raise ValueError('La restricción requiere una categoría y un motivo')
    with db:
        db.execute('BEGIN IMMEDIATE')
        if not reusable(db, evidence_id):
            raise ValueError(f'Evidencia inexistente o ya restringida: {evidence_id}')
        db.execute('INSERT INTO evidence_restriction VALUES (?, ?, ?)',
                   (evidence_id, kind, reason.strip()))


def reusable(db: sqlite3.Connection, evidence_id: str) -> sqlite3.Row | None:
    row: sqlite3.Row | None = db.execute('SELECT * FROM reusable_evidence WHERE id = ?',
                                         (evidence_id,)).fetchone()
    return row


def list_evidence(db: sqlite3.Connection) -> list[dict[str, object]]:
    return [dict(row) for row in db.execute(
        'SELECT id, description, rights, sha256 FROM catalog_evidence ORDER BY id')]


def show_evidence(db: sqlite3.Connection, evidence_id: str) -> dict[str, object]:
    row = db.execute('SELECT * FROM catalog_evidence WHERE id = ?', (evidence_id,)).fetchone()
    if row is None:
        raise ValueError(f'Evidencia no encontrada: {evidence_id}')
    item = dict(row)
    years = [item.pop('year_from'), item.pop('year_to')]
    item['years'] = None if years == [None, None] else years
    item['acquisitions'] = [dict(a) for a in db.execute('''
        SELECT source, url, acquired_at FROM acquisition
        WHERE evidence_id = ? ORDER BY source, url
    ''', (evidence_id,))]
    crops = [dict(json.loads(c['payload']), acquired_at=c['acquired_at']) for c in db.execute(
        'SELECT * FROM map_crop WHERE evidence_id = ? ORDER BY candidate_id', (evidence_id,))]
    if crops:
        item['crops'] = crops
    item['proposals'] = [show_proposal(db, row[0]) for row in db.execute(
        'SELECT proposal_id FROM proposal_evidence WHERE evidence_id = ? ORDER BY proposal_id',
        (evidence_id,))]
    return item


def show_proposal(db: sqlite3.Connection, proposal_id: str) -> dict[str, object]:
    from . import manual, visual_access
    try:
        detail = manual.checked(db, proposal_id)
        visual = visual_access.checked(db, proposal_id)
    except (ValueError, OSError) as error:
        return {'id': proposal_id, 'unavailable': str(error)}
    proposal = db.execute('SELECT * FROM proposal WHERE id = ?', (proposal_id,)).fetchone()
    refs = db.execute('SELECT evidence_id FROM proposal_evidence '
                      'WHERE proposal_id = ? ORDER BY evidence_id', (proposal_id,))
    decisions = db.execute('''
        SELECT id, action, reason, corrected_claim, confidence, uncertainty, created_at
        FROM review_decision WHERE proposal_id = ? ORDER BY id
    ''', (proposal_id,))
    return {**dict(proposal), **({'manual': detail} if detail else {}),
            **({'visual': visual} if visual else {}), 'evidence': [ref[0] for ref in refs],
            'decisions': [dict(decision) for decision in decisions]}
