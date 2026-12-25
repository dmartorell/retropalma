import base64
from contextlib import closing, redirect_stderr, redirect_stdout
import hashlib
from io import BytesIO, StringIO
import json
import math
import sqlite3
import sys
from typing import Any
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from retropalma import __main__, maps, regions, search
from retropalma.local import LocalModel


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


class MapsContract(unittest.TestCase):
    def test_catalog_filters_by_period_and_service_extent_not_by_known_flights(self) -> None:
        directory = {'services': [{'name': f'cim/foto{year}', 'type': 'ImageServer'}
                                  for year in (1950, 1976, 1978)]}
        requests = []

        def fetch(url: str) -> bytes:
            requests.append(url)
            if '/rest/services/cim?' in url:
                return json.dumps(directory).encode()
            if 'WMSServer' in url:
                return bounds(3 if '1978' in url else 2)
            return json.dumps({'title': 'Vuelo 1976', 'description': 'Aerial survey 1976-05-12'}).encode()

        provider: search.SearchProvider = maps.Maps('idemallorca', (2.6, 39.5, 2.7, 39.6),
                                                       {'principal': [1970, 1980]})
        items = provider.search('fmm-v1', fetch)
        self.assertEqual([item.title for item in items], ['Vuelo 1976'])
        self.assertFalse(any('1950' in url for url in requests))
        self.assertEqual(items[0].metadata['years_mentioned'], [1976])
        self.assertEqual(items[0].metadata['period'], 'principal')
        self.assertEqual(items[0].metadata['bbox'], [2, 39, 4, 40])
        with self.assertRaises(ValueError):
            provider.resource(items[0].url)


def bounds(west: int) -> bytes:
    return f'''<WMS_Capabilities xmlns="http://www.opengis.net/wms"><Capability><Layer>
        <EX_GeographicBoundingBox><westBoundLongitude>{west}</westBoundLongitude>
        <southBoundLatitude>39</southBoundLatitude><eastBoundLongitude>4</eastBoundLongitude>
        <northBoundLatitude>40</northBoundLatitude></EX_GeographicBoundingBox>
        </Layer></Capability></WMS_Capabilities>'''.encode()


def capabilities(layer: str) -> bytes:
    return f'''<WMS_Capabilities xmlns="http://www.opengis.net/wms" version="1.3.0">
        <Service><MaxWidth>4096</MaxWidth><MaxHeight>4096</MaxHeight></Service>
        <Capability><Request><GetMap><Format>image/png</Format></GetMap></Request>
        <Layer><CRS>EPSG:4326</CRS><Layer><Name>{layer}</Name></Layer></Layer>
        </Capability></WMS_Capabilities>'''.encode()


def png(size: int = 1024) -> bytes:
    from PIL import Image
    data = BytesIO()
    Image.new('RGB', (size, size)).save(data, 'PNG')
    return data.getvalue()


class Response(BytesIO):
    def getheader(self, key: str) -> str:
        return 'image/png' if self.getvalue().startswith(b'\x89PNG') else 'text/xml'
    status = 200
    length: int | None = None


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

    def local_adapter(self, *answers: dict[str, Any]) -> Mock:
        weights = self.workspace / 'model.gguf'
        weights.write_bytes(b'controlled')
        self.local = ('--model', 'local', '--gguf', str(weights))
        digest = patch.object(LocalModel, 'digest', hashlib.sha256(b'controlled').hexdigest())
        digest.start()
        self.addCleanup(digest.stop)
        llama = Mock()
        modules = patch.dict(sys.modules, {'llama_cpp': llama})
        modules.start()
        self.addCleanup(modules.stop)
        generate = llama.Llama.return_value.create_chat_completion
        generate.side_effect = [dict(usage=dict(prompt_tokens=10, completion_tokens=5), choices=[
            dict(finish_reason='stop', message=dict(content=json.dumps(answer)))]) for answer in answers]
        return generate

    def test_fmm_reads_only_linked_text_and_resumes_to_human_review(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '1')
        for job_id, name, content in [('1', 'other.txt', b'OTRO ENCARGO'),
                                      ('2', 'foto-secreta.png', b'\x89PNG\x00'),
                                      ('2', 'acta.txt', b'1975: taller en el sector norte.')]:
            path = self.workspace / name
            path.write_bytes(content)
            job = self.cli('job', 'import', job_id, '--file', str(path), '--authorize')
        ref = job['candidates'][-1]['evidence_id']
        generate = self.local_adapter(dict(tool='list_evidence', arguments={}), dict(tool='propose_text', arguments=dict(
            evidence=ref, date='1975', sector='sector norte', claim='1975: taller en el sector norte.',
            justification='El acta documenta el taller.', uncertainty='Día desconocido.')), dict(done=True))
        paused = self.cli('job', 'run', '2', *self.local)
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertNotIn('taller', str(paused))
        result = self.cli('job', 'resume', '2', *self.local, '--model-calls', '3')
        self.assertEqual(result['status'], 'waiting_for_review')
        prompts = str(generate.call_args_list)
        self.assertIn('taller en el sector norte', prompts)
        for forbidden in ('OTRO ENCARGO', 'foto-secreta', 'parcela 1'):
            self.assertNotIn(forbidden, prompts)
        proposal, = result['proposals']
        self.assertEqual(proposal['evidence'], [ref])
        for detail in ('1975', 'sector norte', 'Día desconocido'):
            self.assertIn(detail, proposal['justification'])
        self.assertEqual(len(self.cli('evidence', 'list')), 3)

    def test_fmm_revocation_on_resume_leaves_only_a_gap(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '1')
        path = self.workspace / 'source.txt'
        path.write_text('1978: DOCUMENTO PRIVADO del sector norte.')
        job = self.cli('job', 'import', '2', '--file', str(path), '--authorize')
        ref = job['candidates'][0]['evidence_id']
        generate = self.local_adapter(dict(tool='list_evidence', arguments={}),
                                      dict(tool='replan', arguments={'reason': 'Buscar actas'}), dict(done=True))
        self.cli('job', 'run', '2', *self.local)
        blob = self.workspace / 'blobs' / ref.removeprefix('sha256-')
        blob.write_bytes(b'altered')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'resume', '2', *self.local, '--model-calls', '4')
        self.assertEqual(generate.call_count, 1)
        self.cli('evidence', 'restrict', ref, 'private', '--reason', 'Revocado')
        job = self.cli('job', 'resume', '2', *self.local)
        self.assertEqual(job['status'], 'waiting_for_review')
        self.assertEqual(job['proposals'], [])
        self.assertNotIn('DOCUMENTO PRIVADO', str(generate.call_args_list))
        self.assertEqual(job['usage']['replans'], 1)

    def test_fmm_rejects_foreign_references_and_transfer_grants(self) -> None:
        path = self.workspace / 'other.txt'
        path.write_text('1978: taller en sector norte.')
        job = self.cli('job', 'import', '1', '--file', str(path), '--authorize')
        ref = job['candidates'][0]['evidence_id']
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        self.local_adapter(dict(tool='list_evidence', arguments={}), dict(tool='propose_text', arguments=dict(
            evidence=ref, date='1978', sector='norte', claim=path.read_text(),
            justification='Acta', uncertainty='Día desconocido.')), dict(done=True))
        result = self.cli('job', 'run', '2', *self.local)
        self.assertEqual(result['proposals'], [])
        self.assertTrue(any('error' in e.get('result', {}) for e in result['events']))
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'authorize-transfer', '2', ref)

    def test_fmm_requires_a_literal_dated_sector_and_rejects_fixture_tools(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        path = self.workspace / 'source.txt'
        path.write_text('1978: taller en sector norte.\n1990: taller en sector norte.')
        job = self.cli('job', 'import', '2', '--file', str(path), '--authorize')
        ref = job['candidates'][0]['evidence_id']
        args = dict(evidence=ref, claim='1978: taller en sector norte.', date='1978', sector='norte',
                    justification='Acta', uncertainty='Mes desconocido')
        invalid = [{'claim': 'Taller permanente en el norte desde 1978.'}, {'sector': 'sur'},
                   {'uncertainty': ' '}, {'claim': '1990: taller en sector norte.', 'date': '1990'}]
        self.local_adapter(dict(tool='list_evidence', arguments={}), dict(tool='import_fixture', arguments={}),
                           *(dict(tool='propose_text', arguments={**args, **change}) for change in invalid),
                           dict(done=True))
        job = self.cli('job', 'run', '2', *self.local)
        self.assertEqual(job['proposals'], [])
        self.assertEqual(len(self.cli('evidence', 'list')), 1)
        self.assertEqual(sum('error' in e.get('result', {}) for e in job['events']), 5)

    def test_fmm_reviews_and_publishes_only_verified_observations(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        answers = [dict(tool='list_evidence', arguments={})]
        refs = []
        for year in range(1971, 1975):
            claim = f'{year}: taller en sector norte.'
            url = f'https://upload.wikimedia.org/wikipedia/commons/a/aa/Acta{year}.txt'
            job = self.cli('job', 'import', '2', '--url', url)
            self.reply.side_effect = [Response(claim.encode())]
            job = self.cli('job', 'acquire', '2', str(job['candidates'][-1]['id']), '--authorize')
            ref = job['candidates'][-1]['evidence_id']
            refs.append(ref)
            answers.append(dict(tool='propose_text', arguments=dict(evidence=ref, claim=claim, date=str(year),
                                sector='norte', justification='Acta fechada.', uncertainty='Mes desconocido.')))
        self.local_adapter(*answers, dict(done=True))
        job = self.cli('job', 'run', '2', *self.local)
        self.assertEqual(len(job['proposals']), 4)
        publish = ('snapshot', 'publish', '2', '--crs')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli(*publish, 'EPSG:4326')
        for proposal, action in zip(job['proposals'], ('accept', 'correct', 'reject', 'unresolvable')):
            correction = ['--claim', '1972: local en sector norte.'] if action == 'correct' else []
            self.cli('proposal', 'review', proposal['id'], action, '--reason', 'Revisión manual', *correction)
        reviewed = self.cli('job', 'status', '2')['proposals']
        self.assertEqual([p['decisions'][0]['action'] for p in reviewed],
                         ['accepted', 'corrected', 'rejected', 'unresolvable'])
        self.assertEqual(reviewed[1]['claim'], '1972: taller en sector norte.')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli(*publish, 'EPSG:25831')
        snapshot = self.cli(*publish, 'EPSG:4326')
        self.assertEqual((snapshot['area'], snapshot['period'], snapshot['crs']),
                         ('fmm-area-v1', [1970, 1980], 'EPSG:4326'))
        self.assertEqual([obs['claim'] for obs in snapshot['observations']],
                         ['1971: taller en sector norte.', '1972: local en sector norte.'])
        self.assertEqual(snapshot['rights'], dict.fromkeys(refs[:2], 'cleared'))
        self.assertEqual(snapshot['hashes']['evidence'], {r: r.removeprefix('sha256-') for r in refs[:2]})
        self.assertEqual(len(snapshot['gaps']), 1)
        blob = self.workspace / 'blobs' / snapshot['hashes']['evidence'][refs[0]]
        blob.write_bytes(b'changed')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli(*publish, 'EPSG:4326')

    def map_candidate(self, provider: str = 'idemallorca', title: str = 'Foto', year: int = 1979) -> list[str]:
        service, kind, layer = ((f'cim/foto{year}', 'ImageServer', f'foto{year}') if provider == 'idemallorca'
                                else ('imatges/GOIB_Ortofoto_1977_IB', 'MapServer', '0'))
        directory = json.dumps({'services': [{'name': service, 'type': kind}]}).encode()
        self.reply.side_effect = [Response(directory), Response(bounds(2)), Response(json.dumps({'title': title}).encode())]
        job = self.cli('job', 'search', '2', '--provider', provider)
        candidate = job['candidates'][-1]['id']
        grant = self.workspace / f'{provider}.json'
        grant.write_text(json.dumps({'job': 2, 'candidate': candidate, 'provider': provider,
                                     'service': service, 'layer': layer, 'license': 'Contrato 123',
                                     'attribution': 'Archivo', 'authority': 'Permiso firmado 123',
                                     'uses': ['local_research']}))
        return ['job', 'crop', '2', str(candidate), '--layer', layer, '--authorize', '--grant', str(grant)]

    def test_crop_flag_alone_keeps_only_a_reference(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        for command in (args[:-2], args[:6] + args[7:]):
            job = self.cli(*command)
            ref = self.cli('evidence', 'show', job['candidates'][0]['evidence_id'])
            self.assertEqual(ref['rights'], 'reference_only')
            self.assertIsNone(ref['sha256'])
        self.assertEqual(self.http.call_count, 3)

    def visual_crop(self, provider: str, publish: bool) -> str:
        from PIL import Image
        image = Image.new('RGB', (1024, 1024), 'gray')
        for x in range(0, 1024, 64):
            image.paste('white', (x, 0, x + 20, 1024))
        data = BytesIO()
        image.save(data, 'PNG')
        args = self.map_candidate(provider, 'Foto 1978' if provider == 'idemallorca' else 'Foto')
        self.reply.side_effect = [Response(capabilities(args[5])), Response(data.getvalue())]
        item = self.cli(*args)['candidates'][-1]
        path = Path(args[-1])
        grant = json.loads(path.read_text())
        grant.update(evidence_id=item['evidence_id'], uses=['analysis', 'internal_proposals', 'derivatives'])
        if publish:
            grant['uses'].append('publish_data')
        path.write_text(json.dumps(grant))
        self.cli('job', 'visual-rights', '2', args[3], '--grant', str(path))
        return args[3]

    def test_visual_review_by_acquisition_and_resume(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '1')
        self.cli(*self.map_candidate(year=1973)[:6])
        args = self.map_candidate(year=1975)
        self.reply.side_effect = [Response(capabilities('foto1975')), Response(png())]
        self.cli(*args)
        internal = self.visual_crop('idemallorca', False)
        public = self.visual_crop('ideib', True)
        paused = self.cli('job', 'run', '2', '--model', 'visual-simulated')
        self.assertEqual(paused['status'], 'paused_limit')
        first, = paused['proposals']
        self.assertEqual(first['visual']['acquisition']['candidate'], int(internal))
        self.assertEqual(first['visual']['date']['date_status'], 'conflicting')
        self.cli('proposal', 'review', first['id'], 'accept', '--reason', 'Solo interno')
        job = self.cli('job', 'resume', '2', '--model', 'visual-simulated', '--model-calls', '40')
        self.assertEqual(job['status'], 'waiting_for_review')
        self.assertEqual(len(job['proposals']), job['usage']['model_calls'])
        self.assertEqual(sum(p['id'] == first['id'] for p in job['proposals']), 1)
        self.assertEqual([w['use'] for w in job['warnings']], ['download', 'analysis', 'publish_data'])
        self.assertEqual(self.http.call_count, 18)
        self.assertEqual({p['visual']['acquisition']['candidate'] for p in job['proposals']},
                         {int(internal), int(public)})
        accepted, rejected, gap, pending, *_ = [p for p in job['proposals']
                                               if p['visual']['acquisition']['candidate'] == int(public)]
        region = accepted['visual']['region']
        inspected = self.cli('job', 'regions', '2', public, '--region', region['id'])
        self.assertEqual(inspected['region']['window'], region['window'])
        preview = self.cli('job', 'regions', '2', public, '--region', region['id'], '--preview')
        self.assertTrue(base64.b64decode(preview['png_base64']).startswith(b'\x89PNG'))
        self.assertEqual(len(list((self.workspace / 'blobs').iterdir())), 2)
        self.cli('proposal', 'review', accepted['id'], 'correct', '--reason', 'Contraste', '--claim', 'Franja clara')
        self.cli('proposal', 'review', rejected['id'], 'reject', '--reason', 'Artefacto')
        self.cli('proposal', 'review', gap['id'], 'unresolvable', '--reason', 'Duda')
        draft = self.cli('report', 'generate', '2', '--crs', 'EPSG:4326')
        snapshot = self.cli('snapshot', 'publish', '2', '--crs', 'EPSG:4326')
        self.assertEqual(draft['gaps'], snapshot['gaps'])
        limited, *regional, reviewed = snapshot['gaps']
        self.assertEqual(limited, dict(status='pending', job_id=2, period=[1970, 1980],
                                       layer=None, sector=None, reason='Cobertura visual sin verificar',
                                       action='Revisar cobertura y permisos o buscar otra fuente'))
        self.assertEqual(reviewed['reason'], 'Duda')
        self.assertEqual(reviewed['sector'], gap['visual']['sector'])
        self.assertEqual(reviewed['layer'], gap['visual']['acquisition']['layer'])
        for output in (draft, snapshot):
            report = (self.workspace / output['report_path']).read_text()
            self.assertIn('Cobertura visual sin verificar', report)
            for private in ('Solo interno', 'foto1979', first['id'], pending['id'], gap['id'], 'Artefacto'):
                self.assertNotIn(private, report + json.dumps(output))
        observation, = snapshot['observations']
        self.assertEqual(observation['claim'], 'Franja clara')
        self.assertEqual(observation['visual']['date']['nominal_year'], 1977)
        self.assertEqual(len(snapshot['decisions']), 1)
        for excluded in (first, rejected, gap, pending):
            self.assertNotIn(excluded['id'], json.dumps(snapshot))
        saved = {key: (self.workspace / snapshot[key]).read_bytes() for key in ('path', 'report_path')}
        self.cli('proposal', 'review', gap['id'], 'reject', '--reason', 'Descartado')
        second = self.cli('snapshot', 'publish', '2', '--crs', 'EPSG:4326')
        self.assertEqual(second['gaps'], [limited, *regional])
        for key, content in saved.items():
            self.assertEqual((self.workspace / snapshot[key]).read_bytes(), content)
        self.cli('job', 'visual-rights', '2', public, '--revoke', 'Fin del permiso')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('snapshot', 'publish', '2', '--crs', 'EPSG:4326')

    def test_visual_uniform_authorized_image_skips_local_model_and_weights(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        self.reply.side_effect = [Response(capabilities('foto1979')), Response(png())]
        item = self.cli(*args)['candidates'][0]
        path = Path(args[-1])
        grant = json.loads(path.read_text())
        grant.update(evidence_id=item['evidence_id'], uses=['analysis', 'internal_proposals', 'derivatives'])
        path.write_text(json.dumps(grant))
        self.cli('job', 'visual-rights', '2', args[3], '--grant', str(path))
        job = self.cli('job', 'run', '2', '--model', 'visual-local', '--weights', 'missing')
        self.assertEqual(job['usage']['model_calls'], 0)
        self.assertEqual(job['proposals'], [])
        self.assertIn('uniform_valid_pixels', (self.workspace / job['visual_report']).read_text())
        report = ('report', 'generate', '2', '--crs', 'EPSG:4326')
        draft = self.cli(*report)
        limited, = draft['gaps']
        self.assertIsNone(limited['sector'])
        for private in ('foto1979', 'uniform_valid_pixels', item['evidence_id'], job['gaps'][0]['region']):
            self.assertNotIn(private, json.dumps(draft) + (self.workspace / draft['report_path']).read_text())
        grant['uses'].append('publish_data')
        path.write_text(json.dumps(grant))
        self.cli('job', 'visual-rights', '2', args[3], '--grant', str(path))
        authorized = self.cli(*report)
        self.assertEqual(len(authorized['gaps']), len(job['gaps']))
        for gap in authorized['gaps']:
            self.assertEqual(gap['layer'], 'foto1979')
            self.assertTrue(gap['sector'].startswith('WMS '))
        self.cli('job', 'visual-rights', '2', args[3], '--revoke', 'Fin')
        self.assertEqual(self.cli(*report)['gaps'], [limited])
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('snapshot', 'publish', '2', '--crs', 'EPSG:4326')

    def test_visual_timeout_defers_tool_without_repeating_inference(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '1')
        self.visual_crop('idemallorca', True)
        model = ['--model', 'visual-local', '--weights', str(self.workspace)]
        with patch('retropalma.vision.monotonic', return_value=0) as clock:
            def slow_response(request: object) -> str:
                clock.return_value = 4000
                return '{"tool":"abstain","arguments":{}}'

            with patch('retropalma.local_vision.LocalVision.generate', side_effect=slow_response) as generate:
                paused = self.cli('job', 'run', '2', *model)
                self.assertEqual(paused['status'], 'paused_limit')
                self.assertEqual(paused['usage']['tool_calls'], 2)
                resumed = self.cli('job', 'resume', '2', *model, '--time-seconds', '5000')
                self.assertEqual(generate.call_count, 1)
                self.assertEqual(resumed['usage']['tool_calls'], 3)
                self.assertIn('Abstención', str(resumed['gaps']))

    def test_visual_cancellation_discards_in_flight_answer(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        candidate = self.visual_crop('idemallorca', True)
        path = self.workspace / 'idemallorca.json'
        grant = json.loads(path.read_text())
        path.write_text(json.dumps({**grant, 'layer': 'other'}))
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'visual-rights', '2', candidate, '--grant', str(path))

        def cancel(request: object) -> str:
            self.cli('job', 'cancel', '2')
            return '{"tool":"abstain","arguments":{}}'

        with patch('retropalma.local_vision.LocalVision.generate', side_effect=cancel):
            job = self.cli('job', 'run', '2', '--model', 'visual-local', '--weights', str(self.workspace))
        self.assertEqual(job['status'], 'cancelled')
        self.assertEqual(job['usage']['model_calls'], 1)
        self.assertEqual(job['gaps'], [])
        self.assertEqual(job['proposals'], [])

    def test_visual_invalidated_results_on_resume_and_review(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '1')
        first = self.visual_crop('idemallorca', True)
        self.visual_crop('ideib', True)
        paused = self.cli('job', 'run', '2', '--model', 'visual-simulated')
        original, = paused['proposals']
        revoked = self.cli('job', 'visual-rights', '2', first, '--revoke', 'Caducado')
        self.assertIn('revocado', revoked['warnings'][0]['reason'])
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('proposal', 'review', original['id'], 'accept', '--reason', 'No válido')
        resumed = self.cli('job', 'resume', '2', '--model', 'visual-simulated', '--model-calls', '2')
        self.assertIn('unavailable', resumed['proposals'][0])
        second = resumed['proposals'][1]
        self.assertEqual(second['evidence'], original['evidence'])
        blob = self.workspace / 'blobs' / second['visual']['acquisition']['sha256']
        blob.write_bytes(blob.read_bytes() + b'changed')
        job = self.cli('job', 'resume', '2', '--model', 'visual-simulated', '--model-calls', '3')
        self.assertEqual(job['usage']['model_calls'], 2)
        self.assertIn('SHA-256', str(job['warnings']))
        self.assertIn('unavailable', job['proposals'][1])

    def test_visual_local_contract_pixels_abstention_and_excluded_point(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        self.visual_crop('idemallorca', True)
        with patch('retropalma.local_vision.LocalVision.generate') as generate:
            generate.side_effect = iter([
                '{"tool":"propose_visual","arguments":{"x":0,"y":0,"feature":"bright_band",'
                '"interpretation":"linear_pattern","uncertainty":"high"}}',
                '{"tool":"import_fixture","arguments":{}}', 'not json',
            ] + ['{"tool":"abstain","arguments":{}}'] * 16)
            job = self.cli('job', 'run', '2', '--model', 'visual-local', '--weights', str(self.workspace))
        request = generate.call_args_list[0].args[0]
        self.assertEqual(len(request.rgb), 256 * 256 * 3)
        self.assertIn(b'\xff\xff\xff', request.rgb)
        self.assertEqual(request.rgb[:3], b'\x7f\x7f\x7f')
        self.assertFalse(job['proposals'])
        self.assertIn('Píxel excluido', str(job['gaps']))
        self.assertIn('Abstención', str(job['gaps']))
        self.assertEqual(len(self.cli('evidence', 'list')), 1)

    def test_visual_gaps_without_permission_do_not_consume_calls(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input', '--model-calls', '0')
        denied = self.cli(*self.map_candidate()[:6])
        self.assertEqual(denied['warnings'][0]['use'], 'download')
        args = self.map_candidate('ideib')
        self.reply.side_effect = [Response(capabilities('0')), Response(png())]
        self.cli(*args)
        job = self.cli('job', 'run', '2', '--model', 'visual-simulated')
        self.assertEqual(job['status'], 'waiting_for_review')
        self.assertEqual(job['usage']['model_calls'], 0)
        self.assertEqual(self.http.call_count, 8)
        self.assertEqual([w['use'] for w in job['warnings']], ['download', 'analysis'])
        report = (self.workspace / job['visual_report']).read_text()
        for warning in job['warnings']:
            for field in ('candidate', 'layer', 'use', 'reason', 'action'):
                self.assertIn(str(warning[field]), report)
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('snapshot', 'publish', '2', '--crs', 'EPSG:4326')
        self.assertFalse((self.workspace / 'snapshots').exists())

    def test_crop_requires_resolved_rights_for_this_job_and_layer(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli(*args[:2], '3', *args[3:])
        path = Path(args[-1])
        grant = json.loads(path.read_text())
        for change in ({'license': 'unknown'}, {'authority': ''}, {'layer': 'other'},
                       {'uses': ['publication']}, {'candidate': 2}, {'job': 3}):
            path.write_text(json.dumps({**grant, **change}))
            self.reply.side_effect = [Response(b'<not-authorized/>')]
            job = self.cli(*args)
            self.assertTrue(job['candidates'][0]['evidence_id'].startswith('reference-'))
        self.assertEqual(self.http.call_count, 3)

    def test_cancel_between_capabilities_and_image_never_sends_getmap(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()

        def cancel() -> Response:
            self.cli('job', 'cancel', '2')
            return Response(capabilities('foto1979'))

        self.reply.side_effect = cancel
        job = self.cli(*args)
        self.assertEqual(job['status'], 'cancelled')
        self.assertEqual(job['events'][-1]['http_calls'], 1)
        self.assertEqual(self.cli('evidence', 'list'), [])

    def test_two_flights_share_grid_and_blob_but_not_provenance(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        image = png()
        for provider, host, layer in [('idemallorca', 'ide.conselldemallorca.net', 'foto1979'),
                                      ('ideib', 'ideib.caib.es', '0')]:
            args = self.map_candidate(provider)
            self.cli('job', 'reference', '2', args[3])
            self.reply.side_effect = [Response(capabilities(layer)), Response(image)]
            job = self.cli(*args)
            self.assertEqual(self.http.call_args.args[0], host)
            path = self.http.return_value.request.call_args.args[1]
            query = parse_qs(urlsplit(path).query)
            self.assertEqual(query['REQUEST'], ['GetMap'])
            self.assertEqual(query['LAYERS'], [layer])
            self.assertEqual(query['BBOX'], ['39.5754321,2.6289226,39.5893181,2.6439548'])
            self.assertEqual(query['CRS'], ['EPSG:4326'])
            self.assertEqual(query['WIDTH'], ['1024'])
            self.assertEqual(query['HEIGHT'], ['1024'])
            self.assertEqual(job, self.cli(*args))
        first, second = job['candidates']
        self.assertEqual(first['evidence_id'], second['evidence_id'])
        evidence = self.cli('evidence', 'show', first['evidence_id'])
        self.assertEqual(evidence['rights'], 'restricted')
        self.assertEqual([c['flight']['nominal_year'] for c in evidence['crops']], [1979, 1977])
        self.assertEqual(evidence['crops'][0]['grid'], evidence['crops'][1]['grid'])
        self.assertEqual(evidence['crops'][0]['grant']['authority'], 'Permiso firmado 123')
        self.assertEqual(len(evidence['acquisitions']), 2)
        self.assertEqual((self.workspace / 'blobs' / evidence['sha256']).read_bytes(), image)
        self.assertEqual(job['proposals'], [])
        http_calls = self.http.call_count
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'regions', '2', str(first['id']), '--tile-size', '1')
        a, b = [self.cli('job', 'regions', '2', str(candidate['id'])) for candidate in (first, second)]
        self.assertEqual(a['grid'], b['grid'])
        self.assertEqual(a['acquisition']['sha256'], b['acquisition']['sha256'])
        self.assertEqual([r['window'] for r in a['regions']], [r['window'] for r in b['regions']])
        self.assertGreater(len(a['regions']), 0)
        self.assertTrue({r['id'] for r in a['regions']}.isdisjoint(r['id'] for r in b['regions']))
        self.assertEqual(self.http.call_count, http_calls)
        self.assertEqual(self.cli('job', 'status', '2'), job)
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'authorize-transfer', '2', first['evidence_id'])

    def test_region_round_trip_preserves_half_open_pixel_edges(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        self.reply.side_effect = [Response(capabilities('foto1979')), Response(png())]
        self.cli(*args)
        with closing(sqlite3.connect(self.workspace / 'catalog.sqlite3')) as db:
            db.row_factory = sqlite3.Row
            region, = regions.open_regions(db, self.workspace, 2, int(args[3]), tile_size=1024).regions

        lat = 39.589297759179686
        west, east = 2.6320934546875, 2.63273936953125
        with self.subTest(edge='included'):
            self.assertEqual(region.locate(216, 1.5), (west, lat))
            col, row = region.pixel(west, lat)
            self.assertEqual(col, 216)
            self.assertAlmostEqual(row, 1.5)
        with self.subTest(edge='excluded'), self.assertRaisesRegex(ValueError, 'Píxel excluido'):
            region.pixel(east, lat)
        with self.subTest(edge='inside by one ulp'):
            self.assertLess(region.pixel(math.nextafter(east, west), lat)[0], 260)
        with self.subTest(edge='outside by one ulp'), self.assertRaisesRegex(ValueError, 'Píxel excluido'):
            region.pixel(math.nextafter(west, -math.inf), lat)
        north = 39.589304539453124
        self.assertEqual(region.locate(216, 1), (west, north))
        self.assertEqual(region.pixel(west, north), (216, 1))
        with self.assertRaisesRegex(ValueError, 'Píxel excluido'):
            region.pixel(west, math.nextafter(north, math.inf))

    def test_incompatible_layer_never_requests_map(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        caps = capabilities('foto1979')
        for old, new in [(b'foto1979', b'other'), (b'4096', b'512'), (b'4326', b'3857'),
                         (b'image/png', b'image/jpeg'), (b'1.3.0', b'1.1.1'),
                         (b'<Layer>', b'<Layer noSubsets="1">')]:
            self.reply.side_effect = [Response(caps.replace(old, new))]
            with self.subTest(old=old), self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                self.cli(*args)
            failure = self.cli('job', 'status', '2')['events'][-1]
            self.assertEqual((failure['collection'], failure['http_calls']), ('failed', 1))
        self.assertEqual(self.cli('evidence', 'list'), [])

    def test_bad_maps_are_audited_not_catalogued(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        image = png()
        redirect = Response(b'')
        redirect.status = 302
        incomplete = Response(image)
        incomplete.length = len(image) + 1
        for response in [redirect, incomplete, Response(b'<ServiceException/>'), Response(png(32)),
                         Response(image[:-1]), Response(image[:100]), Response(image[:-12])]:
            self.reply.side_effect = [Response(capabilities('foto1979')), response]
            with self.subTest(size=len(response.getvalue())), self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                self.cli(*args)
            event = self.cli('job', 'status', '2')['events'][-1]
            self.assertEqual((event['collection'], event['http_calls']), ('failed', 2))
            self.assertIn('error', event)
        self.assertEqual(self.cli('evidence', 'list'), [])
        self.assertEqual(list((self.workspace / 'blobs').iterdir()), [])

    def test_crop_resumes_once_after_byte_limit(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        args = self.map_candidate()
        used = self.cli('job', 'status', '2')['usage']['download_bytes']
        caps = capabilities('foto1979')
        self.reply.side_effect = [Response(caps), Response(caps), Response(png())]
        paused = self.cli(*args, '--download-bytes', str(used + len(caps)))
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertEqual(paused['events'][-1]['http_calls'], 1)
        resumed = self.cli(*args, '--download-bytes', '1000000', '--tool-calls', '3')
        self.assertEqual(resumed['status'], 'paused_limit')
        self.assertIsNotNone(resumed['candidates'][0]['evidence_id'])
        job = self.cli(*args, '--tool-calls', '4')
        self.assertEqual(job['status'], 'pending')
        self.assertEqual(job['usage']['tool_calls'], 3)
        self.assertEqual(job['usage']['remote_cost_micros'], 0)
        self.assertEqual(self.http.call_count, 6)

    def test_map_search_preserves_conflicting_dates_without_acquiring(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        directory = json.dumps({'services': [
            {'name': f'imatges/GOIB_Ortofoto_{year}_IB', 'type': 'MapServer'}
            for year in (1967, 1971, 1982, 1985)]}).encode()
        bodies = [directory]
        for year in (1967, 1971, 1982, 1985):
            bodies.extend([bounds(2), json.dumps({'title': f'Orto {year}',
                           'description': 'Mosaico 1988-89' if year == 1985 else ''}).encode()])
        self.reply.side_effect = [Response(body) for body in bodies]
        self.cli('job', 'search', '2', '--provider', 'ideib')
        job = self.cli('job', 'status', '2')
        rows = [c['metadata'] for c in job['candidates']]
        self.assertEqual([row['period'] for row in rows],
                         ['contraste_anterior', 'principal', 'contraste_posterior', None])
        self.assertEqual(rows[-1]['years_mentioned'], [1985, 1988, 1989])
        self.assertEqual(rows[-1]['date_status'], 'conflicting')
        self.assertEqual(job['usage']['download_bytes'], sum(map(len, bodies)))
        self.assertEqual(job['events'][-1]['http_calls'], len(bodies))
        self.assertEqual(self.cli('evidence', 'list'), [])

    def test_map_limits_and_http_errors_keep_consumption_and_no_partial_batch(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        query = ('job', 'search', '2', '--provider', 'idemallorca')
        directory = b'{"services":[{"name":"cim/foto1977","type":"ImageServer"}]}'
        denied = Response(b'')
        denied.status = 403
        self.reply.side_effect = [Response(directory), Response(directory), denied]
        paused = self.cli(*query, '--download-bytes', str(len(directory)))
        self.assertEqual(paused['status'], 'paused_limit')
        self.assertEqual(paused['events'][-1]['http_calls'], 1)
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli(*query, '--download-bytes', '5000', '--tool-calls', '5')
        job = self.cli('job', 'status', '2')
        failure = next(e for e in job['events'] if e.get('collection') == 'failed')
        self.assertIn('HTTP 403', failure['error'])
        self.assertEqual(failure['http_calls'], 2)
        self.assertEqual(job['usage']['download_bytes'], 2 * len(directory))
        self.assertEqual(job['candidates'], [])

    def test_reference_is_explicit_idempotent_and_never_authorizes_an_original(self) -> None:
        self.cli('job', 'create', '--fmm', 'research/FMM/v1/input')
        self.reply.side_effect = [Response(b'{"services":[{"name":"cim/foto1979","type":"ImageServer"}]}'),
                                  Response(bounds(2)), Response(b'{"title":"Foto 1979"}')]
        self.cli('job', 'search', '2', '--provider', 'idemallorca')
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'acquire', '2', '1', '--authorize')
        for _ in range(2):
            job = self.cli('job', 'reference', '2', '1')
        ref = job['candidates'][0]['evidence_id']
        evidence = self.cli('evidence', 'show', ref)
        self.assertEqual(evidence['rights'], 'reference_only')
        self.assertIsNone(evidence['sha256'])
        self.assertEqual(evidence['years'], [1979, 1979])
        self.assertIn('EPSG:4326', evidence['coverage'])
        self.assertEqual(len(evidence['acquisitions']), 1)
        self.assertEqual(evidence['acquisitions'][0]['url'], job['candidates'][0]['url'])
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'authorize-transfer', '2', ref)
        self.assertEqual(self.http.call_count, 3)
        self.assertEqual(list((self.workspace / 'blobs').iterdir()), [])
        self.assertEqual(job['proposals'], [])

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
        job = self.cli('job', 'run', '1')
        self.cli('proposal', 'review', job['proposals'][0]['id'], 'accept', '--reason', 'Acta verificada')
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
