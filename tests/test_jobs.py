from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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

    def test_limits_are_cumulative_and_invalid_transitions_leave_job_unchanged(self) -> None:
        job_id = jobs.create_fixture(self.db, limits={'model_calls': 1})
        jobs.run(self.db, self.workspace, job_id, SimulatedModel())
        paused = jobs.status(self.db, job_id)
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertEqual(paused['events'][-1]['limit'], 'model_calls')
        self.assertEqual(paused['usage']['model_calls'], 1)
        self.assertEqual(paused['checkpoint']['steps'], 1)
        with self.assertRaises(ValueError):
            jobs.run(self.db, self.workspace, job_id, SimulatedModel())
        with self.assertRaises(ValueError):
            jobs.resume(self.db, self.workspace, job_id, SimulatedModel(), limits={'model_calls': -1})
        self.assertEqual(jobs.status(self.db, job_id), paused)
        jobs.resume(self.db, self.workspace, job_id, SimulatedModel())
        self.assertEqual(jobs.status(self.db, job_id)['usage'], paused['usage'])
        jobs.cancel(self.db, job_id)
        cancelled = jobs.status(self.db, job_id)
        self.assertEqual(cancelled['status'], 'cancelled')
        with self.assertRaises(ValueError):
            jobs.resume(self.db, self.workspace, job_id, SimulatedModel(), limits={'model_calls': 5})
        with self.assertRaises(ValueError):
            jobs.cancel(self.db, job_id)
        self.assertEqual(jobs.status(self.db, job_id), cancelled)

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
        blob = self.workspace / 'blobs' / digest
        content = blob.read_bytes()
        blob.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Contenido dañado'):
            jobs.run(self.db, self.workspace, self.job_id, SimulatedModel())
        job = jobs.status(self.db, self.job_id)
        self.assertEqual(job['status'], 'failed')
        self.assertEqual(job['events'][-2]['tool'], 'import_fixture')
        self.assertIn(digest, job['events'][-2]['result']['error'])
        self.assertEqual(job['proposals'], [])
        self.assertEqual(catalog.show_evidence(self.db, 'acta'), original)
        blob.write_bytes(content)

        jobs.resume(self.db, self.workspace, self.job_id, SimulatedModel())
        recovered = jobs.status(self.db, self.job_id)
        self.assertEqual(recovered['status'], 'waiting_for_review')
        self.assertEqual(recovered['checkpoint']['steps'], 4)
        self.assertEqual(recovered['usage']['model_calls'], 5)
        self.assertEqual(recovered['usage']['tool_calls'], 5)
        self.assertEqual(len(catalog.list_evidence(self.db)), 4)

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

    def test_timeout_keeps_the_model_response_until_resume(self) -> None:
        job_id = jobs.create_fixture(self.db, limits={'time_seconds': 1})
        with patch('retropalma.jobs.monotonic', side_effect=[10, 11]):
            jobs.run(self.db, self.workspace, job_id, SimulatedModel())
        paused = jobs.status(self.db, job_id)
        self.assertEqual(paused['events'][-1]['limit'], 'time_seconds')
        self.assertEqual(paused['checkpoint']['pending']['tool'], 'import_fixture')
        self.assertEqual(catalog.list_evidence(self.db), [])
        jobs.resume(self.db, self.workspace, job_id, SimulatedModel(), limits={'time_seconds': 60})
        resumed = jobs.status(self.db, job_id)
        self.assertEqual(resumed['status'], 'waiting_for_review')
        self.assertEqual(resumed['usage']['model_calls'], 5)
        self.assertGreaterEqual(resumed['usage']['time_seconds'], 1)

    def test_remote_cost_requires_explicit_budget_before_the_call(self) -> None:
        jobs.run(self.db, self.workspace, self.job_id, SimulatedModel(), model_cost_micros=5)
        paused = jobs.status(self.db, self.job_id)
        self.assertEqual(paused['events'][-1]['limit'], 'remote_cost_micros')
        self.assertEqual(paused['usage']['model_calls'], 0)
        jobs.resume(self.db, self.workspace, self.job_id, SimulatedModel(), model_cost_micros=5,
                    limits={'remote_cost_micros': 5, 'download_bytes': 0})
        paused = jobs.status(self.db, self.job_id)
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertEqual(paused['usage']['remote_cost_micros'], 5)
        self.assertEqual(paused['usage']['model_calls'], 1)
        self.assertEqual(paused['usage']['download_bytes'], 0)
        self.assertEqual(len(catalog.list_evidence(self.db)), 4)

    def test_download_budget_is_checked_before_a_tool_writes(self) -> None:
        job_id = jobs.create_fixture(self.db, limits={'download_bytes': 9})
        # Simulate a backend tool with a known transfer size, without network access.
        download = replace(jobs.TOOLS['import_fixture'], download_bytes=10)
        with patch.dict(jobs.TOOLS, import_fixture=download):
            jobs.run(self.db, self.workspace, job_id, SimulatedModel())
            job = jobs.status(self.db, job_id)
            self.assertEqual(job['events'][-1]['limit'], 'download_bytes')
            self.assertEqual(job['events'][-1]['requested'], 10)
            self.assertEqual(job['usage']['download_bytes'], 0)
            self.assertEqual(catalog.list_evidence(self.db), [])
            jobs.resume(self.db, self.workspace, job_id, SimulatedModel(),
                        limits={'download_bytes': 11})
        job = jobs.status(self.db, job_id)
        self.assertEqual(job['usage']['download_bytes'], 10)
        self.assertEqual(job['usage']['model_calls'], 5)
        self.assertEqual(job['status'], 'waiting_for_review')

    def test_model_failure_or_interruption_restores_committed_steps(self) -> None:
        for error, state in [(ValueError('modelo'), 'failed'), (KeyboardInterrupt(), 'running')]:
            with self.subTest(state=state):
                job_id = jobs.create_fixture(self.db)
                model = SimulatedModel()
                with patch.object(model, 'next_call', side_effect=[ToolCall('import_fixture', {}),
                                                                   error]):
                    with self.assertRaises(type(error)):
                        jobs.run(self.db, self.workspace, job_id, model)
                self.assertEqual(jobs.status(self.db, job_id)['status'], state)
                jobs.resume(self.db, self.workspace, job_id, SimulatedModel())
                job = jobs.status(self.db, job_id)
                self.assertEqual(job['status'], 'waiting_for_review')
                self.assertEqual(job['usage']['model_calls'], 6)
                self.assertEqual(job['usage']['tool_calls'], 4)
                self.assertEqual(job['checkpoint']['steps'], 4)

    def test_only_new_evidence_resets_consecutive_replans(self) -> None:
        replan = ToolCall('replan', {'reason': 'Faltan documentos'})
        acquire = ToolCall('import_fixture', {})
        model = ScriptedModel(replan, replan, acquire, replan, acquire, replan, replan)
        jobs.run(self.db, self.workspace, self.job_id, model)
        paused = jobs.status(self.db, self.job_id)
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertEqual(paused['events'][-1]['limit'], 'replans')
        self.assertEqual(paused['usage']['replans'], 3)
        self.assertEqual(paused['checkpoint']['steps'], 7)

    def test_cancel_during_model_call_discards_uncommitted_work(self) -> None:
        def cancel_during_call(history: tuple[Step, ...]) -> ToolCall:
            with self.assertRaises(ValueError):
                jobs.resume(self.db, self.workspace, self.job_id, SimulatedModel())
            jobs.cancel(self.db, self.job_id)
            return ToolCall('import_fixture', {})

        model = SimulatedModel()
        with patch.object(model, 'next_call', side_effect=cancel_during_call):
            jobs.run(self.db, self.workspace, self.job_id, model)
        job = jobs.status(self.db, self.job_id)
        self.assertEqual(job['status'], 'cancelled')
        self.assertEqual(job['checkpoint'], {'steps': 0, 'pending': None})
        self.assertEqual(catalog.list_evidence(self.db), [])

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
