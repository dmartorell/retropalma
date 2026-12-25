"""Human-authored interpretations of authorized, locally imported text."""
import json
from pathlib import Path
import re
import sqlite3
from typing import Any

from . import catalog, fmm, jobs
from .visual_access import workspace_of


def _source(db: sqlite3.Connection, workspace: Path, job_id: int, ref: str) -> dict[str, Any]:
    source = db.execute('''
        SELECT c.id AS candidate_id, c.provider AS source, c.evidence_id, e.sha256, a.acquired_at
        FROM candidate c JOIN reusable_evidence e ON e.id = c.evidence_id
        JOIN acquisition a ON a.evidence_id = e.id AND a.url = c.url AND a.source = c.provider
        WHERE c.job_id = ? AND e.id = ? AND c.origin = 'manual' AND c.provider = 'local'
        ORDER BY c.id LIMIT 1
    ''', (job_id, ref)).fetchone()
    if not source or not fmm.original_text(db, workspace, job_id, ref):
        raise ValueError(f'Se requiere texto local autorizado del Encargo: {ref}')
    return dict(source)


def _date(date: str, periods: list[list[int]]) -> dict[str, Any]:
    if date == 'unknown':
        return dict(interval=[None, None], precision='unknown')
    if re.fullmatch(r'[0-9]{4}(/[0-9]{4})?', date):
        years = list(map(int, date.split('/')))
        start, end = years[0], years[-1]
        if start > end or not all(any(a <= year <= b for a, b in periods) for year in years):
            raise ValueError('Intervalo inválido o fuera del Encargo')
        return dict(interval=[start, end], precision='year' if len(years) == 1 else 'interval')
    raise ValueError('Fecha esperada: AAAA, AAAA/AAAA o unknown')


def create(db: sqlite3.Connection, workspace: Path, job_id: int, ref: str, *, claim: str,
           justification: str, date: str, layer: str, sector: str, uncertainty: str) -> dict[str, object]:
    if not all(v.strip() for v in (claim, justification, layer, sector, uncertainty)):
        raise ValueError('Los campos de la Propuesta manual no pueden estar vacíos')
    with jobs._runner(workspace, job_id), db:
        db.execute('BEGIN IMMEDIATE')
        if jobs._job_state(db, job_id) not in ('pending', 'waiting_for_review'):
            raise ValueError('Encargo no disponible para proponer')
        scope = jobs.fmm_scope(db, job_id)
        periods = (list(scope['periodos_inclusivos'].values()) if scope else
                   [list(db.execute('SELECT year_from, year_to FROM job WHERE id = ?', (job_id,)).fetchone())])
        detail = dict(author='manual', job_id=job_id, acquisition=_source(db, workspace, job_id, ref),
                      layer=layer, sector=sector, uncertainty=uncertainty, **_date(date, periods))
        count = db.execute('SELECT COUNT(*) FROM job_proposal WHERE job_id = ?', (job_id,)).fetchone()[0]
        proposal_id = f'job-{job_id}-manual-{count + 1}'
        db.execute('INSERT INTO proposal(id, claim, justification) VALUES (?, ?, ?)',
                   (proposal_id, claim, justification))
        db.execute('INSERT INTO proposal_evidence VALUES (?, ?)', (proposal_id, ref))
        db.execute('INSERT INTO job_proposal VALUES (?, ?)', (job_id, proposal_id))
        db.execute('INSERT INTO manual_proposal VALUES (?, ?)', (proposal_id, json.dumps(detail)))
        jobs._set_state(db, job_id, 'waiting_for_review', manual_proposal=proposal_id)
        return catalog.show_proposal(db, proposal_id)


def checked(db: sqlite3.Connection, proposal_id: str) -> dict[str, Any] | None:
    rows = db.execute('''SELECT m.payload, j.job_id, p.evidence_id FROM manual_proposal m
                        LEFT JOIN job_proposal j USING(proposal_id)
                        LEFT JOIN proposal_evidence p USING(proposal_id)
                        WHERE m.proposal_id = ?''', (proposal_id,)).fetchall()
    if not rows:
        return None
    row = rows[0]
    detail = json.loads(row['payload'])
    job_id = row['job_id']
    if (len(rows) != 1 or detail['job_id'] != job_id or
            detail['acquisition'] != _source(db, workspace_of(db), job_id, row['evidence_id'])):
        raise ValueError('Referencia manual incompatible con la adquisición')
    return detail
