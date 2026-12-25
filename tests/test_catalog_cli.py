import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from typing import Any


class CatalogCLI(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name) / 'research'
        self.cli('init')

    def invoke(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, '-m', 'retropalma', 'research', '--workspace',
             str(self.workspace), *args],
            capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1],
        )

    def cli(self, *args: str) -> Any:
        result = self.invoke(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    @unittest.skipUnless(os.getenv('RETROPALMA_GGUF'), 'Requiere pesos locales')
    def test_real_fixture_and_adapter_switch(self) -> None:
        local = ('--model', 'local', '--gguf', os.environ['RETROPALMA_GGUF'])
        for adapter in (local, ('--model', 'simulated')):
            with self.subTest(adapter=adapter[1]):
                job_id = str(self.cli('job', 'create', '--fixture', '--model-calls', '3')['id'])
                paused = self.cli('job', 'run', job_id, *local)
                self.assertEqual(paused['status'], 'paused_limit')
                self.assertEqual(len(paused['proposals']), 1)
                evidence = self.cli('evidence', 'list')
                job = self.cli('job', 'resume', job_id, '--model-calls', '5', *adapter)
                self.assertEqual(job['status'], 'waiting_for_review')
                self.assertEqual(job['proposals'][:1], paused['proposals'])
                self.assertEqual(job['proposals'][1]['evidence'], ['plano'])
                self.assertNotEqual(job['proposals'][0]['claim'], job['proposals'][1]['claim'])
                self.assertEqual(len(job['proposals']), 2)
                self.assertEqual(self.cli('evidence', 'list'), evidence)
                self.assertEqual(job['usage']['remote_cost_micros'], 0)
                calls = [e for e in job['events'] if e.get('provider') == 'local']
                self.assertEqual(len(calls), 5 if adapter == local else 3)
                for call in calls:
                    self.assertGreater(call['tokens']['completion_tokens'], 0)
                for proposal in job['proposals']:
                    self.assertEqual(proposal['status'], 'pending')
                    self.assertTrue(proposal['evidence'])
                    self.assertNotIn('foto', proposal['evidence'])

    @unittest.skipUnless(os.getenv('RETROPALMA_GGUF'), 'Requiere pesos locales')
    def test_local_resume_checks_current_rights_before_inference(self) -> None:
        job_id = str(self.cli('job', 'create', '--fixture', '--model-calls', '3')['id'])
        self.cli('job', 'run', job_id)
        self.cli('evidence', 'restrict', 'plano', 'private', '--reason', 'Revocado')
        result = self.invoke('job', 'resume', job_id, '--model-calls', '5',
                             '--model', 'local', '--gguf', os.environ['RETROPALMA_GGUF'])
        self.assertNotEqual(result.returncode, 0)
        job = self.cli('job', 'status', job_id)
        self.assertEqual(job['events'][-2]['tokens'], {})
        self.assertEqual(job['checkpoint']['steps'], 3)

    def test_local_failure_is_safe_and_resumable_with_simulator(self) -> None:
        job_id = str(self.cli('job', 'create', '--fixture')['id'])
        result = self.invoke('job', 'run', job_id, '--model', 'local',
                             '--gguf', str(self.workspace / 'private-path.gguf'))
        self.assertNotEqual(result.returncode, 0)
        job = self.cli('job', 'status', job_id)
        self.assertEqual(job['status'], 'failed')
        self.assertNotIn('private-path', result.stderr + str(job))
        attempt = job['events'][-2]
        self.assertEqual(attempt['provider'], 'local')
        self.assertIn('structured_output', attempt['capabilities'])
        self.assertTrue(attempt['model_error'])
        resumed = self.cli('job', 'resume', job_id, '--model', 'simulated')
        self.assertEqual(resumed['status'], 'waiting_for_review')
        self.assertEqual(resumed['usage']['model_calls'], 6)

    def test_fmm_keeps_the_approved_scope_and_refuses_the_fixture_agent(self) -> None:
        job = self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        self.assertEqual(job['area'], 'fmm-area-v1')
        self.assertEqual(job['period'], [1970, 1980])
        self.assertEqual(job['events'][0]['scope']['periodos_inclusivos']['contraste_anterior'], [1965, 1969])
        self.assertEqual(job['events'][0]['scope']['periodos_inclusivos']['contraste_posterior'], [1981, 1985])
        self.assertNotEqual(self.invoke('job', 'run', str(job['id'])).returncode, 0)
        self.assertEqual(self.cli('evidence', 'list'), [])

    @unittest.skipUnless(os.getenv('RETROPALMA_GGUF'), 'Requiere pesos locales')
    def test_fmm_without_evidence_records_a_gap_not_a_historical_claim(self) -> None:
        job = self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        result = self.cli('job', 'run', str(job['id']), '--model', 'local',
                          '--gguf', os.environ['RETROPALMA_GGUF'])
        self.assertEqual(result['status'], 'waiting_for_review')
        self.assertEqual(result['proposals'], [])
        self.assertEqual(result['usage']['replans'], 1)
        self.assertEqual(self.cli('evidence', 'list'), [])
        publish = self.invoke('snapshot', 'publish', str(job['id']), '--crs', 'EPSG:4326')
        self.assertNotEqual(publish.returncode, 0)

    @unittest.skipUnless(os.getenv('RETROPALMA_GGUF'), 'Requiere pesos locales')
    def test_fmm_local_resumes_with_a_verified_quote(self) -> None:
        local = ('--model', 'local', '--gguf', os.environ['RETROPALMA_GGUF'])
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '1')
        document = self.workspace / 'control.txt'
        document.write_text('En 1975 el sector norte de Francesc Martí i Mora tenía un taller.')
        job = self.cli('job', 'import', '1', '--file', str(document), '--authorize')
        self.assertEqual(self.cli('job', 'run', '1', *local)['status'], 'paused_limit')
        result = self.cli('job', 'resume', '1', *local, '--model-calls', '4')
        self.assertEqual(result['status'], 'waiting_for_review')
        proposal, = result['proposals']
        self.assertEqual(proposal['claim'], document.read_text())
        self.assertEqual(proposal['evidence'], [job['candidates'][0]['evidence_id']])
        self.assertEqual(proposal['status'], 'pending')

    def test_fixture_job_starts_pending(self) -> None:
        job = self.cli('job', 'create', '--fixture')
        self.assertEqual(job['status'], 'pending')
        self.assertEqual(job['period'], [1974, 1978])
        self.assertEqual(job['area'], 'Sector sintético A')
        self.assertTrue(job['objective'])
        self.assertEqual(self.cli('job', 'status', str(job['id'])), job)
        self.assertEqual(self.cli('evidence', 'list'), [])

    def test_resume_preserves_steps_evidence_and_review_decisions(self) -> None:
        job = self.cli('job', 'create', '--fixture', '--tool-calls', '3')
        job_id = str(job['id'])
        self.assertEqual(job['limits'], {'remote_cost_micros': 0, 'model_calls': 30,
                                         'tool_calls': 3, 'time_seconds': 3600,
                                         'download_bytes': 1_000_000_000, 'replans': 3})
        paused = self.cli('job', 'run', job_id)
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertEqual(paused['events'][-1]['limit'], 'tool_calls')
        self.assertEqual(paused['usage']['model_calls'], 3)
        self.assertEqual(paused['checkpoint']['steps'], 3)
        evidence = self.cli('evidence', 'list')
        proposal = paused['proposals'][0]['id']
        decision = self.cli('proposal', 'review', proposal, 'accept', '--reason', 'Consta en acta')
        resumed = self.cli('job', 'resume', job_id, '--tool-calls', '5')
        self.assertEqual(resumed['status'], 'waiting_for_review')
        self.assertEqual(resumed['usage']['model_calls'], 5)
        self.assertEqual(resumed['usage']['remote_cost_micros'], 0)
        self.assertEqual(resumed['usage']['download_bytes'], 0)
        self.assertEqual([e['tool'] for e in resumed['events'] if 'tool' in e],
                         ['import_fixture', 'list_evidence', 'propose', 'propose'])
        self.assertEqual(self.cli('evidence', 'list'), evidence)
        self.assertEqual(len(resumed['proposals']), 2)
        self.assertEqual(resumed['proposals'][0]['decisions'][0]['id'], decision['id'])
        cancelled = self.cli('job', 'cancel', job_id)
        self.assertEqual(cancelled['status'], 'cancelled')
        self.assertEqual(cancelled['proposals'], resumed['proposals'])

    def test_simulated_job_produces_audited_proposals_offline(self) -> None:
        job_id = str(self.cli('job', 'create', '--fixture')['id'])
        job = self.cli('job', 'run', job_id)
        self.assertEqual(job, self.cli('job', 'status', job_id))
        self.assertEqual(job['status'], 'waiting_for_review')
        events = job['events']
        self.assertEqual([e['status'] for e in events if 'status' in e],
                         ['pending', 'running', 'waiting_for_review'])
        steps = [e for e in events if 'tool' in e]
        self.assertEqual([s['tool'] for s in steps],
                         ['import_fixture', 'list_evidence', 'propose', 'propose'])
        self.assertEqual(len(steps[1]['result']['evidence']), 4)
        proposals = job['proposals']
        self.assertEqual([p['id'] for p in proposals],
                         [s['result']['proposal_id'] for s in steps[2:]])
        self.assertEqual([p['evidence'] for p in proposals], [['acta', 'plano'], ['plano']])
        self.assertEqual(proposals, self.cli('evidence', 'show', 'plano')['proposals'])
        for step, proposal in zip(steps[2:], proposals):
            self.assertTrue(proposal['justification'])
            self.assertEqual(step['arguments']['claim'], proposal['claim'])
            self.assertEqual(proposal['status'], 'pending')

    def propose_manual(self, ref: str, claim: str, date: str = '1975', job: str = '1') -> list[str]:
        return ['proposal', 'create', job, '--evidence', ref, '--claim', claim,
                '--justification', 'Acta fechada', '--layer', 'edificios', '--sector', 'norte',
                '--date', date, '--uncertainty', 'Mes desconocido']

    def test_manual_cli_from_local_file_without_agent(self) -> None:
        self.cli('job', 'create', '--fixture', '--model-calls', '0', '--tool-calls', '0')
        path = self.workspace / 'acta.txt'
        path.write_text('1975: taller y anexo en el norte.')
        self.assertNotEqual(self.invoke('job', 'import', '1', '--file', str(path)).returncode, 0)
        job = self.cli('job', 'import', '1', '--file', str(path), '--authorize')
        self.assertEqual(job['proposals'], [])
        ref = job['candidates'][0]['evidence_id']
        evidence = self.cli('evidence', 'show', ref)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(evidence['sha256'], digest)
        self.assertEqual(evidence['acquisitions'][0]['url'], path.resolve().as_uri())
        path.unlink()
        publish = ('snapshot', 'publish', '1', '--crs', 'EPSG:25831')
        proposals = [self.cli(*self.propose_manual(ref, claim)) for claim in
                     ('Taller', 'Garaje', 'Descartada', 'Ilegible', 'Pendiente')]
        self.assertTrue(all(p['status'] == 'pending' and p['decisions'] == [] for p in proposals))
        self.assertNotEqual(self.invoke(*publish).returncode, 0)
        self.assertFalse((self.workspace / 'snapshots').exists())
        for p, action in zip(proposals, ('accept', 'correct', 'reject', 'unresolvable')):
            correction = ['--claim', 'Anexo', '--uncertainty', 'Uso incierto'] if action == 'correct' else []
            self.cli('proposal', 'review', p['id'], action, '--reason', 'Lectura del acta', *correction)
        job = self.cli('job', 'status', '1')
        self.assertEqual(job['status'], 'waiting_for_review')
        self.assertEqual([p['status'] for p in job['proposals']],
                         ['accepted', 'corrected', 'rejected', 'unresolvable', 'pending'])
        corrected = job['proposals'][1]
        self.assertEqual(corrected['claim'], 'Garaje')
        self.assertEqual(corrected['decisions'][0]['corrected_claim'], 'Anexo')
        self.assertEqual(corrected['decisions'][0]['reason'], 'Lectura del acta')
        draft = self.cli('report', 'generate', '1', '--crs', 'EPSG:25831')
        self.assertFalse((self.workspace / 'snapshots').exists())
        first = self.cli(*publish)
        self.assertEqual(first['version'], 1)
        self.assertEqual([o['claim'] for o in first['observations']], ['Taller', 'Anexo'])
        gap, = first['gaps']
        self.assertEqual(gap['proposal_id'], proposals[3]['id'])
        self.assertEqual((gap['status'], gap['layer'], gap['sector'], gap['interval']),
                         ('unresolvable', 'edificios', 'norte', [1975, 1975]))
        self.assertEqual(first['hashes']['evidence'], {ref: digest})
        self.assertEqual(first['rights'], {ref: 'cleared'})
        self.assertEqual([u['description'] for u in first['uncertainties']], ['Mes desconocido', 'Uso incierto'])
        detail = first['observations'][1]['manual']
        self.assertEqual(detail['acquisition']['candidate_id'], job['candidates'][0]['id'])
        self.assertEqual(detail['acquisition']['sha256'], digest)
        self.assertEqual(detail['author'], 'manual')
        self.assertEqual(detail['job_id'], 1)
        self.assertEqual((detail['interval'], detail['precision']), ([1975, 1975], 'year'))
        self.assertEqual((detail['layer'], detail['sector']), ('edificios', 'norte'))
        self.assertEqual(detail['justification'], 'Acta fechada')
        for output in (draft, first):
            report = (self.workspace / output['report_path']).read_text()
            for text in ('Autoría manual', digest, 'Anexo', 'Lectura del acta', 'Mes desconocido'):
                self.assertIn(text, report)
            for excluded in ('Descartada', 'Ilegible', 'Pendiente', str(path)):
                self.assertNotIn(excluded, report + json.dumps(first))
        originals = {self.workspace / first[k] for k in ('path', 'report_path')}
        saved = {p: p.read_bytes() for p in originals}
        self.cli('proposal', 'review', proposals[0]['id'], 'reject', '--reason', 'Nueva lectura')
        second = self.cli(*publish)
        self.assertEqual(second['version'], 2)
        self.assertEqual([o['claim'] for o in second['observations']], ['Anexo'])
        self.assertEqual(saved, {p: p.read_bytes() for p in originals})
        job = self.cli('job', 'status', '1')
        self.assertEqual(job['status'], 'completed')
        self.assertEqual(len(job['proposals'][0]['decisions']), 2)
        for key in ('model_calls', 'tool_calls', 'remote_cost_micros', 'download_bytes'):
            self.assertEqual(job['usage'][key], 0)
        self.assertFalse(any('model' in event or 'transfer' in event for event in job['events']))

    def test_manual_cli_checks_scope_integrity_and_current_rights(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        self.cli('job', 'create', '--fixture')
        refs = []
        for i in range(2):
            path = self.workspace / f'acta-{i}.txt'
            path.write_text(f'Acta sintética {i}. ' * 100)
            job = self.cli('job', 'import', '1', '--file', str(path), '--authorize')
            refs.append(job['candidates'][-1]['evidence_id'])
        ref, other = refs
        for args in (self.propose_manual(ref, 'Ajena', job='2'), self.propose_manual('inexistente', 'X'),
                     self.propose_manual(ref, ' '), self.propose_manual(ref, 'X', '1976/1974'),
                     self.propose_manual(ref, 'X', '1900'), self.propose_manual(ref, 'X', 'ayer')):
            self.assertNotEqual(self.invoke(*args).returncode, 0)
        self.assertEqual(self.cli('job', 'status', '1')['proposals'], [])
        proposal = self.cli(*self.propose_manual(ref, 'Restringida', 'unknown'))
        self.assertEqual(proposal['manual']['interval'], [None, None])
        self.cli('proposal', 'review', proposal['id'], 'accept', '--reason', 'Verificada')
        self.cli('evidence', 'restrict', ref, 'restricted', '--reason', 'Sin autorización')
        self.assertNotEqual(self.invoke(*self.propose_manual(ref, 'Otra')).returncode, 0)
        self.assertNotEqual(self.invoke('proposal', 'review', proposal['id'], 'accept', '--reason', 'X').returncode, 0)
        publish = ('snapshot', 'publish', '1', '--crs', 'EPSG:4326')
        self.assertNotEqual(self.invoke(*publish).returncode, 0)
        allowed = self.cli(*self.propose_manual(other, 'Permitida', '1974/1976'))
        self.cli('proposal', 'review', allowed['id'], 'accept', '--reason', 'Verificada')
        snapshot = self.cli(*publish)
        self.assertEqual(snapshot['observations'][0]['intervals'], {other: [1974, 1976]})
        self.assertNotIn(ref, json.dumps(snapshot))
        self.assertNotIn(proposal['id'], json.dumps(snapshot))
        (self.workspace / 'blobs' / snapshot['hashes']['evidence'][other]).write_bytes(b'changed')
        self.assertNotEqual(self.invoke(*publish).returncode, 0)

    def test_review_and_publish_versioned_immutable_snapshot(self) -> None:
        job_id = str(self.cli('job', 'create', '--fixture')['id'])
        proposals = self.cli('job', 'run', job_id)['proposals']
        presence, vacant = [proposal['id'] for proposal in proposals]

        accepted = self.cli('proposal', 'review', presence, 'accept',
                            '--reason', 'El plano y el acta son concordantes.',
                            '--confidence', 'documented')
        corrected = self.cli('proposal', 'review', vacant, 'correct',
                             '--reason', 'Se descarta la inferencia de solar vacío.',
                             '--uncertainty', 'La parcela no es legible.',
                             '--claim', 'No se puede determinar el estado de la parcela 2.')
        self.assertEqual(accepted['action'], 'accepted')
        self.assertEqual(corrected['action'], 'corrected')
        reviewed = self.cli('job', 'status', job_id)['proposals']
        self.assertEqual(reviewed[0]['status'], 'accepted')
        self.assertEqual(reviewed[1]['status'], 'corrected')
        self.assertEqual(reviewed[1]['claim'], 'La parcela 2 estaba vacía.')
        self.assertEqual(reviewed[1]['decisions'][0]['corrected_claim'],
                         'No se puede determinar el estado de la parcela 2.')

        first = self.cli('snapshot', 'publish', job_id, '--crs', 'EPSG:25831')
        first_path = self.workspace / first['path']
        report_path = self.workspace / first['report_path']
        original_bytes = first_path.read_bytes()
        self.assertEqual(json.loads(original_bytes), first)
        self.assertEqual(first['version'], 1)
        self.assertTrue(first['id'])
        self.assertTrue(first['engine_version'])
        self.assertEqual(first['schema_version'], 2)
        self.assertEqual(first['observations'][0]['confidence'], 'documented')
        self.assertIsNone(first['observations'][1]['confidence'])
        self.assertEqual(first['observations'][0]['intervals'],
                         {'acta': [1974, 1974], 'plano': [1974, 1975]})
        self.assertEqual(first['observations'][1]['intervals'], {'plano': [1974, 1975]})
        job = self.cli('job', 'status', job_id)
        self.assertEqual(job['status'], 'completed')
        self.assertEqual(job['events'][-1]['status'], 'completed')
        self.assertEqual(first['area'], 'Sector sintético A')
        self.assertEqual(first['period'], [1974, 1978])
        self.assertEqual(first['crs'], 'EPSG:25831')
        self.assertEqual([item['claim'] for item in first['observations']], [
            'El edificio A figura en el plano de 1974–1975.',
            'No se puede determinar el estado de la parcela 2.',
        ])
        self.assertEqual(first['uncertainties'], [
            {'proposal_id': vacant, 'description': 'La parcela no es legible.'},
        ])
        self.assertEqual(first['gaps'], [])
        self.assertEqual(set(first['rights']), {'acta', 'plano'})
        self.assertTrue(all(first['hashes']['evidence'].values()))
        self.assertEqual(len(first['hashes']['content_sha256']), 64)
        report = report_path.read_text(encoding='utf-8')
        self.assertIn('# Snapshot de investigación v1', report)
        self.assertIn(f'Propuesta `{presence}`', report)
        self.assertIn('Evidencia `acta`', report)
        self.assertIn(first['hashes']['evidence']['acta'], report)

        self.cli('proposal', 'review', presence, 'correct',
                 '--reason', 'La fecha exacta sigue siendo un intervalo.',
                 '--claim', 'El edificio A figura en el plano fechado entre 1974 y 1975.')
        second = self.cli('snapshot', 'publish', job_id, '--crs', 'EPSG:25831')
        self.assertEqual(second['version'], 2)
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(second['uncertainties'], first['uncertainties'])
        self.assertEqual(report_path.read_text(encoding='utf-8'), report)
        history = self.cli('job', 'status', job_id)['proposals'][0]['decisions']
        self.assertEqual([d['action'] for d in history], ['accepted', 'corrected'])
        self.assertIn(history[-1]['corrected_claim'],
                      [o['claim'] for o in second['observations']])
        self.assertNotEqual(second['hashes']['content_sha256'],
                            first['hashes']['content_sha256'])
        self.assertEqual(first_path.read_bytes(), original_bytes)
        self.assertTrue((self.workspace / second['path']).is_file())

    def test_rejected_pending_and_unresolvable_proposals_do_not_become_observations(self) -> None:
        job_id = str(self.cli('job', 'create', '--fixture')['id'])
        proposals = self.cli('job', 'run', job_id)['proposals']
        rejected, unresolved = [proposal['id'] for proposal in proposals]
        self.cli('proposal', 'review', rejected, 'reject',
                 '--reason', 'Las fuentes no sostienen esta interpretación.')
        self.cli('proposal', 'review', unresolved, 'unresolvable',
                 '--reason', 'Hace falta una imagen legible de la parcela 2.')
        result = self.invoke('snapshot', 'publish', job_id, '--crs', 'EPSG:25831')
        self.assertNotEqual(result.returncode, 0)
        report = self.cli('report', 'generate', job_id, '--crs', 'EPSG:25831')
        self.assertEqual(report['observations'], 0)
        self.assertEqual(report['gaps'], [{
            'proposal_id': unresolved,
            'description': 'Hace falta una imagen legible de la parcela 2.',
        }])
        self.assertNotIn(rejected, (self.workspace / report['report_path']).read_text())

        pending_job = str(self.cli('job', 'create', '--fixture')['id'])
        self.cli('job', 'run', pending_job)
        result = self.invoke('snapshot', 'publish', pending_job, '--crs', 'EPSG:25831')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.workspace / 'snapshots').exists())

    def test_transfer_authorization_is_persisted_without_sending_content(self) -> None:
        self.cli('evidence', 'import', '--fixture')
        job_id = str(self.cli('job', 'create', '--fixture')['id'])
        self.cli('job', 'authorize-transfer', job_id, 'acta')
        job = self.cli('job', 'status', job_id)
        self.assertEqual(job['status'], 'pending')
        self.assertEqual(job['events'][-1]['authorization'], 'remote_original')
        self.assertEqual(job['events'][-1]['evidence'], 'acta')
        self.assertEqual(job['events'][-1]['sha256'], self.cli('evidence', 'show', 'acta')['sha256'])
        self.assertFalse(any('transfer' in event for event in job['events']))

    def test_restriction_after_review_blocks_publication_even_for_a_gap(self) -> None:
        job_id = str(self.cli('job', 'create', '--fixture')['id'])
        proposal = self.cli('job', 'run', job_id)['proposals'][0]['id']
        self.cli('proposal', 'review', proposal, 'unresolvable', '--reason', 'Texto reservado')
        private = self.cli('evidence', 'restrict', 'acta', 'private', '--reason', 'Archivo familiar')
        self.assertEqual(private['rights'], 'private')
        self.assertEqual(private['restriction'], 'Archivo familiar')
        self.cli('evidence', 'import', '--fixture')
        result = self.invoke('snapshot', 'publish', job_id, '--crs', 'EPSG:25831')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Evidencia no autorizada: acta', result.stderr)
        self.assertFalse((self.workspace / 'snapshots').exists())
        self.assertFalse((self.workspace / 'reports').exists())
        self.assertEqual(self.cli('job', 'status', job_id)['status'], 'waiting_for_review')

    def test_import_and_inspect_offline(self) -> None:
        self.assertEqual(self.cli('evidence', 'list'), [])
        self.cli('evidence', 'import', '--fixture')
        items = self.cli('evidence', 'list')
        self.assertEqual({item['id']: item['rights'] for item in items}, {
            'acta': 'cleared', 'plano': 'cleared', 'nota': 'cleared',
            'foto': 'reference_only',
        })
        plan = self.cli('evidence', 'show', 'plano')
        self.assertEqual(plan['years'], [1974, 1975])
        self.assertEqual(plan['coverage'], 'Sector sintético A, parcelas 1 y 2')
        self.assertIn('desconocido', plan['description'])
        note = self.cli('evidence', 'show', 'nota')
        self.assertEqual(note['years'], [1978, 1978])
        photo = self.cli('evidence', 'show', 'foto')
        self.assertIsNone(photo['sha256'])
        self.assertIsNone(photo['years'])
        self.assertIsNone(photo['coverage'])
        self.assertEqual(photo['rights'], 'reference_only')
        self.assertEqual(photo['restriction'], 'Sin permiso de reproducción')
        self.assertEqual(photo['acquisitions'][0]['url'], 'https://archivo.example/foto')

    def test_proposal_examples_are_linked_but_not_reviewed(self) -> None:
        self.cli('evidence', 'import', '--fixture')
        plan = self.cli('evidence', 'show', 'plano')
        examples = {p['claim']: p for p in plan['proposals']}
        supported = examples['El edificio A figura en el plano de 1974–1975.']
        self.assertEqual(set(supported['evidence']), {'acta', 'plano'})
        unsupported = examples['La parcela 2 estaba vacía.']
        self.assertEqual(unsupported['evidence'], ['plano'])
        for proposal in (supported, unsupported):
            self.assertTrue(proposal['justification'])
            self.assertEqual(proposal['status'], 'pending')
        self.assertEqual(self.cli('evidence', 'show', 'foto')['proposals'], [])

    def test_duplicate_and_reimport_preserve_sources_and_originals(self) -> None:
        self.cli('evidence', 'import', '--fixture')
        act = self.cli('evidence', 'show', 'acta')
        self.assertEqual([a['url'] for a in act['acquisitions']],
                         ['https://archivo.example/acta', 'https://prensa.example/copia'])
        self.assertEqual(len({a['source'] for a in act['acquisitions']}), 2)
        blobs = list((self.workspace / 'blobs').iterdir())
        self.assertEqual(len(blobs), 3)
        for blob in blobs:
            self.assertEqual(hashlib.sha256(blob.read_bytes()).hexdigest(), blob.name)
        original = self.workspace / 'blobs' / act['sha256']
        self.assertIn('se terminó en 1974', original.read_text(encoding='utf-8'))
        modified = original.stat().st_mtime_ns
        self.cli('init')
        self.cli('evidence', 'import', '--fixture')
        self.assertEqual(self.cli('evidence', 'show', 'acta'), act)
        self.assertEqual(original.stat().st_mtime_ns, modified)
