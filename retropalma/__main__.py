import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from . import catalog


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
        if args.action == 'import':
            catalog.import_fixture(db, workspace)
        if args.action == 'show':
            return catalog.show_evidence(db, args.id)
        return catalog.list_evidence(db)


def main() -> None:
    parser = argparse.ArgumentParser(prog='retropalma')
    research = parser.add_subparsers(required=True).add_parser('research')
    research.add_argument('--workspace', type=Path, required=True)
    commands = research.add_subparsers(dest='command', required=True)
    commands.add_parser('init', help='Inicializar el catálogo local')
    actions = commands.add_parser('evidence').add_subparsers(dest='action', required=True)
    actions.add_parser('import').add_argument('--fixture', action='store_true', required=True)
    actions.add_parser('list')
    actions.add_parser('show').add_argument('id')
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), ensure_ascii=False, indent=2))
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
