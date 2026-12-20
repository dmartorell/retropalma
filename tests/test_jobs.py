from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from retropalma import catalog, jobs
from retropalma.model import SimulatedModel, Step, ToolCall


class ScriptedModel:
    def __init__(self, *calls: ToolCall):
        self.calls = iter(calls)
        self.history: tuple[Step, ...] = ()

    def next_call(self, history: tuple[Step, ...]) -> ToolCall | None:
        self.history = history
        return next(self.calls, None)


class JobContract(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name)
        catalog.initialize(self.workspace)
        self.db = sqlite3.connect(self.workspace / 'catalog.sqlite3')
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys = ON')
        self.job_id = jobs.create_fixture(self.db)

    def test_simulation_stops_on_denied_import_even_with_existing_evidence(self) -> None:
        catalog.import_fixture(self.db, self.workspace)
        jobs.run(self.db, self.workspace, self.job_id, SimulatedModel(),
                 permissions=frozenset({'list_evidence', 'propose'}))
        job = jobs.status(self.db, self.job_id)
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(job['proposals'], [])
        self.assertEqual([e['tool'] for e in job['events'] if 'tool' in e], ['import_fixture'])

    def test_failed_import_is_audited_and_does_not_advance_the_model(self) -> None:
        catalog.import_fixture(self.db, self.workspace)
        original = catalog.show_evidence(self.db, 'acta')
        digest = str(original['sha256'])
        (self.workspace / 'blobs' / digest).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Contenido dañado'):
            jobs.run(self.db, self.workspace, self.job_id, SimulatedModel())
        job = jobs.status(self.db, self.job_id)
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(job['events'][-2]['tool'], 'import_fixture')
        self.assertIn(digest, job['events'][-2]['result']['error'])
        self.assertEqual(job['proposals'], [])
        self.assertEqual(catalog.show_evidence(self.db, 'acta'), original)

    def test_denied_or_malformed_import_never_writes(self) -> None:
        for args, permissions in [({'path': 'otro'}, frozenset({'import_fixture'})),
                                  ({}, frozenset({'list_evidence'}))]:
            job_id = jobs.create_fixture(self.db)
            model = ScriptedModel(ToolCall('import_fixture', dict(args)))
            jobs.run(self.db, self.workspace, job_id, model, permissions=permissions)
            self.assertIn('error', model.history[0].result)
            self.assertEqual(jobs.status(self.db, job_id)['status'], 'failed')
            self.assertEqual(catalog.list_evidence(self.db), [])
            self.assertEqual(list((self.workspace / 'blobs').iterdir()), [])

    def test_non_json_argument_does_not_break_audit_or_leave_job_running(self) -> None:
        model = ScriptedModel(ToolCall('import_fixture', {'path': self.workspace}))
        jobs.run(self.db, self.workspace, self.job_id, model)
        job = jobs.status(self.db, self.job_id)
        self.assertEqual(job['status'], 'failed')
        self.assertIn('error', job['events'][2]['result'])
        self.assertEqual(catalog.list_evidence(self.db), [])

    def test_rejected_calls_are_audited_without_changing_valid_proposals(self) -> None:
        valid: dict[str, object] = {'claim': 'Edificio A', 'justification': 'Consta en acta',
                                    'evidence': ['acta']}
        invalid = [ToolCall('delete', {}), ToolCall('list_evidence', {'url': 'file:///tmp'}),
                   ToolCall('propose', {}), ToolCall('propose', {**valid, 'status': 'accepted'}),
                   ToolCall('propose', {**valid, 'claim': 42}),
                   ToolCall('propose', {**valid, 'justification': '  '})]
        refs: object
        for refs in ([], 'acta', ['acta', 'acta'], ['acta', 'missing'], ['foto'], [{}]):
            invalid.append(ToolCall('propose', {**valid, 'evidence': refs}))
        model = ScriptedModel(ToolCall('import_fixture', {}), ToolCall('propose', valid), *invalid)
        jobs.run(self.db, self.workspace, self.job_id, model)
        job = jobs.status(self.db, self.job_id)
        rejected = [step for step in model.history if 'error' in step.result]
        self.assertEqual([step.call for step in rejected], invalid)
        self.assertEqual([e['result'] for e in job['events'] if 'tool' in e],
                         [step.result for step in model.history])
        self.assertEqual(job['status'], 'waiting_for_review')
        self.assertEqual(len(job['proposals']), 1)
        self.assertEqual(job['proposals'][0]['evidence'], ['acta'])
        self.assertEqual(catalog.show_evidence(self.db, 'acta')['proposals'], job['proposals'])
