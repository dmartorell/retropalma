import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from . import catalog, jobs, reviews, snapshots
from .model import SimulatedModel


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
            job_id = jobs.create_fixture(db, limits=limits) if args.action == 'create' else args.id
            if args.action == 'run':
                jobs.run(db, workspace, job_id, SimulatedModel())
            elif args.action == 'resume':
                jobs.resume(db, workspace, job_id, SimulatedModel(), limits=limits)
            elif args.action == 'authorize-transfer':
                jobs.authorize_transfer(db, job_id, args.evidence)
            elif args.action == 'cancel':
                jobs.cancel(db, job_id)
            return jobs.status(db, job_id)
        if args.command == 'proposal':
            actions: dict[str, reviews.ReviewAction] = {
                'accept': 'accepted',
                'correct': 'corrected',
                'reject': 'rejected',
                'unresolvable': 'unresolvable',
            }
            return reviews.review(db, args.id, actions[args.review_action],
                                  args.reason, args.claim, confidence=args.confidence,
                                  uncertainty=args.uncertainty)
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
    create.add_argument('--fixture', action='store_true', required=True)
    resume = job.add_parser('resume')
    resume.add_argument('id', type=int)
    for command in (create, resume):
        for key in jobs.DEFAULT_LIMITS:
            command.add_argument('--' + key.replace('_', '-'), type=int)
    authorize = job.add_parser('authorize-transfer')
    authorize.add_argument('id', type=int)
    authorize.add_argument('evidence')
    for action in ('run', 'status', 'cancel'):
        job.add_parser(action).add_argument('id', type=int)
    proposal = commands.add_parser('proposal').add_subparsers(dest='action', required=True)
    review = proposal.add_parser('review')
    review.add_argument('id')
    review.add_argument('review_action', choices=('accept', 'correct', 'reject', 'unresolvable'))
    review.add_argument('--reason', required=True)
    review.add_argument('--claim')
    review.add_argument('--confidence', choices=('documented', 'reconstructed', 'estimated', 'generated'))
    review.add_argument('--uncertainty')
    snapshot = commands.add_parser('snapshot').add_subparsers(dest='action', required=True)
    publish = snapshot.add_parser('publish')
    publish.add_argument('id', type=int)
    publish.add_argument('--crs', required=True)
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
