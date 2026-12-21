"""Local-only visual workflow. The backend selects the acquisition and region."""
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from time import monotonic
from typing import Any

from . import jobs, regions, visual_access
from .model import ImageProvider, ImageRequest, ToolCall


class SimulatedVision:
    model = 'visual-simulated'
    version = '1'
    capabilities: tuple[str, ...] = ('image',)

    def read_image(self, request: ImageRequest) -> ToolCall:
        # Synthetic control only: point to a bright stripe, not a historical object.
        index = request.rgb.find(b'\xff\xff\xff') // 3
        if index < 0:
            return ToolCall('abstain', {})
        return ToolCall('propose_visual', dict(x=index % request.width, y=index // request.width,
                        feature='bright_band', interpretation='linear_pattern', uncertainty='high'))


def report(workspace: Path, job: dict[str, Any]) -> None:
    path = workspace / job['visual_report']
    path.parent.mkdir(exist_ok=True)
    lines = [f"# Huecos de cobertura · Encargo {job['id']}",
             f"{job['area']} · {job['period']} · {job['status']}",
             'No poder leer una región no demuestra ausencia histórica.']
    for item in job['warnings'] + job['gaps']:
        lines.append('- ' + json.dumps(item, ensure_ascii=False))
    path.write_text('\n\n'.join(lines) + '\n', encoding='utf-8')


def preview(db: sqlite3.Connection, workspace: Path, job_id: int, candidate: int,
            region_id: str) -> dict[str, Any]:
    part, _ = visual_access.access(db, workspace, job_id, candidate)
    _, _, png = _view(workspace, part.acquisition['sha256'], part.region(region_id))
    return dict(part.describe(region_id), png_base64=base64.b64encode(png).decode('ascii'))


def _view(workspace: Path, digest: str, region: regions.Region) -> tuple[ImageRequest, bytes, bytes]:
    from PIL import Image
    data = (workspace / 'blobs' / digest).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('SHA-256 incorrecto')
    x, y, width, height = region.window
    with Image.open(BytesIO(data)) as original:
        tile = original.crop((x, y, x + width, y + height)).convert('RGBA')
    mask = Image.new('L', tile.size)
    for row, spans in enumerate(region.included):
        for left, right in spans:
            mask.paste(255, (left, row, right, row + 1))
    tile.paste((0, 0, 0, 0), (0, 0, width, height), mask.point(lambda a: 255 - a))
    buffer = BytesIO()
    tile.save(buffer, 'PNG')
    rgb = Image.new('RGB', tile.size, (127, 127, 127))
    alpha = tile.getchannel('A')
    rgb.paste(tile, mask=alpha)
    return ImageRequest(width, height, rgb.tobytes()), alpha.tobytes(), buffer.getvalue()


# Closed vocabulary: no free-form model claims about land use, absence or duration.
READINGS = {
    'bright_band': ('Franja clara', 'linear_pattern', 'Posible trazado lineal'),
    'dark_band': ('Franja oscura', 'linear_pattern', 'Posible trazado lineal'),
    'angular_outline': ('Contorno angular', 'roof_like', 'Posible cubierta'),
}


def _apply(db: sqlite3.Connection, call: ToolCall, part: regions.Partition, region: regions.Region,
           alpha: bytes, flight: dict, model: ImageProvider) -> str:
    args = call.arguments
    if call.tool == 'abstain' and args == {}:
        raise ValueError('Abstención del modelo')
    if (call.tool != 'propose_visual' or not isinstance(args, dict)
            or args.keys() != {'x', 'y', 'feature', 'interpretation', 'uncertainty'}
            or not isinstance(args['feature'], str) or args['feature'] not in READINGS
            or args['uncertainty'] not in ('high', 'medium', 'low')):
        raise ValueError('Herramienta o argumentos visuales inválidos')
    feature, interpretation, claim = READINGS[args['feature']]
    x, y = args['x'], args['y']
    if type(x) is not int or type(y) is not int or args['interpretation'] != interpretation:
        raise ValueError('Lectura visual inválida')
    left, top, width, height = region.window
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError('Píxel fuera de la región')
    location = region.locate(x + .5, y + .5)
    if alpha[y * width + x] < 32:
        raise ValueError('Píxel sin cobertura suficiente')
    acquisition = part.acquisition
    proposal_id = f"visual-{acquisition['candidate']}-{region.id}"
    reason = f'{feature} en el píxel original ({left + x}, {top + y}). Hipótesis por forma, sin uso ni vigencia.'
    visual = dict(acquisition=acquisition, model=model.model, version=model.version, grid=part.grid,
                  region=region.describe(), pixel=[x, y], location=location, sector=f'WMS {left},{top}',
                  date={key: flight[key] for key in ('nominal_year', 'date_status', 'years_mentioned')},
                  feature=feature, uncertainty=args['uncertainty'], justification=reason)
    db.execute('INSERT INTO proposal(id, claim, justification) VALUES (?, ?, ?)', (proposal_id, claim, reason))
    db.execute('INSERT INTO job_proposal VALUES (?, ?)', (acquisition['job'], proposal_id))
    db.execute('INSERT INTO proposal_evidence VALUES (?, ?)', (proposal_id, acquisition['evidence_id']))
    db.execute('INSERT INTO visual_proposal VALUES (?, ?)', (proposal_id, json.dumps(visual)))
    return proposal_id


def _finish(db: sqlite3.Connection, workspace: Path, job_id: int, model: ImageProvider,
            checkpoint: jobs._Checkpoint, call: ToolCall, trace: dict[str, Any],
            flight: dict, alpha: bytes) -> bool:
    """Commit one validated effect or defer it. Caller holds the write transaction."""
    start = monotonic()
    region_id = trace['region']
    checkpoint.pending = None
    try:
        current, _ = visual_access.access(db, workspace, job_id, trace['candidate'])
        region = current.region(region_id)
        if any(jobs._pause(db, job_id, checkpoint, key) for key in ('time_seconds', 'tool_calls')):
            checkpoint.pending = dict(visual_region=region_id, candidate=trace['candidate'], **jobs._encode_call(call))
            checkpoint.save(db, job_id)
            return False
        checkpoint.usage['tool_calls'] += 1
        proposal = _apply(db, call, current, region, alpha, flight, model)
    except (ValueError, OSError) as exc:
        jobs._record(db, job_id, visual_done=region_id, gap=dict(**trace, reason=str(exc),
                     action='Inspeccionar región o buscar otra adquisición'))
    else:
        jobs._record(db, job_id, visual_done=region_id, visual_tool='propose_visual', proposal_id=proposal)
    checkpoint.usage['time_seconds'] += monotonic() - start
    checkpoint.save(db, job_id)
    return not jobs._pause(db, job_id, checkpoint, 'time_seconds')


def _drive(db: sqlite3.Connection, workspace: Path, job_id: int, model: ImageProvider,
           checkpoint: jobs._Checkpoint, events: list[dict[str, Any]]) -> None:
    done = {e['visual_done'] for e in events if 'visual_done' in e}
    crops = visual_access.crops(db, job_id)
    pending_candidate = (checkpoint.pending or {}).get('candidate')
    crops.sort(key=lambda item: item[0] != pending_candidate)
    for candidate, crop in crops:
        if jobs._job_state(db, job_id) != 'running':
            return
        source = dict(candidate=candidate, layer=crop['parameters']['LAYERS'])
        try:
            part, _ = visual_access.access(db, workspace, job_id, candidate)
        except (OSError, ValueError) as exc:
            with db:
                jobs._record(db, job_id, visual_skipped=str(exc), **source)
            continue
        pending_region = (checkpoint.pending or {}).get('visual_region')
        for region in sorted(part.regions, key=lambda entry: entry.id != pending_region):
            if region.id in done:
                continue
            trace = dict(**source, region=region.id)
            with db:
                db.execute('BEGIN IMMEDIATE')
                if jobs._job_state(db, job_id) != 'running' or jobs._pause(db, job_id, checkpoint, 'time_seconds'):
                    return
                start = monotonic()
                try:
                    current, _ = visual_access.access(db, workspace, job_id, candidate)
                    current.region(region.id)
                    from .visual import assess_visual
                    request, alpha, png = _view(workspace, part.acquisition['sha256'], region)
                    quality = assess_visual(png)
                except (OSError, ValueError) as exc:
                    jobs._record(db, job_id, visual_skipped=str(exc), **trace)
                    break
                checkpoint.usage['time_seconds'] += monotonic() - start
                checkpoint.save(db, job_id)
                if jobs._pause(db, job_id, checkpoint, 'time_seconds'):
                    return
                pending = checkpoint.pending
                if pending and pending['visual_region'] == region.id:
                    call = ToolCall(pending['tool'], pending['arguments'])
                    if not _finish(db, workspace, job_id, model, checkpoint, call, trace, crop['flight'], alpha):
                        return
                    continue
                if not quality['attempt_reading']:
                    jobs._record(db, job_id, visual_done=region.id, quality=quality,
                                 gap=dict(**trace, reason=quality['reasons'], action='Revisar original'))
                    continue
                if any(jobs._pause(db, job_id, checkpoint, k) for k in ('model_calls', 'tool_calls')):
                    return
                checkpoint.usage['model_calls'] += 1
                checkpoint.save(db, job_id)
                jobs._record(db, job_id, inference=model.model, version=model.version, quality=quality, **trace)
            start = monotonic()
            try:
                call = model.read_image(request)
            except Exception as exc:
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    checkpoint.usage['time_seconds'] += monotonic() - start
                    checkpoint.save(db, job_id)
                    if jobs._job_state(db, job_id) == 'running':
                        jobs._set_state(db, job_id, 'failed', model_error=type(exc).__name__, **trace)
                raise ValueError(f'Error de inferencia local: {exc}') from exc
            with db:
                db.execute('BEGIN IMMEDIATE')
                checkpoint.usage['time_seconds'] += monotonic() - start
                checkpoint.save(db, job_id)
                if jobs._job_state(db, job_id) != 'running':
                    return
                if not _finish(db, workspace, job_id, model, checkpoint, call, trace, crop['flight'], alpha):
                    return
    with db:
        db.execute('BEGIN IMMEDIATE')
        if jobs._job_state(db, job_id) == 'running':
            checkpoint.pending = None
            checkpoint.save(db, job_id)
            if not crops:
                jobs._record(db, job_id, gap=dict(reason='Sin recortes', action='Obtener una imagen autorizada'))
            jobs._set_state(db, job_id, 'waiting_for_review')


def run(db: sqlite3.Connection, workspace: Path, job_id: int, model: ImageProvider,
        resume: bool, limits: dict[str, int]) -> None:
    with jobs._runner(workspace, job_id):
        with db:
            db.execute('BEGIN IMMEDIATE')
            state = jobs._job_state(db, job_id)
            events = jobs._events(db, job_id)
            previous = next((e['visual_model'] for e in events if 'visual_model' in e), None)
            identity = [model.model, model.version]
            if not jobs.fmm_scope(db, job_id) or not (
                    (not resume and state == 'pending') or
                    (resume and previous == identity and state in ('running', 'paused_limit', 'failed'))):
                raise ValueError('Se requiere un Encargo FMM pendiente o reanudar con el mismo modelo visual')
            checkpoint = jobs._load_checkpoint(db, job_id, events)
            checkpoint.limits = jobs._updated_limits(checkpoint.limits, limits)
            checkpoint.save(db, job_id)
            jobs._set_state(db, job_id, 'running', visual_model=identity, limits=checkpoint.limits)
        _drive(db, workspace, job_id, model, checkpoint, events)
