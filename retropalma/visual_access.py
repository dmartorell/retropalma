"""Rights apply to one WMS acquisition, never to all uses of a blob."""
import json
from pathlib import Path
import sqlite3
from typing import Any

from . import jobs, regions, wms


INTERNAL = ('analysis', 'derivatives', 'internal_proposals')


class MissingUse(ValueError):
    def __init__(self, use: str):
        self.use = use
        super().__init__(f'Falta permiso para {use}')


def crops(db: sqlite3.Connection, job_id: int) -> list[tuple[int, dict[str, Any]]]:
    rows = db.execute('''SELECT c.id, m.payload FROM candidate c JOIN map_crop m ON m.candidate_id = c.id
                         WHERE c.job_id = ? ORDER BY c.id''', (job_id,))
    return [(candidate, json.loads(payload)) for candidate, payload in rows]


def _validate(db: sqlite3.Connection, acquisition: dict[str, Any], grant: object) -> None:
    item = next(c for c in jobs.candidates(db, acquisition['job']) if c['id'] == acquisition['candidate'])
    if not isinstance(grant, dict) or grant.get('evidence_id') != acquisition['evidence_id']:
        raise ValueError('Permiso ajeno a la Evidencia')
    uses = grant.get('uses')
    if (not isinstance(uses, list) or not uses or any(use not in (*INTERNAL, 'publish_data') for use in uses)
            or not wms.documented(item, acquisition['layer'], grant, uses=uses,
                                  evidence_id=acquisition['evidence_id'])):
        raise ValueError('Permiso visual inválido para esta adquisición y capa')


def change(db: sqlite3.Connection, workspace: Path, job_id: int, candidate: int,
           grant: object, revoke: str | None) -> None:
    with db:
        db.execute('BEGIN IMMEDIATE')
        if revoke is not None:
            if not revoke.strip() or not db.execute('''SELECT 1 FROM map_crop m JOIN candidate c
                    ON c.id = m.candidate_id WHERE c.job_id = ? AND c.id = ?''', (job_id, candidate)).fetchone():
                raise ValueError('Indica adquisición del Encargo y motivo de revocación')
            jobs._record(db, job_id, visual_rights=candidate, revoked=revoke)
        else:
            acquisition = regions.open_regions(db, workspace, job_id, candidate).acquisition
            _validate(db, acquisition, grant)
            jobs._record(db, job_id, visual_rights=candidate, acquisition=acquisition, grant=grant)


def access(db: sqlite3.Connection, workspace: Path, job_id: int, candidate: int,
           publish: bool = False) -> tuple[regions.Partition, dict[str, Any]]:
    event: dict[str, Any] = next((e for e in reversed(jobs._events(db, job_id))
                                  if e.get('visual_rights') == candidate), {})
    if 'grant' not in event:
        raise ValueError('Permiso visual revocado' if 'revoked' in event else 'Falta permiso visual adicional')
    partition = regions.open_regions(db, workspace, job_id, candidate)
    if event['acquisition'] != partition.acquisition:
        raise ValueError('La adquisición ya no coincide con el permiso')
    grant = event['grant']
    _validate(db, partition.acquisition, grant)
    for use in (*INTERNAL, 'publish_data') if publish else INTERNAL:
        if use not in grant['uses']:
            raise MissingUse(use)
    return partition, grant


def workspace_of(db: sqlite3.Connection) -> Path:
    return Path(db.execute('PRAGMA database_list').fetchone()[2]).parent


def warnings(db: sqlite3.Connection, job_id: int) -> list[dict[str, Any]]:
    items = []
    for candidate, crop in crops(db, job_id):
        layer = crop['parameters']['LAYERS']
        try:
            _, grant = access(db, workspace_of(db), job_id, candidate)
        except (ValueError, OSError) as exc:
            reason = str(exc)
            use = exc.use if isinstance(exc, MissingUse) else 'analysis'
            action = 'Verificar original y registrar permiso con job visual-rights'
        else:
            if 'publish_data' in grant['uses']:
                continue
            use, reason = 'publish_data', 'Solo uso interno'
            action = 'Documentar publish_data con job visual-rights'
        items.append(dict(candidate=candidate, layer=layer, use=use, reason=reason, action=action))
    return items


def pending_coverage(db: sqlite3.Connection, job_id: int, period: list[int],
                     events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Never serialize traces, model output, warnings or exception messages.
    base = dict(status='pending', job_id=job_id, period=period)
    limited = any('warning' in e or 'visual_skipped' in e for e in events)
    allowed = {}
    for candidate, _ in crops(db, job_id):
        try:
            allowed[candidate], _ = access(db, workspace_of(db), job_id, candidate, publish=True)
        except (OSError, ValueError):
            limited = True
    gaps = []
    for event in events:
        if 'gap' not in event:
            continue
        trace = event['gap']
        partition = allowed.get(trace.get('candidate'))
        if not partition:
            limited = True
            continue
        left, top, *_ = partition.region(trace['region']).window
        reason = 'Calidad insuficiente' if 'quality' in event else 'Lectura visual sin resolver'
        gap = dict(**base, layer=partition.acquisition['layer'], sector=f'WMS {left},{top}',
                   reason=reason, action='Inspeccionar región o buscar otra adquisición')
        if gap not in gaps:
            gaps.append(gap)
    if limited:
        gaps.insert(0, dict(**base, layer=None, sector=None, reason='Cobertura visual sin verificar',
                            action='Revisar cobertura y permisos o buscar otra fuente'))
    return gaps


def checked(db: sqlite3.Connection, proposal_id: str, *, publish: bool = False) -> dict[str, Any] | None:
    row = db.execute('''SELECT v.payload, j.job_id, p.evidence_id FROM visual_proposal v
                        JOIN job_proposal j USING(proposal_id) JOIN proposal_evidence p USING(proposal_id)
                        WHERE v.proposal_id = ?''', (proposal_id,)).fetchone()
    if not row:
        return None
    visual = json.loads(row['payload'])
    workspace = workspace_of(db)
    partition, grant = access(db, workspace, row['job_id'], visual['acquisition']['candidate'], publish)
    region = partition.region(visual['region']['id'])
    region.locate(*visual['pixel'])
    if (visual['acquisition'] != partition.acquisition or visual['grid'] != partition.grid
            or row['evidence_id'] != partition.acquisition['evidence_id']):
        raise ValueError('Referencia visual incompatible')
    if publish:
        visual['permission'] = {k: grant[k] for k in ('license', 'attribution', 'authority')}
    return visual
