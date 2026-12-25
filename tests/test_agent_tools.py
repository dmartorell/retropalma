from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from retropalma import catalog, jobs
from retropalma.__main__ import main
from retropalma.fixture import DOCUMENTS
from retropalma.model import ArchiveModel, RemoteModel, Step, ToolCall


PROFILE = ('--model', 'simulated-tools', '--authorize-archive')
TOOLS = ['search_candidates', 'acquire', 'register_evidence', 'list_evidence',
         'propose', 'list_gaps', 'generate_report']


class AgentTools(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name)
        self.cli('init')
        self.db = sqlite3.connect(self.workspace / 'catalog.sqlite3')
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        network = patch('retropalma.search.Download.__call__', side_effect=AssertionError('red'))
        self.addCleanup(network.stop)
        network.start()

    def cli(self, *args):
        argv = ['retropalma', 'research', '--workspace', str(self.workspace), *map(str, args)]
        with patch('sys.argv', argv), redirect_stdout(StringIO()) as output:
            main()
        return json.loads(output.getvalue())

    def test_archive_gap_survives_review_and_publication(self):
        self.cli('job', 'create', '--fixture', '--tool-calls', 2)
        self.assertEqual(self.cli('job', 'run', 1, *PROFILE)['status'], 'paused_limit')
        done = self.cli('job', 'resume', 1, *PROFILE, '--tool-calls', 10)
        gaps = next(e['result']['gaps'] for e in done['events'] if e.get('tool') == 'list_gaps')
        self.assertEqual(len(gaps), 1)
        self.cli('proposal', 'review', 'job-1-5', 'accept', '--reason', 'control')
        args = (1, '--crs', 'EPSG:25831')
        draft = self.cli('report', 'generate', *args)
        first = self.cli('snapshot', 'publish', *args)
        self.assertEqual(gaps, [dict(status='pending', job_id=1, area='Parcela 2', sector='Parcela 2',
                                     layer='edificios', period=[1974, 1978], reason='Plano ilegible en esta parcela',
                                     action='Contrastar con otra fuente legible')])
        self.assertEqual(len(first['observations']), 1)
        for output in (draft, first):
            self.assertEqual(output['gaps'], gaps)
            report = (self.workspace / output['report_path']).read_text()
            for text in ('Cobertura pendiente', 'Encargo 1', 'edificios', 'Parcela 2', '1974–1978',
                         gaps[0]['reason'], gaps[0]['action'], 'No implica ausencia histórica'):
                self.assertIn(text, report)
        self.assertEqual(json.loads((self.workspace / first['path']).read_text())['gaps'], gaps)

        # Same workspace and period, no archive tools or model in this Encargo.
        self.cli('job', 'create', '--fixture', '--model-calls', 0, '--tool-calls', 0)
        path = self.workspace / 'acta.txt'
        path.write_text('Taller en el norte.')
        imported = self.cli('job', 'import', 2, '--file', path, '--authorize')
        ref = imported['candidates'][0]['evidence_id']
        manual = self.cli('proposal', 'create', 2, '--evidence', ref, '--claim', 'Taller',
                          '--justification', 'Acta', '--layer', 'edificios', '--sector', 'norte',
                          '--date', 'unknown', '--uncertainty', 'Sin fecha')
        self.cli('proposal', 'review', manual['id'], 'accept', '--reason', 'control')
        for command in (('report', 'generate'), ('snapshot', 'publish')):
            other = self.cli(*command, 2, '--crs', 'EPSG:25831')
            self.assertEqual(other['gaps'], [])
            self.assertNotIn('Parcela 2', (self.workspace / other['report_path']).read_text())
        self.assertEqual(other['observations'][0]['intervals'], {ref: [None, None]})

    def test_model_receives_every_result(self):
        job = jobs.create_fixture(self.db)
        adapter = ArchiveModel()
        with patch.object(adapter, 'next_call', wraps=adapter.next_call) as invoke:
            jobs.run(self.db, self.workspace, job, adapter, permissions=jobs.ARCHIVE_PERMISSIONS)
        events = [e for e in jobs.status(self.db, job)['events'] if 'tool' in e]
        self.assertEqual([e['tool'] for e in events], TOOLS)
        self.assertEqual(invoke.call_count, 8)
        for i, event in enumerate(events):
            self.assertTrue(event['committed'])
            history = invoke.call_args_list[i + 1].args[0]
            self.assertEqual(history[-1], Step(ToolCall(event['tool'], event['arguments']), event['result']))
        search, acquire, register, listing, proposal, gaps, report = [e['result'] for e in events]
        self.assertEqual(search['candidates'][0]['id'], acquire['candidate'])
        self.assertEqual(register, {'evidence_id': 'plano', 'new_evidence': 1})
        self.assertEqual(listing['evidence'][0]['sha256'], acquire['sha256'])
        self.assertEqual(catalog.show_proposal(self.db, proposal['proposal_id'])['status'], 'pending')
        self.assertIn('ilegible', gaps['gaps'][0]['reason'])
        self.assertEqual(report['report']['gaps'], gaps['gaps'])
        self.assertEqual(report['report']['proposals'], 1)
        self.assertEqual(report['report']['registered'], 1)

    def test_archive_projects_its_own_metadata_when_another_job_imported_identical_bytes(self):
        other = self.cli('job', 'create', '--fixture')['id']
        plan = next(doc for doc in DOCUMENTS if doc.id == 'plano')
        path = self.workspace / 'nombre-ajeno.txt'
        path.write_text(plan.original, encoding='utf-8')
        imported = self.cli('job', 'import', other, '--file', path, '--authorize')
        ref = imported['candidates'][0]['evidence_id']
        job = self.cli('job', 'create', '--fixture', '--tool-calls', 4)['id']
        paused = self.cli('job', 'run', job, *PROFILE)
        listing = next(e['result'] for e in paused['events'] if e.get('tool') == 'list_evidence')
        evidence = self.cli('evidence', 'show', ref)
        self.assertEqual(evidence['description'], path.name)
        self.assertEqual(listing['evidence'], [{'id': ref, 'description': plan.description,
                                                'rights': 'cleared', 'sha256': evidence['sha256']}])
        # A checkpoint from before the fix may still contain the other job's filename.
        with self.db:
            self.db.execute('''UPDATE job_event SET payload = json_set(payload, '$.result.evidence[0].description', ?)
                               WHERE job_id = ? AND json_extract(payload, '$.tool') = 'list_evidence' ''',
                            (path.name, job))
        adapter = ArchiveModel()
        with patch.object(ArchiveModel, 'next_call', wraps=adapter.next_call) as invoke:
            done = self.cli('job', 'resume', job, *PROFILE, '--tool-calls', 10)
        self.assertNotIn(path.name, repr(invoke.call_args_list))
        self.assertEqual(done['proposals'][0]['evidence'], [ref])

    def test_archive_report_counts_only_this_jobs_sources_without_disclosing_them(self):
        other = self.cli('job', 'create', '--fixture')['id']
        job = self.cli('job', 'create', '--fixture')['id']
        path = self.workspace / 'aporte-local.txt'
        path.write_text('Aportación sintética', encoding='utf-8')
        url = 'https://upload.wikimedia.org/wikipedia/commons/f/ff/Referencia.png'
        for target in (other, job):
            self.cli('job', 'import', target, '--file', path, '--authorize')
            self.cli('job', 'import', target, '--url', url)
        done = self.cli('job', 'run', job, *PROFILE)
        report = next(e['result']['report'] for e in done['events'] if e.get('tool') == 'generate_report')
        self.assertEqual(report['automatic'], 1)
        self.assertEqual(report['manual'], 1)
        self.assertEqual(report['external_references'], 1)
        self.assertEqual(report['registered'], 2)
        self.assertEqual(report['reused'], 1)
        for value in (path.name, path.read_text(), 'Referencia.png', done['candidates'][0]['evidence_id']):
            self.assertNotIn(value, str(report))

    def test_cli_resumes_after_acquisition_and_registration(self):
        job = self.cli('job', 'create', '--fixture', '--tool-calls', 2)['id']
        paused = self.cli('job', 'run', job, *PROFILE)
        self.assertEqual(paused['events'][-1]['limit'], 'tool_calls')
        self.assertEqual(self.cli('evidence', 'list'), [])
        self.assertEqual(len(list((self.workspace / 'blobs').iterdir())), 1)
        paused = self.cli('job', 'resume', job, *PROFILE, '--tool-calls', 10, '--model-calls', 3)
        self.assertEqual(paused['events'][-1]['limit'], 'model_calls')
        self.assertEqual(paused['candidates'][0]['evidence_id'], 'plano')
        done = self.cli('job', 'resume', job, *PROFILE, '--model-calls', 8)
        self.assertEqual(done['status'], 'waiting_for_review')
        self.assertEqual([e['tool'] for e in done['events'] if 'tool' in e], TOOLS)
        self.assertEqual(done['usage']['model_calls'], 8)
        self.assertEqual(done['usage']['tool_calls'], 7)
        self.assertEqual(done['usage']['download_bytes'], 0)
        self.assertEqual(done['usage']['remote_cost_micros'], 0)
        self.assertEqual(len(done['proposals']), 1)
        self.assertEqual(len(self.cli('evidence', 'show', 'plano')['acquisitions']), 1)
        self.assertFalse((self.workspace / 'snapshots').exists())

    def test_cli_denies_unapproved_and_malformed_calls(self):
        job = self.cli('job', 'create', '--fixture')['id']
        denied = self.cli('job', 'run', job, *PROFILE[:-1])
        self.assertIn('no autorizada', denied['events'][-2]['result']['error'])
        self.assertEqual(denied['candidates'], [])
        calls = [ToolCall('authorize_transfer', {}), ToolCall('review', {}), ToolCall('publish', {}),
                 ToolCall('search_candidates', {'query': 'plano', 'authorize': True}),
                 ToolCall('search_candidates', {'query': []}), ToolCall('acquire', {'candidate': True}),
                 ToolCall('register_evidence', {'candidate': 123}), ToolCall('import_fixture', {}),
                 ToolCall('generate_report', {'path': '../denegado'})]
        job = self.cli('job', 'create', '--fixture')['id']
        with patch.object(ArchiveModel, 'next_call', side_effect=[*calls, None]) as invoke:
            result = self.cli('job', 'run', job, *PROFILE)
        steps = invoke.call_args.args[0]
        self.assertEqual([s.call for s in steps], calls)
        self.assertTrue(all('error' in s.result for s in steps))
        self.assertEqual([e['result'] for e in result['events'] if 'tool' in e], [s.result for s in steps])
        self.assertEqual(result['usage']['tool_calls'], len(calls))
        self.assertFalse(result['proposals'] or result['candidates'] or self.cli('evidence', 'list'))

    def test_archive_grant_does_not_extend_remote_adapter(self):
        job = jobs.create_fixture(self.db)
        catalog.import_fixture(self.db, self.workspace)
        jobs.authorize_transfer(self.db, job, 'acta')
        calls = iter([ToolCall('search_candidates', {'query': 'plano'}), None])
        remote = RemoteModel('simulado', 'sin red', 'acta', lambda request: next(calls))
        jobs.run(self.db, self.workspace, job, remote, permissions=jobs.ARCHIVE_PERMISSIONS)
        state = jobs.status(self.db, job)
        self.assertFalse(state['candidates'])
        event = next(e for e in state['events'] if 'tool' in e)
        self.assertIn('no autorizada', event['result']['error'])

    def test_resume_rechecks_grant_and_catalog_scope(self):
        catalog.import_fixture(self.db, self.workspace)
        job = self.cli('job', 'create', '--fixture', '--tool-calls', 4)['id']
        paused = self.cli('job', 'run', job, *PROFILE)
        listing = next(e['result'] for e in paused['events'] if e.get('tool') == 'list_evidence')
        self.assertEqual([row['id'] for row in listing['evidence']], ['plano'])
        with patch.object(ArchiveModel, 'next_call', return_value=None) as invoke:
            done = self.cli('job', 'resume', job, *PROFILE[:-1], '--tool-calls', 10)
        self.assertTrue(all('error' in s.result for s in invoke.call_args.args[0]))
        self.assertEqual(done['proposals'], [])

    def test_failed_registration_retries_only_pending_step(self):
        job = jobs.create_fixture(self.db, limits={'tool_calls': 2})
        jobs.run(self.db, self.workspace, job, ArchiveModel(), permissions=jobs.ARCHIVE_PERMISSIONS)
        blob, = (self.workspace / 'blobs').iterdir()
        original = blob.read_bytes()
        blob.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Contenido dañado'):
            jobs.resume(self.db, self.workspace, job, ArchiveModel(), limits={'tool_calls': 10},
                        permissions=jobs.ARCHIVE_PERMISSIONS)
        failed = jobs.status(self.db, job)
        self.assertFalse(failed['events'][-2]['committed'])
        self.assertEqual(failed['checkpoint']['pending']['tool'], 'register_evidence')
        self.assertFalse(catalog.list_evidence(self.db))
        blob.write_bytes(original)
        done = self.cli('job', 'resume', job, *PROFILE)
        self.assertEqual([e['tool'] for e in done['events'] if e.get('committed')], TOOLS)
        self.assertEqual(done['usage']['tool_calls'], 8)
        self.assertEqual(done['usage']['model_calls'], 8)
        self.assertEqual(len(self.cli('evidence', 'show', 'plano')['acquisitions']), 1)

    def test_candidate_scope_restrictions_and_repeated_calls(self):
        job = self.cli('job', 'create', '--fixture', '--tool-calls', 1)['id']
        candidate = self.cli('job', 'run', job, *PROFILE)['candidates'][0]['id']
        acquire = ToolCall('acquire', {'candidate': candidate})
        register = ToolCall('register_evidence', {'candidate': candidate})
        other = self.cli('job', 'create', '--fixture')['id']
        with patch.object(ArchiveModel, 'next_call', side_effect=[acquire, register, None]) as invoke:
            self.cli('job', 'run', other, *PROFILE)
        self.assertTrue(all('error' in step.result for step in invoke.call_args.args[0]))
        with patch.object(ArchiveModel, 'next_call', side_effect=[register, acquire, acquire, register, register]):
            paused = self.cli('job', 'resume', job, *PROFILE, '--tool-calls', 6)
        results = [e['result'] for e in paused['events'] if 'tool' in e]
        self.assertIn('error', results[1])
        self.assertTrue(results[3]['reused'])
        self.assertEqual(results[5]['new_evidence'], 0)
        self.assertEqual(len(self.cli('evidence', 'show', 'plano')['acquisitions']), 1)
        catalog.restrict(self.db, 'plano', 'private', 'Revocado')
        with patch.object(ArchiveModel, 'next_call', side_effect=[acquire, register, ToolCall('list_evidence', {}), None]) as invoke:
            self.cli('job', 'resume', job, *PROFILE, '--tool-calls', 12)
        steps = invoke.call_args.args[0]
        self.assertTrue(all('error' in step.result for step in steps[-3:-1]))
        self.assertEqual(steps[-1].result, {'evidence': []})
