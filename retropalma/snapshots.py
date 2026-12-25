from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any

from . import catalog, fmm, jobs, manual, visual_access


ENGINE_VERSION = '0.1.0'
SCHEMA_VERSION = 2


def _canonical(data: object) -> bytes:
    return json.dumps(data, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':')).encode('utf-8')


def _latest_decisions(db: sqlite3.Connection, job_id: int) -> list[dict[str, Any]]:
    rows = db.execute('''
        SELECT d.* FROM review_decision d
        JOIN job_proposal jp ON jp.proposal_id = d.proposal_id
        WHERE jp.job_id = ?
          AND d.id = (SELECT MAX(latest.id) FROM review_decision latest
                      WHERE latest.proposal_id = d.proposal_id)
        ORDER BY jp.rowid
    ''', (job_id,))
    return [dict(row) for row in rows]


def _report(snapshot: dict[str, Any], candidates: list[dict[str, Any]], *, draft: bool = False) -> str:
    lines = [
        '# Informe de investigación · borrador' if draft else f"# Snapshot de investigación v{snapshot['version']}",
        '',
        f"- Área: {snapshot['area']}",
        f"- Periodo: {snapshot['period'][0]}–{snapshot['period'][1]}",
        f"- CRS: {snapshot['crs']}",
        'Sin publicar.' if draft else f"- Hash del snapshot: `{snapshot['hashes']['content_sha256']}`",
        '',
        '## Procedencia de los candidatos',
        '',
        f"- Hallazgos automáticos: {sum(c['origin'] == 'automatic' for c in candidates)}",
        f"- Aportaciones manuales: {sum(c['origin'] == 'manual' for c in candidates)}",
        f"- Recursos previos: {sum(c['reused'] for c in candidates)} (ya catalogados al adquirir)",
        f"- Sin adquirir: {sum(c['evidence_id'] is None for c in candidates)}",
        '',
        '## Observaciones históricas',
        '',
    ]
    if not snapshot['observations']:
        lines.append('Ninguna observación revisada fue publicada.')
    for observation in snapshot['observations']:
        lines.extend([
            f"### Propuesta `{observation['proposal_id']}`",
            '',
            observation['claim'],
            '',
            f"Decisión: `{observation['decision_id']}` ({observation['action']}).",
            '',
        ])
        if 'manual' in observation:
            detail = observation['manual']
            lines.extend([
                f"- Autoría manual · {detail['layer']} · {detail['sector']}",
                f"- Fecha: {detail['interval']} ({detail['precision']})",
                f"- Justificación: {detail['justification']}",
                f"- Adquisición local: candidato {detail['acquisition']['candidate_id']}",
            ])
        for evidence_id in observation['evidence']:
            digest = snapshot['hashes']['evidence'][evidence_id]
            lines.append(f"- Evidencia `{evidence_id}` · SHA-256 `{digest}`")
        lines.append('')
    lines.extend(['## Incertidumbres', ''])
    if not snapshot['uncertainties']:
        lines.append('No se registraron incertidumbres de revisión.')
    for uncertainty in snapshot['uncertainties']:
        lines.append(f"- Propuesta `{uncertainty['proposal_id']}`: {uncertainty['description']}")
    lines.extend(['', '## Huecos de cobertura', ''])
    if not snapshot['gaps']:
        lines.append('Sin Huecos registrados; no acredita cobertura completa.')
    for gap in snapshot['gaps']:
        if 'proposal_id' in gap:
            lines.append(f"- Propuesta `{gap['proposal_id']}`: {gap['description']}")
            if 'interval' in gap:
                lines.append(f"  - No resoluble · {gap['layer']} · {gap['sector']} · {gap['interval']}")
            continue
        label = 'Cobertura pendiente' if gap['status'] == 'pending' else 'No resoluble'
        lines.append(f"- {label} · Encargo {gap['job_id']} · {gap['layer'] or 'capa sin publicar'} · "
                     f"{gap['sector'] or 'sector sin publicar'} · {gap['period'][0]}–{gap['period'][1]}: "
                     f"{gap['reason']}. Acción: {gap['action']}. No implica ausencia histórica.")
    lines.extend(['', '## Decisiones de revisión', ''])
    if not snapshot['decisions']:
        lines.append('Ninguna decisión publicable.')
    for decision in snapshot['decisions']:
        lines.append(
            f"- `{decision['id']}` · Propuesta `{decision['proposal_id']}` · "
            f"{decision['action']}: {decision['reason']}"
        )
    lines.extend(['', '## Derechos', ''])
    if not snapshot['rights']:
        lines.append('Ninguna Evidencia incorporada.')
    for evidence_id, rights in snapshot['rights'].items():
        lines.append(f"- Evidencia `{evidence_id}`: `{rights}`")
    return '\n'.join(lines) + '\n'


def report(db: sqlite3.Connection, workspace: Path, job_id: int, crs: str) -> dict[str, Any]:
    with db:
        db.execute('BEGIN')
        data = _build(db, workspace, job_id, crs.strip())
        relative = Path('reports') / f'job-{job_id}-draft.md'
        path = workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_report(data, jobs.candidates(db, job_id), draft=True), encoding='utf-8')
    return dict(report_path=str(relative), observations=len(data['observations']), gaps=data['gaps'])


def publish(db: sqlite3.Connection, workspace: Path, job_id: int, crs: str) -> dict[str, Any]:
    crs = crs.strip()
    written: list[Path] = []
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            snapshot = _build(db, workspace, job_id, crs)
            if not snapshot['observations']:
                raise ValueError('Se requiere al menos una Observación revisada para publicar')
            _write(workspace, snapshot, written, jobs.candidates(db, job_id))
            db.execute('''
                INSERT INTO research_snapshot(job_id, version, created_at, crs, sha256,
                                              path, report_path)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (job_id, snapshot['version'], snapshot['created_at'], crs,
                  snapshot['hashes']['content_sha256'], snapshot['path'], snapshot['report_path']))
            jobs.record_publication(db, job_id, snapshot['version'])
    except Exception:
        for path in written:
            path.unlink(missing_ok=True)
        raise
    return snapshot


def _build(db: sqlite3.Connection, workspace: Path, job_id: int, crs: str) -> dict[str, Any]:
    if not crs:
        raise ValueError('El Snapshot de investigación requiere un CRS.')
    job = db.execute('SELECT * FROM job WHERE id = ?', (job_id,)).fetchone()
    if job is None:
        raise ValueError(f'Encargo no encontrado: {job_id}')
    if job['status'] not in ('waiting_for_review', 'completed'):
        raise ValueError(f'El encargo {job_id} no está listo para publicar.')
    scope = jobs.fmm_scope(db, job_id)
    if scope and crs != 'EPSG:4326':
        raise ValueError('El Área aprobada de FMM usa EPSG:4326, no el CRS de cálculo')
    decisions = _latest_decisions(db, job_id)
    publishable = []
    observations: list[dict[str, Any]] = []
    uncertainties: list[dict[str, str]] = []
    period = [job['year_from'], job['year_to']]
    gaps = jobs.pending_coverage(db, job_id, period)
    rights: dict[str, str] = {}
    hashes: dict[str, str] = {}
    for decision in decisions:
        if decision['action'] == 'rejected':
            continue
        proposal_id = str(decision['proposal_id'])
        try:
            detail = manual.checked(db, proposal_id)
            visual = visual_access.checked(db, proposal_id, publish=True)
        except (OSError, ValueError):
            continue
        if visual and decision['action'] == 'unresolvable':
            gaps.append(dict(status='unresolvable', job_id=job_id, period=period,
                             sector=visual['sector'], layer=visual['acquisition']['layer'],
                             reason=decision['reason'], action='Buscar otra Evidencia'))
            continue
        publishable.append(decision)
        references = []
        for (ref,) in db.execute('SELECT evidence_id FROM proposal_evidence '
                                 'WHERE proposal_id = ? ORDER BY evidence_id', (proposal_id,)):
            if visual:
                if ref != visual['acquisition']['evidence_id']:
                    raise ValueError('Referencia visual ajena a la adquisición')
                references.append(dict(id=ref, rights='restricted:publish_data_only',
                                       sha256=visual['acquisition']['sha256'], year_from=None, year_to=None))
                continue
            evidence = catalog.reusable(db, ref)
            if evidence is None or (scope and not detail and not fmm.text(db, workspace, job_id, ref)):
                raise ValueError(f'Evidencia no autorizada: {ref}')
            references.append(dict(evidence))
        if not references:
            raise ValueError(f'Propuesta sin Evidencias: {proposal_id}')
        if decision['action'] == 'unresolvable':
            gap = dict(proposal_id=proposal_id, description=decision['reason'])
            if detail:
                gap.update(status='unresolvable', job_id=job_id, period=period, interval=detail['interval'],
                           layer=detail['layer'], sector=detail['sector'])
            gaps.append(gap)
            continue
        original = db.execute('SELECT claim, justification FROM proposal WHERE id = ?', (proposal_id,)).fetchone()
        if detail:
            detail.update(original_claim=original['claim'], justification=original['justification'])
        claim = decision['corrected_claim'] or original['claim']
        intervals = {}
        for row in references:
            ref = row['id']
            rights[ref] = row['rights']
            hashes[ref] = row['sha256']
            intervals[ref] = detail['interval'] if detail else [row['year_from'], row['year_to']]
        observations.append({
            'proposal_id': proposal_id,
            'claim': claim,
            'action': decision['action'],
            'decision_id': decision['id'],
            'evidence': list(intervals),
            'intervals': intervals,
            'confidence': decision['confidence'],
            **({'visual': visual} if visual else {}),
            **({'manual': detail} if detail else {}),
        })
        uncertainty = decision['uncertainty'] or (detail and detail['uncertainty'])
        if uncertainty:
            uncertainties.append({'proposal_id': proposal_id, 'description': uncertainty})
    current = db.execute('SELECT COALESCE(MAX(version), 0) FROM research_snapshot '
                         'WHERE job_id = ?', (job_id,)).fetchone()[0]
    version = int(current) + 1
    relative_path = Path('snapshots') / f'job-{job_id}-v{version:04d}.json'
    relative_report = Path('reports') / f'job-{job_id}-v{version:04d}.md'
    created_at = datetime.now(timezone.utc).isoformat()
    snapshot: dict[str, Any] = {
        'id': relative_path.stem,
        'schema_version': SCHEMA_VERSION,
        'engine_version': ENGINE_VERSION,
        'job_id': job_id,
        'version': version,
        'created_at': created_at,
        'area': job['area'],
        'period': period,
        'crs': crs,
        'observations': observations,
        'uncertainties': uncertainties,
        'rights': rights,
        'decisions': publishable,
        'gaps': gaps,
        'hashes': {
            'evidence': hashes,
        },
        'path': str(relative_path),
        'report_path': str(relative_report),
    }
    snapshot['hashes']['content_sha256'] = hashlib.sha256(_canonical(snapshot)).hexdigest()
    return snapshot


def _write(workspace: Path, snapshot: dict[str, Any], written: list[Path],
           candidates: list[dict[str, Any]]) -> None:
    for key, content in [('path', json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n'),
                         ('report_path', _report(snapshot, candidates))]:
        path = workspace / snapshot[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8') as output:
            written.append(path)
            output.write(content)
