import hashlib
import json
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

    def cli(self, *args: str) -> Any:
        result = subprocess.run(
            [sys.executable, '-m', 'retropalma', 'research', '--workspace',
             str(self.workspace), *args],
            capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1],
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_fixture_job_starts_pending(self) -> None:
        job = self.cli('job', 'create', '--fixture')
        self.assertEqual(job['status'], 'pending')
        self.assertEqual(job['period'], [1974, 1978])
        self.assertEqual(job['area'], 'Sector sintético A')
        self.assertTrue(job['objective'])
        self.assertEqual(self.cli('job', 'status', str(job['id'])), job)
        self.assertEqual(self.cli('evidence', 'list'), [])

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
