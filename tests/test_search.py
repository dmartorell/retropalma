from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
import sys
from typing import Any
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from retropalma import __main__, search


URL = 'https://upload.wikimedia.org/wikipedia/commons/f/ff/Palma_de_Mallorca%2C_1928.png'
RESPONSE = json.dumps({'query': {'pages': {'1': {
    'title': 'File:Palma de Mallorca, 1928.png', 'imageinfo': [{'url': URL + '?utm_source=x'}]
}}}}).encode()


class CommonsContract(unittest.TestCase):
    def test_prefix_search_returns_only_public_metadata(self) -> None:
        def fetch(url: str) -> bytes:
            self.assertEqual(urlsplit(url).hostname, 'commons.wikimedia.org')
            self.assertEqual(parse_qs(urlsplit(url).query)['gaiprefix'], ['Palma & Sóller'])
            return RESPONSE

        provider: search.SearchProvider = search.Commons()
        self.assertEqual(provider.search('Palma & Sóller', fetch), [
            search.Candidate('File:Palma de Mallorca, 1928.png', URL)])
        self.assertEqual(provider.search('Palma', lambda _: b'{"batchcomplete":""}'), [])
        for response in (b'{"error":{"code":"busy"}}', b'not JSON', b'{"query":{}}'):
            with self.assertRaises(ValueError):
                provider.search('Palma', lambda _: response)


class Response(BytesIO):
    status = 200
    length = None


class SearchCLI(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workspace = Path(directory.name)
        self.cli('init')
        self.cli('job', 'create', '--fixture')
        connection = patch('http.client.HTTPSConnection')
        self.http = connection.start()
        self.addCleanup(connection.stop)
        self.reply = self.http.return_value.getresponse

    def cli(self, *args: str) -> Any:
        argv = ['retropalma', 'research', '--workspace', str(self.workspace), *args]
        with patch.object(sys, 'argv', argv), redirect_stdout(StringIO()) as output:
            __main__.main()
        return json.loads(output.getvalue())

    def test_redirect_and_restricted_duplicate_never_grant_reuse(self) -> None:
        path = self.workspace / 'archive.bin'
        path.write_bytes(b'restricted')
        job = self.cli('job', 'import', '1', '--file', str(path), '--authorize')
        ref = job['candidates'][0]['evidence_id']
        self.cli('evidence', 'restrict', ref, 'private', '--reason', 'Archivo privado')
        self.cli('job', 'import', '1', '--url', URL)
        redirect = Response(b'')
        redirect.status = 302
        self.reply.side_effect = [redirect, Response(path.read_bytes())]
        for _ in range(2):
            with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                self.cli('job', 'acquire', '1', '2', '--authorize')
        self.assertEqual(self.http.call_count, 2)
        item = self.cli('evidence', 'show', ref)
        self.assertEqual(item['rights'], 'private')
        self.assertEqual(len(item['acquisitions']), 1)
        self.assertIsNone(self.cli('job', 'status', '1')['candidates'][1]['evidence_id'])

    def test_cancellation_stops_reading_and_never_creates_evidence(self) -> None:
        self.cli('job', 'import', '1', '--url', URL)

        def cancel() -> None:
            self.cli('job', 'cancel', '1')

        class Interrupted(Response):
            def read1(self, size: int | None = -1, /) -> bytes:
                if self.tell():
                    raise AssertionError('Continúa descargando tras la cancelación')
                cancel()
                return super().read1(2)

        self.reply.return_value = Interrupted(b'abcdef')
        job = self.cli('job', 'acquire', '1', '1', '--authorize')
        self.assertEqual(job['status'], 'cancelled')
        self.assertEqual(job['usage']['download_bytes'], 2)
        self.assertEqual(self.cli('evidence', 'list'), [])

    def test_transfer_grant_does_not_erase_collection_pause(self) -> None:
        self.cli('evidence', 'import', '--fixture')
        query = ('job', 'search', '1', '--provider', 'commons', '--public-query', 'Palma')
        self.assertEqual(self.cli(*query, '--download-bytes', '0')['status'], 'paused_limit')
        self.cli('job', 'authorize-transfer', '1', 'acta')
        self.reply.return_value = Response(RESPONSE)
        job = self.cli(*query, '--download-bytes', '10000')
        self.assertEqual(job['status'], 'pending')
        self.assertEqual(job['candidates'][0]['url'], URL)

    def test_manual_url_needs_authorization_and_budget_for_this_job(self) -> None:
        self.cli('job', 'import', '1', '--url', URL)
        self.cli('job', 'create', '--fixture')
        with redirect_stderr(StringIO()):
            for args in [('acquire', '1', '1'), ('acquire', '2', '1', '--authorize'),
                         ('search', '1', '--public-query', 'Palma'),
                         ('import', '1', '--url', URL.replace('org/', 'org.evil/')),
                         ('import', '1', '--url', URL.rsplit('/', 1)[0] + '/%2e%2e')]:
                with self.assertRaises(SystemExit):
                    self.cli('job', *args)
        acquire = ('job', 'acquire', '1', '1', '--authorize')
        paused = self.cli(*acquire, '--tool-calls', '0')
        self.assertEqual(paused['status'], 'paused_limit')
        self.http.assert_not_called()
        self.reply.side_effect = [Response(b'abcdef'), Response(b'abcdef')]
        paused = self.cli(*acquire, '--tool-calls', '2', '--download-bytes', '3')
        self.assertEqual(paused['events'][-1]['limit'], 'download_bytes')
        self.assertEqual(paused['usage']['download_bytes'], 3)
        self.assertEqual(self.cli('evidence', 'list'), [])
        resumed = self.cli(*acquire, '--download-bytes', '20')
        self.assertEqual(resumed['usage']['download_bytes'], 9)
        self.assertEqual(resumed['status'], 'paused_limit')
        self.assertEqual(resumed['events'][-1]['limit'], 'tool_calls')
        self.assertEqual(len(self.cli('evidence', 'list')), 1)

    def test_report_separates_manual_automatic_and_reused_content(self) -> None:
        path = self.workspace / 'manual.bin'
        path.write_bytes(b'\xffabc')
        self.cli('job', 'import', '1', '--file', str(path), '--authorize')
        self.http.assert_not_called()
        self.reply.side_effect = [Response(RESPONSE), Response(path.read_bytes())]
        self.cli('job', 'search', '1', '--provider', 'commons', '--public-query', 'Palma')
        job = self.cli('job', 'acquire', '1', '2', '--authorize')
        evidence = self.cli('evidence', 'list')
        self.assertEqual(len(evidence), 1)
        self.assertEqual(len(self.cli('evidence', 'show', evidence[0]['id'])['acquisitions']), 2)
        self.assertEqual(job['candidates'][1]['reused'], 1)
        self.cli('job', 'run', '1')
        snapshot = self.cli('snapshot', 'publish', '1', '--crs', 'EPSG:25831')
        report = (self.workspace / snapshot['report_path']).read_text()
        for label in ('Hallazgos automáticos', 'Aportaciones manuales', 'Recursos previos'):
            self.assertIn(label + ': 1', report)
        self.assertNotIn(str(path), report)
        self.assertNotIn(evidence[0]['id'], str(snapshot))

    def test_search_then_explicit_acquisition(self) -> None:
        self.reply.side_effect = [Response(RESPONSE), Response(b'abc')]
        job = self.cli('job', 'search', '1', '--provider', 'commons', '--public-query', 'Palma')
        self.assertEqual(job['candidates'][0]['url'], URL)
        self.assertEqual(self.cli('evidence', 'list'), [])
        self.assertEqual(self.http.call_count, 1)
        job = self.cli('job', 'acquire', '1', '1', '--authorize')
        item = self.cli('evidence', 'show', job['candidates'][0]['evidence_id'])
        self.assertEqual(item['sha256'], 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
        self.assertEqual(item['acquisitions'][0]['url'], URL)
        self.assertEqual(job['usage']['download_bytes'], len(RESPONSE) + 3)
        self.assertEqual(job['usage']['tool_calls'], 2)
        self.assertEqual(self.cli('job', 'run', '1')['status'], 'waiting_for_review')
