from contextlib import contextmanager
from dataclasses import dataclass, field
import fcntl
import hashlib
import json
from pathlib import Path
import sqlite3
from time import monotonic
from typing import Any, Iterator

from . import catalog, fmm, maps, search, wms
from .fixture import ARCHIVE, DOCUMENTS, Document
from .model import Inference, MeteredModel, RemoteModel, RemoteRequest, Step, ToolCall


def _record(db: sqlite3.Connection, job_id: int, **event: object) -> None:
    db.execute('INSERT INTO job_event(job_id, payload) VALUES (?, ?)',
               (job_id, json.dumps(event, ensure_ascii=False)))


DEFAULT_LIMITS = {
    'remote_cost_micros': 0,
    'model_calls': 30,
    'tool_calls': 100,
    'time_seconds': 3600,
    'download_bytes': 1_000_000_000,
    'replans': 3,
}


def _updated_limits(current: dict[str, int], changes: dict[str, int] | None) -> dict[str, int]:
    for key, value in (changes or {}).items():
        if key not in DEFAULT_LIMITS or type(value) is not int or value < 0:
            raise ValueError(f'Límite inválido: {key}={value}')
    return {**current, **(changes or {})}


@dataclass
class _Checkpoint:
    limits: dict[str, int] = field(default_factory=DEFAULT_LIMITS.copy)
    usage: dict[str, float] = field(default_factory=lambda: dict.fromkeys(DEFAULT_LIMITS, 0))
    pending: dict[str, Any] | None = None

    def save(self, db: sqlite3.Connection, job_id: int) -> None:
        db.execute('''
            INSERT INTO job_execution(job_id, limits, usage, pending) VALUES (?, ?, ?, ?)
            ON CONFLICT(job_id) DO UPDATE SET limits = excluded.limits,
                usage = excluded.usage, pending = excluded.pending
        ''', (job_id, json.dumps(self.limits), json.dumps(self.usage), json.dumps(self.pending)))


def create_fixture(db: sqlite3.Connection, *, limits: dict[str, int] | None = None) -> int:
    return _create(db, 'Sector sintético A', 1974, 1978,
                   'Documentar las construcciones de las parcelas 1 y 2', limits)


_FMM_AREA_HASH = '84c6d66328855c421fa9fa752b1c7efda230ee47c9db5706cdd35c5b7a075e32'


def create_fmm(db: sqlite3.Connection, directory: Path, *, limits: dict[str, int] | None = None) -> int:
    # Only the frozen blind package is approved for this pilot.
    hashes = {
        'area.geojson': _FMM_AREA_HASH,
        'eje.geojson': '1650a0e36d9c53aaf1bd5329d6b3948d4f83fd2bf0c0120eedafeea8c7d6fa99',
        'encargo.json': '2894fe74407a4d643bc6d2ff2b949882ad21d9bac00d29a645e2dbb7a1fe4670',
    }
    inputs = {}
    for name, digest in hashes.items():
        data = (directory / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Entrada distinta del paquete FMM v1: {name}')
        inputs[name] = json.loads(data)
    scope = inputs['encargo.json']
    scope['geometry'] = inputs['area.geojson']['geometry']
    lon, lat = zip(*scope['geometry']['coordinates'][0])
    scope['bbox'] = [min(lon), min(lat), max(lon), max(lat)]
    scope['sha256'] = hashes
    scope['nombre'] = inputs['eje.geojson']['properties']['nombre']
    start, end = scope['periodos_inclusivos']['principal']
    return _create(db, inputs['area.geojson']['id'], start, end,
                   '\n'.join(scope['objetivos']), limits, scope=scope)


def _create(db: sqlite3.Connection, area: str, start: int, end: int, objective: str,
            limits: dict[str, int] | None, **details: object) -> int:
    checkpoint = _Checkpoint(limits=_updated_limits(DEFAULT_LIMITS, limits))
    with db:
        job_id = db.execute('''
            INSERT INTO job(area, year_from, year_to, objective, status)
            VALUES (?, ?, ?, ?, 'pending')
        ''', (area, start, end, objective)).lastrowid
        assert job_id is not None
        checkpoint.save(db, job_id)
        _record(db, job_id, status='pending', limits=checkpoint.limits, **details)
        return job_id


def status(db: sqlite3.Connection, job_id: int) -> dict[str, Any]:
    row = db.execute('SELECT * FROM job WHERE id = ?', (job_id,)).fetchone()
    if row is None:
        raise ValueError(f'Encargo no encontrado: {job_id}')
    job = dict(row)
    job['candidates'] = candidates(db, job_id)
    job['period'] = [job.pop('year_from'), job.pop('year_to')]
    job['events'] = _events(db, job_id)
    job['warnings'] = [e['warning'] for e in job['events'] if 'warning' in e]
    if any('visual_model' in e for e in job['events']):
        from . import visual_access
        job['warnings'].extend(visual_access.warnings(db, job_id))
        job['visual_report'] = f'reports/job-{job_id}-visual.md'
        job['gaps'] = [e['gap'] for e in job['events'] if 'gap' in e]
    steps = _history(job['events'])
    checkpoint = _load_checkpoint(db, job_id, job['events'])
    job['limits'] = checkpoint.limits
    job['usage'] = checkpoint.usage
    pending = checkpoint.pending
    if pending and 'visual_region' in pending:
        pending = {'visual_region': pending['visual_region']}
    job['checkpoint'] = {'steps': len(steps), 'pending': pending}
    job['proposals'] = [catalog.show_proposal(db, row[0]) for row in db.execute(
        'SELECT proposal_id FROM job_proposal WHERE job_id = ? ORDER BY rowid', (job_id,))]
    if 'visual_report' in job:
        for proposal in job['proposals']:
            if proposal.get('status') == 'unresolvable':
                job['gaps'].append(dict(proposal_id=proposal['id'], reason=proposal['decisions'][-1]['reason'],
                                        action='Buscar otra Evidencia'))
    return job


def candidates(db: sqlite3.Connection, job_id: int) -> list[dict[str, Any]]:
    items = []
    for row in db.execute('''SELECT c.*, m.payload FROM candidate c
                           LEFT JOIN candidate_metadata m ON m.candidate_id = c.id
                           WHERE c.job_id = ? ORDER BY c.id''', (job_id,)):
        item = dict(row)
        payload = item.pop('payload')
        if payload:
            item['metadata'] = json.loads(payload)
        items.append(item)
    return items


def _register(db: sqlite3.Connection, workspace: Path, job_id: int, provider: str,
              item: search.Candidate, origin: str, data: bytes | None = None) -> None:
    db.execute('''INSERT OR IGNORE INTO candidate(job_id, provider, title, url, origin)
                  VALUES (?, ?, ?, ?, ?)''', (job_id, provider, item.title, item.url, origin))
    if item.metadata:
        db.execute('''INSERT OR IGNORE INTO candidate_metadata
                      SELECT id, ? FROM candidate WHERE job_id = ? AND provider = ? AND url = ? AND origin = ?''',
                   (json.dumps(item.metadata), job_id, provider, item.url, origin))
    if data is None:
        return
    digest = hashlib.sha256(data).hexdigest()
    previous = db.execute('SELECT id FROM evidence WHERE sha256 = ?', (digest,)).fetchone()
    if previous and not catalog.reusable(db, previous[0]):
        raise ValueError('Contenido restringido en el catálogo')
    evidence_id = previous[0] if previous else f'sha256-{digest}'
    registered = db.execute('''SELECT evidence_id FROM candidate
                               WHERE job_id = ? AND provider = ? AND url = ? AND origin = ?''',
                            (job_id, provider, item.url, origin)).fetchone()[0]
    if registered is not None:
        if registered != evidence_id:
            raise ValueError('El archivo ya importado ha cambiado')
        return
    document = Document(evidence_id, item.title, None, None, provider, item.url, 'cleared', data)
    catalog.import_documents(db, workspace, documents=(document,))
    db.execute('''UPDATE candidate SET evidence_id = ?, reused = ?
                  WHERE job_id = ? AND provider = ? AND url = ? AND origin = ? AND evidence_id IS NULL''',
               (evidence_id, previous is not None, job_id, provider, item.url, origin))


def import_manual(db: sqlite3.Connection, workspace: Path, job_id: int, *,
                  authorized_file: Path | None = None, url: str | None = None) -> None:
    with _runner(workspace, job_id), db:
        db.execute('BEGIN IMMEDIATE')
        if _job_state(db, job_id) != 'pending':
            raise ValueError('Solo se admite importar antes de ejecutar el encargo')
        if authorized_file is not None:
            if not authorized_file.is_file() or not authorized_file.stat().st_size:
                raise ValueError('Archivo vacío o no disponible')
            item = search.Candidate(authorized_file.name, authorized_file.resolve().as_uri())
            _register(db, workspace, job_id, 'local', item, 'manual', authorized_file.read_bytes())
        elif url:
            provider = search.Commons()
            item = search.Candidate(url.rsplit('/', 1)[-1], provider.resource(url))
            _register(db, workspace, job_id, provider.name, item, 'manual')
        else:
            raise ValueError('Se necesita un archivo autorizado o una URL')
        _record(db, job_id, collection='manual', url=item.url, authorized=authorized_file is not None)


def register_reference(db: sqlite3.Connection, workspace: Path, job_id: int, candidate_id: int) -> None:
    """Operator decision on an already collected record. No network or original."""
    with _runner(workspace, job_id), db:
        db.execute('BEGIN IMMEDIATE')
        if _job_state(db, job_id) != 'pending':
            raise ValueError('Solo se registran referencias antes de ejecutar el encargo')
        item = next((c for c in candidates(db, job_id) if c['id'] == candidate_id), None)
        if not item or item.get('metadata', {}).get('rights') != 'reference_only':
            raise ValueError('Se requiere una ficha cartográfica del encargo')
        if item['evidence_id']:
            return
        metadata = item['metadata']
        key = json.dumps([item['url'], metadata], sort_keys=True).encode()
        ref = 'reference-' + hashlib.sha256(key).hexdigest()
        year = metadata['nominal_year']
        years = (year, year) if metadata['date_status'] == 'nominal' else None
        coverage = f"Envolvente del servicio {metadata['crs']}: {metadata['bbox']}, no del fotograma"
        reason = 'Solo ficha pública. Reutilización, derivados y transferencia sin autorizar.'
        document = Document(ref, item['title'], years, coverage, item['provider'], item['url'],
                            'reference_only', None, reason)
        catalog.import_documents(db, workspace, documents=(document,))
        db.execute('UPDATE candidate SET evidence_id = ? WHERE id = ?', (ref, candidate_id))
        _record(db, job_id, collection='reference', candidate_id=candidate_id, evidence_id=ref)


def crop(db: sqlite3.Connection, workspace: Path, job_id: int, candidate_id: int,
         layer: str, grant: object, limits: dict[str, int]) -> None:
    item = next((c for c in candidates(db, job_id) if c['id'] == candidate_id), None)
    scope = fmm_scope(db, job_id)
    if not item or item['provider'] not in maps.CATALOGS or not scope or 'bbox' not in scope:
        raise ValueError('Se requiere una ficha cartográfica del encargo con Área aprobada')
    if not isinstance(grant, dict) or not wms.authorized(item, layer, grant):
        register_reference(db, workspace, job_id, candidate_id)
        with db:
            _record(db, job_id, warning=dict(candidate=candidate_id, layer=layer, use='download',
                    reason='Sin autorización de descarga válida', action='Repetir crop con --authorize y --grant'))
        return
    request = wms.Crop.prepare(item, scope['bbox'], grant)
    collect(db, workspace, job_id, request, limits=limits)


def _register_crop(db: sqlite3.Connection, workspace: Path, request: wms.Crop, data: bytes) -> None:
    candidate_id = request.grant['candidate']
    row = db.execute('''SELECT c.url, m.payload FROM candidate c JOIN candidate_metadata m
                        ON c.id = m.candidate_id WHERE c.id = ?''', (candidate_id,)).fetchone()
    digest = hashlib.sha256(data).hexdigest()
    previous = db.execute('SELECT id FROM evidence WHERE sha256 = ?', (digest,)).fetchone()
    evidence_id = previous[0] if previous else f'sha256-{digest}'
    if previous and not db.execute('SELECT 1 FROM map_crop WHERE evidence_id = ?', (evidence_id,)).fetchone():
        raise ValueError('El contenido ya existe con otros derechos')
    doc = Document(evidence_id, 'Recorte WMS, no fotograma original', None,
                   f"Envolvente EPSG:4326 {request.grid['bbox_xy']}. Cobertura efectiva sin verificar.",
                   request.name, request.url, 'cleared', data)
    catalog.import_documents(db, workspace, documents=(doc,))
    if not previous:
        db.execute('INSERT INTO evidence_restriction VALUES (?, ?, ?)',
                   (evidence_id, 'restricted', 'Solo investigación local. Sin transferencia ni publicación.'))
    payload = dict(grant=request.grant, grid=request.grid, parameters=request.parameters,
                   url=request.url, record=row['url'], flight=json.loads(row['payload']))
    db.execute('INSERT INTO map_crop(candidate_id, evidence_id, payload) VALUES (?, ?, ?)',
               (candidate_id, evidence_id, json.dumps(payload)))
    db.execute('UPDATE candidate SET evidence_id = ?, reused = ? WHERE id = ?',
               (evidence_id, previous is not None, candidate_id))


def _collection_paused(db: sqlite3.Connection, job_id: int, checkpoint: _Checkpoint) -> bool:
    return any(_pause(db, job_id, checkpoint, key, collection=True)
               for key in ('tool_calls', 'time_seconds', 'download_bytes'))


def collect(db: sqlite3.Connection, workspace: Path, job_id: int, provider: search.SearchProvider | wms.Crop,
            *, public_query: str | None = None, authorized_candidate: int | None = None,
            limits: dict[str, int] | None = None) -> None:
    """Operator only. No model arguments, history or catalog content leave the workspace."""
    with _runner(workspace, job_id):
        with db:
            db.execute('BEGIN IMMEDIATE')
            state = _job_state(db, job_id)
            events = _events(db, job_id)
            transition: dict[str, Any] = next((e for e in reversed(events) if 'status' in e), {})
            if state != 'pending' and not (state == 'paused_limit' and transition.get('collection')):
                raise ValueError(f'No se puede recopilar desde {state}')
            checkpoint = _load_checkpoint(db, job_id, events)
            checkpoint.limits = _updated_limits(checkpoint.limits, limits)
            row = None
            request: dict[str, Any]
            if isinstance(provider, wms.Crop):
                candidate_id = provider.grant['candidate']
                saved = db.execute('SELECT payload FROM map_crop WHERE candidate_id = ?', (candidate_id,)).fetchone()
                if saved:
                    if json.loads(saved[0])['grant'] != provider.grant:
                        raise ValueError('Ya existe un recorte con otra capa o autorización para este candidato')
                    if state == 'paused_limit' and limits:
                        checkpoint.save(db, job_id)
                        if not _collection_paused(db, job_id, checkpoint):
                            _set_state(db, job_id, 'pending')
                    return
                request = dict(candidate_id=candidate_id, grant=provider.grant, url=provider.url)
            elif authorized_candidate is not None and public_query is None:
                row = db.execute('''SELECT * FROM candidate WHERE job_id = ? AND id = ?
                                    AND provider = ? AND evidence_id IS NULL''',
                                 (job_id, authorized_candidate, provider.name)).fetchone()
                if not row:
                    raise ValueError('Candidato no disponible para este encargo y proveedor')
                url = provider.resource(row['url'])
                request = {'authorized_candidate': authorized_candidate, 'url': url}
            elif public_query and public_query.strip() and len(public_query) <= 200 and authorized_candidate is None:
                request = {'public_query': public_query}
            else:
                raise ValueError('Se requiere una consulta pública o un candidato autorizado')
            if _collection_paused(db, job_id, checkpoint):
                checkpoint.save(db, job_id)
                return
            checkpoint.usage['tool_calls'] += 1
            checkpoint.save(db, job_id)
            _record(db, job_id, collection='authorized', provider=provider.name, **request)
        start = monotonic()
        usage = checkpoint.usage
        fetch = search.Download(int(checkpoint.limits['download_bytes'] - usage['download_bytes']),
                                start + checkpoint.limits['time_seconds'] - usage['time_seconds'],
                                lambda: _job_state(db, job_id) == 'cancelled')
        error: Exception | None = None
        try:
            if isinstance(provider, wms.Crop):
                data = provider.download(fetch)
            elif row is not None:
                results = [search.Candidate(row['title'], url)]
                data = fetch(url)
            else:
                assert public_query is not None
                results = provider.search(public_query, fetch)
                data = None
            if monotonic() >= fetch.deadline:
                raise search.LimitReached('time_seconds')
        except (ValueError, search.LimitReached) as exc:
            error = exc
        with db:
            db.execute('BEGIN IMMEDIATE')
            usage['download_bytes'] += fetch.received
            elapsed = monotonic() - start
            usage['time_seconds'] += elapsed
            checkpoint.save(db, job_id)
            audit = dict(provider=provider.name, received=fetch.received, http_calls=fetch.calls,
                         time_seconds=elapsed, **request)
            if _job_state(db, job_id) == 'cancelled':
                _record(db, job_id, collection='cancelled', **audit)
                return
            if isinstance(error, search.LimitReached):
                _set_state(db, job_id, 'paused_limit', collection=True, limit=str(error),
                           reason=f'Límite de recopilación: {error}', **audit)
                return
            if not error:
                try:
                    db.execute('SAVEPOINT collect')
                    if isinstance(provider, wms.Crop):
                        assert data is not None
                        _register_crop(db, workspace, provider, data)
                    else:
                        for item in results:
                            _register(db, workspace, job_id, provider.name, item,
                                      row['origin'] if row else 'automatic', data)
                except (ValueError, OSError, sqlite3.Error) as exc:
                    db.execute('ROLLBACK TO collect')
                    error = exc
            _record(db, job_id, collection='failed' if error else 'completed', **audit,
                    **({'error': str(error)} if error else {}))
            if not _collection_paused(db, job_id, checkpoint) and state == 'paused_limit':
                _set_state(db, job_id, 'pending')
        if error:
            raise error


def record_publication(db: sqlite3.Connection, job_id: int, version: int) -> None:
    """Complete the job within the publication transaction."""
    db.execute("UPDATE job SET status = 'completed' WHERE id = ?", (job_id,))
    _record(db, job_id, status='completed', snapshot_version=version)


def fmm_scope(db: sqlite3.Connection, job_id: int) -> dict[str, Any] | None:
    row = db.execute('SELECT payload FROM job_event WHERE job_id = ? ORDER BY id LIMIT 1',
                     (job_id,)).fetchone()
    if row is None:
        raise ValueError(f'Encargo sin evento inicial: {job_id}')
    scope = json.loads(row[0]).get('scope')
    return scope if isinstance(scope, dict) and scope.get('id') == 'fmm-v1' else None


def area_geometry(scope: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(scope.get('sha256'), dict) or scope['sha256'].get('area.geojson') != _FMM_AREA_HASH:
        raise ValueError('Encargo sin Área FMM aprobada')
    if 'geometry' in scope:
        return scope['geometry']
    # Existing v1 Encargos stored only the bounds and the approved file hash.
    path = Path(__file__).resolve().parents[1] / 'research/FMM/v1/input/area.geojson'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != _FMM_AREA_HASH:
        raise ValueError('Área distinta del paquete FMM v1')
    return json.loads(data)['geometry']


def _events(db: sqlite3.Connection, job_id: int) -> list[dict[str, Any]]:
    return [dict(json.loads(payload), created_at=timestamp) for timestamp, payload
            in db.execute('SELECT created_at, payload FROM job_event '
                          'WHERE job_id = ? ORDER BY id', (job_id,))]


def _history(events: list[dict[str, Any]]) -> list[Step]:
    history = []
    for index, event in enumerate(events):
        if 'tool' not in event or event.get('committed') is False:
            continue
        if ('committed' not in event and 'error' in event['result']
                and index + 1 < len(events) and events[index + 1].get('status') == 'failed'):
            # Older catalogs did not distinguish failed attempts from committed tool results.
            continue
        history.append(Step(ToolCall(event['tool'], event['arguments']), event['result']))
    return history


def _load_checkpoint(db: sqlite3.Connection, job_id: int,
                     events: list[dict[str, Any]]) -> _Checkpoint:
    row = db.execute('SELECT limits, usage, pending FROM job_execution WHERE job_id = ?',
                     (job_id,)).fetchone()
    if row is not None:
        return _Checkpoint(*(json.loads(value) for value in row))
    checkpoint = _Checkpoint()
    checkpoint.usage['tool_calls'] = sum('tool' in event for event in events)
    checkpoint.usage['model_calls'] = (checkpoint.usage['tool_calls']
                                       + sum('model_error' in event for event in events))
    return checkpoint


def _job_state(db: sqlite3.Connection, job_id: int) -> str:
    row = db.execute('SELECT status FROM job WHERE id = ?', (job_id,)).fetchone()
    if row is None:
        raise ValueError(f'Encargo no encontrado: {job_id}')
    return str(row[0])


def _set_state(db: sqlite3.Connection, job_id: int, target: str, **detail: object) -> None:
    db.execute('UPDATE job SET status = ? WHERE id = ?', (target, job_id))
    _record(db, job_id, status=target, **detail)


def _check_transfer_scope(db: sqlite3.Connection, job_id: int, evidence_id: str) -> None:
    if fmm_scope(db, job_id) and not db.execute(
            'SELECT 1 FROM candidate WHERE job_id = ? AND evidence_id = ?', (job_id, evidence_id)).fetchone():
        raise ValueError('Transferencia denegada: Evidencia ajena al encargo FMM')


def authorize_transfer(db: sqlite3.Connection, job_id: int, evidence_id: str) -> None:
    """Operator action, deliberately not a model tool."""
    with db:
        db.execute('BEGIN IMMEDIATE')
        state = _job_state(db, job_id)
        if state not in ('pending', 'paused_limit', 'failed'):
            raise ValueError(f'No se puede autorizar una transferencia desde {state}')
        _check_transfer_scope(db, job_id, evidence_id)
        evidence = catalog.reusable(db, evidence_id)
        if evidence is None:
            raise ValueError(f'Evidencia no autorizada: {evidence_id}')
        digest = evidence['sha256']
        db.execute('''
            INSERT INTO transfer_grant(job_id, evidence_id, sha256) VALUES (?, ?, ?)
            ON CONFLICT(job_id, evidence_id) DO UPDATE SET sha256 = excluded.sha256
        ''', (job_id, evidence_id, digest))
        _record(db, job_id, authorization='remote_original', evidence=evidence_id, sha256=digest)


def cancel(db: sqlite3.Connection, job_id: int) -> None:
    with db:
        db.execute('BEGIN IMMEDIATE')
        state = _job_state(db, job_id)
        if state not in ('pending', 'running', 'paused_limit', 'failed', 'waiting_for_review'):
            raise ValueError(f'No se puede cancelar el encargo {job_id} desde {state}')
        _set_state(db, job_id, 'cancelled', reason='Cancelado por el operador')


@dataclass(frozen=True)
class _Tool:
    arguments: set[str]
    download_bytes: int = 0  # All currently registered tools are local.


_ARCHIVE = {d.url: d for d in DOCUMENTS if d.source == ARCHIVE and d.rights == 'cleared'}

FIXTURE_TOOLS = {
    'search_candidates': _Tool({'query'}),
    'acquire': _Tool({'candidate'}),
    'register_evidence': _Tool({'candidate'}),
    'list_gaps': _Tool(set()),
    'generate_report': _Tool(set()),
}

TOOLS = {
    **FIXTURE_TOOLS,
    'import_fixture': _Tool(set()),
    'list_evidence': _Tool(set()),
    'propose': _Tool({'claim', 'justification', 'evidence'}),
    'propose_text': _Tool({'claim', 'justification', 'evidence', 'date', 'sector', 'uncertainty'}),
    'replan': _Tool({'reason'}),
}


DEFAULT_PERMISSIONS = frozenset(TOOLS).difference(FIXTURE_TOOLS)
ARCHIVE_PERMISSIONS = frozenset(FIXTURE_TOOLS) | {'list_evidence', 'propose'}


def _archive_candidate(item: dict[str, Any]) -> bool:
    return item['provider'] == ARCHIVE and item['origin'] == 'automatic' and item['url'] in _ARCHIVE


def _fixture_catalog(db: sqlite3.Connection, job_id: int, permissions: frozenset[str]) -> list[dict[str, object]]:
    if permissions.intersection(FIXTURE_TOOLS):
        rows: list[dict[str, object]] = []
        for item in candidates(db, job_id):
            if not _archive_candidate(item) or not item['evidence_id']:
                continue
            evidence = catalog.reusable(db, item['evidence_id'])
            if evidence and evidence['sha256'] == item.get('metadata', {}).get('sha256'):
                # The global description may be a filename contributed by another job.
                rows.append({'id': evidence['id'], 'description': _ARCHIVE[item['url']].description,
                             'rights': evidence['rights'], 'sha256': evidence['sha256']})
        return rows
    allowed = {doc.id for doc in DOCUMENTS}
    return [row for row in catalog.list_evidence(db) if row['rights'] in ('cleared', 'reference_only')
            and row['id'] in allowed]


def _archive_gap(db: sqlite3.Connection, job_id: int, period: list[int],
                 items: list[dict[str, Any]]) -> dict[str, Any]:
    plan = any(_archive_candidate(c) and _ARCHIVE[c['url']].id == 'plano' and c['evidence_id']
               and catalog.reusable(db, c['evidence_id']) for c in items)
    return dict(status='pending', job_id=job_id, layer='edificios', sector='Parcela 2', area='Parcela 2',
                period=period, reason='Plano ilegible en esta parcela' if plan else 'Sin plano autorizado registrado',
                action='Contrastar con otra fuente legible')


def pending_coverage(db: sqlite3.Connection, job_id: int, period: list[int]) -> list[dict[str, Any]]:
    # Events establish that coverage was checked, never supply free text for export.
    events = _events(db, job_id)
    if any(e.get('committed') and e.get('tool') in ('list_gaps', 'generate_report')
           and 'error' not in e['result'] for e in events):
        return [_archive_gap(db, job_id, period, candidates(db, job_id))]
    if any('visual_model' in e for e in events):
        from . import visual_access
        return visual_access.pending_coverage(db, job_id, period, events)
    return []


def _archive_tool(db: sqlite3.Connection, workspace: Path, job_id: int,
                  call: ToolCall) -> dict[str, object]:
    job_items = candidates(db, job_id)
    items = [c for c in job_items if _archive_candidate(c)]
    if call.tool == 'search_candidates':
        query = call.arguments['query']
        if not isinstance(query, str) or not query.strip() or len(query) > 200:
            return {'error': 'Consulta inválida'}
        matches = []
        for doc in _ARCHIVE.values():
            if query.strip().casefold() in doc.id.casefold():
                _register(db, workspace, job_id, ARCHIVE, search.Candidate(doc.id, doc.url), 'automatic')
                matches.append(doc.url)
        return {'candidates': [{'id': c['id'], 'title': c['title']} for c in candidates(db, job_id)
                               if c['provider'] == ARCHIVE and c['url'] in matches]}
    if call.tool in ('acquire', 'register_evidence'):
        candidate = call.arguments['candidate']
        item = next((c for c in items if c['id'] == candidate), None)
        if type(candidate) is not int or not item:
            return {'error': 'Candidato no autorizado para este encargo'}
        doc = _ARCHIVE[item['url']]
        assert isinstance(doc.original, str)
        digest = hashlib.sha256(doc.original.encode()).hexdigest()
        previous = db.execute('SELECT id, rights FROM catalog_evidence WHERE sha256 = ?', (digest,)).fetchone()
        if previous and previous['rights'] != 'cleared':
            return {'error': 'Contenido restringido en el catálogo'}
        acquired = item.get('metadata', {}).get('sha256') == digest
        if call.tool == 'acquire':
            catalog.store_blob(workspace, doc.original)
            if not acquired:
                db.execute('INSERT INTO candidate_metadata VALUES (?, ?)',
                           (candidate, json.dumps({'sha256': digest})))
            return {'candidate': candidate, 'sha256': digest, 'reused': acquired or bool(previous)}
        if not acquired:
            return {'error': 'Se requiere adquirir el candidato antes de registrarlo'}
        if not (workspace / 'blobs' / digest).is_file():
            raise ValueError('Original adquirido no disponible')
        catalog.import_documents(db, workspace, documents=(doc,))
        ref = previous['id'] if previous else doc.id
        db.execute('UPDATE candidate SET evidence_id = ?, reused = ? WHERE id = ? AND evidence_id IS NULL',
                   (ref, previous is not None, candidate))
        return {'evidence_id': ref, 'new_evidence': int(previous is None)}
    job = db.execute('SELECT area, year_from, year_to FROM job WHERE id = ?', (job_id,)).fetchone()
    period = [job['year_from'], job['year_to']]
    gaps = [_archive_gap(db, job_id, period, items)]
    if call.tool == 'list_gaps':
        return {'gaps': gaps}
    proposals = db.execute('SELECT COUNT(*) FROM job_proposal WHERE job_id = ?', (job_id,)).fetchone()[0]
    return {'report': {'job_id': job_id, 'area': job['area'], 'period': period,
                       'automatic': sum(c['origin'] == 'automatic' for c in job_items),
                       'manual': sum(c['origin'] == 'manual' and c['provider'] == 'local' for c in job_items),
                       'external_references': sum(c['origin'] == 'manual' and c['provider'] != 'local'
                                                  for c in job_items),
                       'registered': sum(bool(c['evidence_id']) for c in job_items),
                       'reused': sum(c['reused'] for c in job_items), 'proposals': proposals, 'gaps': gaps}}


def _execute(db: sqlite3.Connection, workspace: Path, job_id: int,
             call: ToolCall, number: int, permissions: frozenset[str]) -> dict[str, object]:
    if not isinstance(call.tool, str) or call.tool not in TOOLS:
        return {'error': 'Herramienta desconocida'}
    if call.tool not in permissions:
        return {'error': 'Herramienta no autorizada'}
    args = call.arguments
    if not isinstance(args, dict) or args.keys() != TOOLS[call.tool].arguments:
        return {'error': 'Argumentos inválidos'}
    scope = fmm_scope(db, job_id)
    if scope and call.tool not in ('list_evidence', 'propose_text', 'replan'):
        return {'error': 'Herramienta no autorizada para FMM'}
    if call.tool in FIXTURE_TOOLS:
        return _archive_tool(db, workspace, job_id, call)
    if call.tool == 'propose_text':
        if not scope or not fmm.valid_fields(args):
            return {'error': 'Propuesta textual inválida'}
        ref = args['evidence']
        content = fmm.text(db, workspace, job_id, ref)
        if not content:
            return {'error': 'Evidencia textual no autorizada para el encargo'}
        try:
            rationale = fmm.justification(content, args, scope['periodos_inclusivos'])
        except ValueError as exc:
            return {'error': str(exc)}
        args = dict(claim=args['claim'], justification=rationale, evidence=[ref])
    match call.tool:
        case 'import_fixture':
            before = db.execute('SELECT COUNT(*) FROM evidence').fetchone()[0]
            catalog.import_documents(db, workspace)
            after = db.execute('SELECT COUNT(*) FROM evidence').fetchone()[0]
            return {'imported': True, 'new_evidence': after - before}
        case 'replan':
            reason = args['reason']
            if not isinstance(reason, str) or not reason.strip():
                return {'error': 'La replanificación necesita un motivo'}
            return {'replanned': True}
        case 'list_evidence':
            if scope:
                refs = dict.fromkeys(c['evidence_id'] for c in candidates(db, job_id) if c['evidence_id'])
                return {'evidence': [{'id': ref} for ref in refs if fmm.text(db, workspace, job_id, ref)]}
            return {'evidence': _fixture_catalog(db, job_id, permissions)}
        case 'propose' | 'propose_text':
            for key in ('claim', 'justification'):
                text = args[key]
                if not isinstance(text, str) or not text.strip():
                    return {'error': f'Texto inválido: {key}'}
            references = args['evidence']
            if (not isinstance(references, list) or not references
                    or not all(isinstance(ref, str) for ref in references)
                    or len(set(references)) != len(references)):
                return {'error': 'Referencias inválidas'}
            visible = None if scope else {r['id'] for r in _fixture_catalog(db, job_id, permissions)}
            for ref in references:
                if not catalog.reusable(db, ref) or (visible is not None and ref not in visible):
                    return {'error': f'Evidencia inexistente o no autorizada: {ref}'}
            proposal_id = f'job-{job_id}-{number}'
            db.execute('INSERT INTO proposal(id, claim, justification) VALUES (?, ?, ?)',
                       (proposal_id, args['claim'], args['justification']))
            db.executemany('INSERT INTO proposal_evidence VALUES (?, ?)',
                           [(proposal_id, ref) for ref in references])
            db.execute('INSERT INTO job_proposal VALUES (?, ?)', (job_id, proposal_id))
            return {'proposal_id': proposal_id}
        case _:
            raise ValueError('Herramienta desconocida')


@contextmanager
def _runner(workspace: Path, job_id: int) -> Iterator[None]:
    locks = workspace / '.job-locks'
    locks.mkdir(exist_ok=True)
    with (locks / str(job_id)).open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(f'El encargo {job_id} ya se está ejecutando') from None
        yield  # The OS releases the lock even if the runner exits abruptly.


def _pause(db: sqlite3.Connection, job_id: int, checkpoint: _Checkpoint,
           limit: str, *, requested: int = 0, **detail: object) -> bool:
    used, maximum = checkpoint.usage[limit], checkpoint.limits[limit]
    hit = used + requested > maximum if requested else used >= maximum
    if hit:
        _set_state(db, job_id, 'paused_limit', limit=limit, used=used, maximum=maximum,
                   requested=requested, reason=f'Límite de ejecución: {limit}', **detail)
    return hit


def _encode_call(call: ToolCall | None) -> dict[str, Any]:
    if call is None:
        return {'done': True}
    try:
        payload = {'tool': call.tool, 'arguments': call.arguments}
        json.dumps(payload, allow_nan=False)
        return payload
    except (TypeError, ValueError, RecursionError):
        return {'tool': call.tool if isinstance(call.tool, str) else None,
                'arguments': None, 'invalid_json': True}


def _tool_step(db: sqlite3.Connection, workspace: Path, job_id: int, call: ToolCall,
               number: int, permissions: frozenset[str], invalid_json: bool) -> dict[str, object]:
    if invalid_json:
        return {'error': 'Llamada no serializable como JSON'}
    db.execute('SAVEPOINT tool_step')
    try:
        return _execute(db, workspace, job_id, call, number, permissions)
    except Exception:
        db.execute('ROLLBACK TO tool_step')
        raise
    finally:
        db.execute('RELEASE tool_step')


def _apply_pending(db: sqlite3.Connection, workspace: Path, job_id: int,
                   checkpoint: _Checkpoint, history: list[Step],
                   permissions: frozenset[str]) -> Exception | None:
    """Commit the tool effect, audit event and checkpoint in the same transaction."""
    pending = checkpoint.pending
    assert pending is not None
    call = ToolCall(pending['tool'], pending['arguments'])
    spec = TOOLS.get(call.tool) if isinstance(call.tool, str) else None
    download = spec.download_bytes if spec and call.tool in permissions else 0
    if download and _pause(db, job_id, checkpoint, 'download_bytes', requested=download):
        return None
    if (call.tool == 'replan' and call.tool in permissions
            and _pause(db, job_id, checkpoint, 'replans', requested=1)):
        return None
    start = monotonic()
    checkpoint.usage['tool_calls'] += 1
    checkpoint.usage['download_bytes'] += download
    try:
        result = _tool_step(db, workspace, job_id, call, len(history) + 1,
                            permissions, pending.get('invalid_json', False))
    except Exception as error:
        _record(db, job_id, tool=call.tool, arguments=call.arguments,
                result={'error': str(error)}, committed=False)
        _set_state(db, job_id, 'failed')
        return error
    else:
        checkpoint.pending = None
        if result.get('new_evidence'):
            checkpoint.usage['replans'] = 0
        if result.get('replanned'):
            checkpoint.usage['replans'] += 1
        history.append(Step(call, result))
        _record(db, job_id, tool=call.tool, arguments=call.arguments, result=result, committed=True)
        return None
    finally:
        checkpoint.usage['time_seconds'] += monotonic() - start
        checkpoint.save(db, job_id)


def _transfer_event(db: sqlite3.Connection, job_id: int, model: RemoteModel,
                    result: str, **detail: object) -> None:
    _record(db, job_id, transfer=result, provider=model.provider, model=model.model,
            evidence=model.evidence_id, **detail)


def _remote_request(db: sqlite3.Connection, workspace: Path, job_id: int,
                    model: RemoteModel, history: list[Step]) -> RemoteRequest:
    _check_transfer_scope(db, job_id, model.evidence_id)
    row = db.execute('''
        SELECT e.sha256 FROM reusable_evidence e JOIN transfer_grant g
          ON g.evidence_id = e.id AND g.sha256 = e.sha256
        WHERE g.job_id = ? AND e.id = ?
    ''', (job_id, model.evidence_id)).fetchone()
    if row is None:
        raise ValueError('Transferencia denegada: faltan derechos o autorización del encargo')
    digest = row[0]
    try:
        original = (workspace / 'blobs' / digest).read_bytes()
    except OSError:
        raise ValueError('Transferencia denegada: original no disponible') from None
    if hashlib.sha256(original).hexdigest() != digest:
        raise ValueError('Transferencia denegada: contenido dañado')
    # Prior tool arguments and results may contain other Evidencias or external instructions.
    tools = tuple(step.call.tool for step in history
                  if isinstance(step.call.tool, str) and step.call.tool in TOOLS)
    return RemoteRequest(model.evidence_id, original, tools)


def _local_history(db: sqlite3.Connection, workspace: Path, job_id: int, history: list[Step],
                   permissions: frozenset[str]) -> Iterator[Step]:
    if history and fmm_scope(db, job_id):
        # Only the next original enters memory for inference, never the durable checkpoint.
        attempted = [s.call.arguments.get('evidence') for s in history
                     if s.call.tool == 'propose_text' and isinstance(s.call.arguments, dict)]
        sources = []
        rows = history[0].result.get('evidence')
        if isinstance(rows, list):
            for row in rows:
                ref = row['id']
                if ref not in attempted and (content := fmm.text(db, workspace, job_id, ref)):
                    sources.append({'id': ref, 'text': content})
                    break
        yield Step(ToolCall('list_evidence', {}), {'evidence': sources})
        # Never replay quotes or reasons after their source may have been restricted.
        for step in history[1:]:
            result = {k: v for k, v in step.result.items() if k in ('proposal_id', 'replanned')}
            yield Step(ToolCall(step.call.tool, {}), result)
        return
    # A restriction may have been added since list_evidence was checkpointed.
    for step in history:
        if (isinstance(step.call.tool, str) and step.call.tool in TOOLS
                and step.call.tool not in permissions and 'error' not in step.result):
            yield Step(ToolCall(step.call.tool, {}), {'error': 'Herramienta no autorizada'})
            continue
        rows = step.result.get('evidence')
        if isinstance(rows, list):
            visible = {row['id']: row for row in _fixture_catalog(db, job_id, permissions)}
            yield Step(step.call, {'evidence': [visible[row['id']] for row in rows if row['id'] in visible]})
        else:
            yield step


def _ask_model(db: sqlite3.Connection, workspace: Path, job_id: int, model: Inference,
               checkpoint: _Checkpoint, history: list[Step], request: RemoteRequest | None,
               cost_micros: int, permissions: frozenset[str]) -> None:
    # The reservation is already durable. Leave SQLite free for cancellation during inference.
    start = monotonic()
    error: Exception | None = None
    try:
        if isinstance(model, RemoteModel):
            assert request is not None
            call = model.invoke(request)
        else:
            call = model.next_call(tuple(_local_history(db, workspace, job_id, history, permissions)))
        checkpoint.pending = _encode_call(call)
    except Exception as exc:
        # Remote errors can quote request contents or credentials.
        error = ValueError('Error del proveedor remoto') if isinstance(model, RemoteModel) else exc
    checkpoint.usage['time_seconds'] += monotonic() - start
    with db:
        db.execute('BEGIN IMMEDIATE')
        if isinstance(model, RemoteModel):
            _transfer_event(db, job_id, model, 'failed' if error else 'sent')
        if isinstance(model, MeteredModel):
            _record(db, job_id, provider=model.provider, model=model.model, tokens=model.tokens,
                    capabilities=model.capabilities, cost_micros=cost_micros,
                    **({'model_error': str(error)} if error else {}))
        if _job_state(db, job_id) != 'running':
            return
        checkpoint.save(db, job_id)
        if error is not None:
            if not isinstance(model, MeteredModel):
                _record(db, job_id, model_error=str(error))
            _set_state(db, job_id, 'failed')
    if error is not None:
        raise error


def _drive(db: sqlite3.Connection, workspace: Path, job_id: int, model: Inference,
           checkpoint: _Checkpoint, history: list[Step], permissions: frozenset[str],
           model_cost_micros: int) -> None:
    while True:
        error: Exception | None = None
        request = None
        with db:
            db.execute('BEGIN IMMEDIATE')
            if _job_state(db, job_id) != 'running':
                return
            if (_pause(db, job_id, checkpoint, 'time_seconds')
                    or _pause(db, job_id, checkpoint, 'tool_calls', requested=1)
                    or (checkpoint.usage['download_bytes'] > 0
                        and _pause(db, job_id, checkpoint, 'download_bytes'))
                    or (checkpoint.usage['replans'] > 0
                        and _pause(db, job_id, checkpoint, 'replans'))):
                return
            pending = checkpoint.pending
            if pending is None:
                if (_pause(db, job_id, checkpoint, 'model_calls', requested=1)
                        or (model_cost_micros and _pause(db, job_id, checkpoint,
                                                        'remote_cost_micros',
                                                        requested=model_cost_micros))):
                    return
                if isinstance(model, RemoteModel):
                    try:
                        request = _remote_request(db, workspace, job_id, model, history)
                    except ValueError as exc:
                        error = exc
                        _transfer_event(db, job_id, model, 'denied', reason=str(exc))
                        _set_state(db, job_id, 'failed')
                    else:
                        _transfer_event(db, job_id, model, 'authorized')
                if error is None:
                    checkpoint.usage['model_calls'] += 1
                    checkpoint.usage['remote_cost_micros'] += model_cost_micros
                    checkpoint.save(db, job_id)
            elif pending.get('done'):
                proposed = any('proposal_id' in step.result for step in history)
                checkpoint.pending = None
                checkpoint.save(db, job_id)
                gap = (fmm_scope(db, job_id) is not None
                       and any('evidence' in step.result for step in history)
                       and any(step.result.get('replanned') for step in history))
                _set_state(db, job_id, 'waiting_for_review' if proposed or gap else 'failed')
                return
            else:
                error = _apply_pending(db, workspace, job_id, checkpoint, history, permissions)
        if error is not None:
            raise error
        if pending is None:
            _ask_model(db, workspace, job_id, model, checkpoint, history, request, model_cost_micros, permissions)


def _start(db: sqlite3.Connection, workspace: Path, job_id: int, model: Inference,
           allowed: tuple[str, ...], limits: dict[str, int] | None,
           permissions: frozenset[str], model_cost_micros: int) -> None:
    if type(model_cost_micros) is not int or model_cost_micros < 0:
        raise ValueError('Coste de modelo inválido')
    _job_state(db, job_id)
    with _runner(workspace, job_id):
        with db:
            db.execute('BEGIN IMMEDIATE')
            state = _job_state(db, job_id)
            if state not in allowed:
                raise ValueError(f'No se puede iniciar el encargo {job_id} desde {state}')
            events = _events(db, job_id)
            if any('visual_model' in e for e in events):
                raise ValueError('Reanuda con el modelo visual original')
            if isinstance(model, RemoteModel) or fmm_scope(db, job_id):
                permissions = permissions.intersection(DEFAULT_PERMISSIONS)
            checkpoint = _load_checkpoint(db, job_id, events)
            checkpoint.limits = _updated_limits(checkpoint.limits, limits)
            checkpoint.save(db, job_id)
            _set_state(db, job_id, 'running', previous=state, limits=checkpoint.limits,
                       permissions=sorted(permissions))
        _drive(db, workspace, job_id, model, checkpoint, _history(events), permissions,
               model_cost_micros)


def run(db: sqlite3.Connection, workspace: Path, job_id: int, model: Inference,
        *, permissions: frozenset[str] = DEFAULT_PERMISSIONS, model_cost_micros: int = 0) -> None:
    """Run an untouched job. The trusted adapter supplies the cost ceiling per call."""
    _start(db, workspace, job_id, model, ('pending',), None, permissions, model_cost_micros)


def resume(db: sqlite3.Connection, workspace: Path, job_id: int, model: Inference,
           *, limits: dict[str, int] | None = None, permissions: frozenset[str] = DEFAULT_PERMISSIONS,
           model_cost_micros: int = 0) -> None:
    """Resume a stopped job, or recover a running job whose runner no longer holds the lock."""
    _start(db, workspace, job_id, model, ('paused_limit', 'failed', 'running'), limits,
           permissions, model_cost_micros)
