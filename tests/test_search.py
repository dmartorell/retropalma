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

from retropalma import __main__, maps, search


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

    def map_candidate(self, provider: str = 'idemallorca') -> list[str]:
        service, kind, layer = (('cim/foto1979', 'ImageServer', 'foto1979') if provider == 'idemallorca'
                                else ('imatges/GOIB_Ortofoto_1977_IB', 'MapServer', '0'))
        directory = json.dumps({'services': [{'name': service, 'type': kind}]}).encode()
        self.reply.side_effect = [Response(directory), Response(bounds(2)), Response(b'{"title":"Foto"}')]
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
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            self.cli('job', 'authorize-transfer', '2', first['evidence_id'])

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
