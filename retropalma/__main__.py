import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from . import catalog, jobs, manual, maps, regions, reviews, search, snapshots, vision, visual_access
from .local import LocalModel
from .local_vision import LocalVision
from .model import ArchiveModel, SimulatedModel


def run(args: argparse.Namespace) -> object:
    workspace: Path = args.workspace
    if args.command == 'init':
        catalog.initialize(workspace)
        return {'workspace': str(workspace)}
    path = workspace / 'catalog.sqlite3'
    if not path.is_file():
        raise ValueError('Inicializa el workspace con init antes de consultar el catálogo.')
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
        if args.command == 'job':
            limits = {key: vars(args)[key] for key in jobs.DEFAULT_LIMITS
                      if vars(args).get(key) is not None}
            if args.action == 'create':
                job_id = (jobs.create_fmm(db, args.fmm, limits=limits) if args.fmm
                          else jobs.create_fixture(db, limits=limits))
                return jobs.status(db, job_id)
            job_id = args.id
            if args.action == 'import':
                if args.file and not args.authorize:
                    raise ValueError('La importación de archivos requiere --authorize')
                jobs.import_manual(db, workspace, job_id, authorized_file=args.file, url=args.url)
            elif args.action == 'search':
                provider: search.SearchProvider
                if args.provider == 'commons':
                    provider = search.Commons()
                    query = args.public_query
                else:
                    scope = jobs.fmm_scope(db, job_id)
                    if not scope or 'bbox' not in scope or args.public_query is not None:
                        raise ValueError('Crea un encargo FMM nuevo y omite --public-query')
                    provider = maps.Maps(args.provider, scope['bbox'], scope['periodos_inclusivos'])
                    query = scope['id']
                jobs.collect(db, workspace, job_id, provider, public_query=query, limits=limits)
            elif args.action == 'reference':
                jobs.register_reference(db, workspace, job_id, args.candidate)
            elif args.action == 'crop':
                grant = json.loads(args.grant.read_text()) if args.grant and args.authorize else None
                jobs.crop(db, workspace, job_id, args.candidate, args.layer, grant, limits)
            elif args.action == 'visual-rights':
                grant = json.loads(args.grant.read_text()) if args.grant else None
                visual_access.change(db, workspace, job_id, args.candidate, grant, args.revoke)
            elif args.action == 'regions':
                if args.preview:
                    if not args.region or args.tile_size != regions.DEFAULT_TILE:
                        raise ValueError('Indica --region de la partición visual predeterminada')
                    return vision.preview(db, workspace, job_id, args.candidate, args.region)
                return regions.open_regions(db, workspace, job_id, args.candidate,
                                            args.tile_size).describe(args.region)
            elif args.action == 'acquire':
                jobs.collect(db, workspace, job_id, search.Commons(), authorized_candidate=args.candidate,
                             limits=limits)
            elif args.action in ('run', 'resume'):
                if (args.model == 'local') != (args.gguf is not None):
                    raise ValueError('Usa --gguf únicamente junto con --model local')
                if (args.model == 'visual-local') != (args.weights is not None):
                    raise ValueError('Usa --weights únicamente junto con --model visual-local')
                if args.authorize_archive and args.model != 'simulated-tools':
                    raise ValueError('--authorize-archive requiere --model simulated-tools')
                if args.model.startswith('visual-'):
                    adapter = LocalVision(args.weights) if args.weights else vision.SimulatedVision()
                    vision.run(db, workspace, job_id, adapter, args.action == 'resume', limits)
                    result = jobs.status(db, job_id)
                    vision.report(workspace, result)
                    return result
                scope = jobs.fmm_scope(db, job_id)
                model: LocalModel | SimulatedModel | ArchiveModel
                permissions = jobs.DEFAULT_PERMISSIONS
                if scope:
                    if args.model != 'local':
                        raise ValueError('El agente sintético no puede ejecutar FMM')
                    model = LocalModel.for_fmm(args.gguf, scope)
                elif args.model == 'simulated-tools':
                    model = ArchiveModel()
                    permissions = jobs.ARCHIVE_PERMISSIONS if args.authorize_archive else frozenset()
                else:
                    model = LocalModel(args.gguf) if args.model == 'local' else SimulatedModel()
                if args.action == 'run':
                    jobs.run(db, workspace, job_id, model, permissions=permissions)
                else:
                    jobs.resume(db, workspace, job_id, model, limits=limits, permissions=permissions)
            elif args.action == 'authorize-transfer':
                jobs.authorize_transfer(db, job_id, args.evidence)
            elif args.action == 'cancel':
                jobs.cancel(db, job_id)
            result = jobs.status(db, job_id)
            if 'visual_report' in result:
                vision.report(workspace, result)
            return result
        if args.command == 'proposal':
            if args.action == 'create':
                return manual.create(db, workspace, args.id, args.evidence, claim=args.claim,
                                     justification=args.justification, layer=args.layer, sector=args.sector,
                                     date=args.date, uncertainty=args.uncertainty)
            actions: dict[str, reviews.ReviewAction] = {
                'accept': 'accepted',
                'correct': 'corrected',
                'reject': 'rejected',
                'unresolvable': 'unresolvable',
            }
            return reviews.review(db, args.id, actions[args.review_action],
                                  args.reason, args.claim, confidence=args.confidence,
                                  uncertainty=args.uncertainty)
        if args.command == 'report':
            return snapshots.report(db, workspace, args.id, args.crs)
        if args.command == 'snapshot':
            return snapshots.publish(db, workspace, args.id, args.crs)
        if args.action == 'import':
            catalog.import_fixture(db, workspace)
        if args.action == 'restrict':
            catalog.restrict(db, args.id, args.kind, args.reason)
        if args.action in ('show', 'restrict'):
            return catalog.show_evidence(db, args.id)
        return catalog.list_evidence(db)


def main() -> None:
    parser = argparse.ArgumentParser(prog='retropalma')
    research = parser.add_subparsers(required=True).add_parser('research')
    research.add_argument('--workspace', type=Path, required=True)
    commands = research.add_subparsers(dest='command', required=True)
    commands.add_parser('init', help='Inicializar el catálogo local')
    job = commands.add_parser('job').add_subparsers(dest='action', required=True)
    create = job.add_parser('create')
    package = create.add_mutually_exclusive_group(required=True)
    package.add_argument('--fixture', action='store_true')
    package.add_argument('--fmm', type=Path, metavar='INPUT')
    resume = job.add_parser('resume')
    for execution in (job.add_parser('run'), resume):
        execution.add_argument('id', type=int)
        execution.add_argument('--authorize-archive', action='store_true',
                               help='Autorizar el Archivo sintético local para simulated-tools')
        execution.add_argument('--model', choices=('simulated', 'simulated-tools', 'local', 'visual-simulated', 'visual-local'),
                               default='simulated')
        execution.add_argument('--weights', type=Path)
        execution.add_argument('--gguf', type=Path)
    manual = job.add_parser('import')
    manual.add_argument('id', type=int)
    source = manual.add_mutually_exclusive_group(required=True)
    source.add_argument('--file', type=Path)
    source.add_argument('--url')
    manual.add_argument('--authorize', action='store_true')
    find = job.add_parser('search')
    find.add_argument('id', type=int)
    find.add_argument('--provider', choices=['commons', *maps.CATALOGS], required=True)
    find.add_argument('--public-query', help='Prefijo público obligatorio solo para Commons')
    reference = job.add_parser('reference')
    reference.add_argument('id', type=int)
    reference.add_argument('candidate', type=int)
    acquire = job.add_parser('acquire')
    acquire.add_argument('id', type=int)
    acquire.add_argument('candidate', type=int)
    acquire.add_argument('--authorize', action='store_true', required=True)
    crop = job.add_parser('crop')
    crop.add_argument('id', type=int)
    crop.add_argument('candidate', type=int)
    crop.add_argument('--layer', required=True)
    crop.add_argument('--authorize', action='store_true')
    crop.add_argument('--grant', type=Path)
    rights = job.add_parser('visual-rights')
    rights.add_argument('id', type=int)
    rights.add_argument('candidate', type=int)
    decision = rights.add_mutually_exclusive_group(required=True)
    decision.add_argument('--grant', type=Path)
    decision.add_argument('--revoke', metavar='MOTIVO')
    partition = job.add_parser('regions', help='Listar o inspeccionar ventanas del recorte WMS')
    partition.add_argument('id', type=int)
    partition.add_argument('candidate', type=int)
    partition.add_argument('--tile-size', type=int, default=regions.DEFAULT_TILE)
    partition.add_argument('--region', metavar='ID_REGION')
    partition.add_argument('--preview', action='store_true', help='Incluir PNG enmascarado para revisión local')
    for command in (create, resume, find, acquire, crop):
        for key in jobs.DEFAULT_LIMITS:
            command.add_argument('--' + key.replace('_', '-'), type=int)
    authorize = job.add_parser('authorize-transfer')
    authorize.add_argument('id', type=int)
    authorize.add_argument('evidence')
    for action in ('status', 'cancel'):
        job.add_parser(action).add_argument('id', type=int)
    proposal = commands.add_parser('proposal').add_subparsers(dest='action', required=True)
    propose = proposal.add_parser('create', help='Formular una Propuesta manual sobre texto local')
    propose.add_argument('id', type=int, metavar='JOB')
    for field in ('evidence', 'claim', 'justification', 'layer', 'sector', 'uncertainty'):
        propose.add_argument('--' + field, required=True)
    propose.add_argument('--date', required=True, help='AAAA, AAAA/AAAA o unknown')
    review = proposal.add_parser('review')
    review.add_argument('id')
    review.add_argument('review_action', choices=('accept', 'correct', 'reject', 'unresolvable'))
    review.add_argument('--reason', required=True)
    review.add_argument('--claim')
    review.add_argument('--confidence', choices=('documented', 'reconstructed', 'estimated', 'generated'))
    review.add_argument('--uncertainty')
    snapshot = commands.add_parser('snapshot').add_subparsers(dest='action', required=True)
    report = commands.add_parser('report').add_subparsers(dest='action', required=True)
    for output in (snapshot.add_parser('publish'), report.add_parser('generate')):
        output.add_argument('id', type=int)
        output.add_argument('--crs', required=True)
    actions = commands.add_parser('evidence').add_subparsers(dest='action', required=True)
    actions.add_parser('import').add_argument('--fixture', action='store_true', required=True)
    actions.add_parser('list')
    actions.add_parser('show').add_argument('id')
    restrict = actions.add_parser('restrict')
    restrict.add_argument('id')
    restrict.add_argument('kind', choices=catalog.RESTRICTIONS)
    restrict.add_argument('--reason', required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), ensure_ascii=False, indent=2))
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
