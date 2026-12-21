from contextlib import redirect_stdout
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from retropalma import __main__, catalog, jobs, regions


class RegionContract(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workspace = Path(directory.name)
        catalog.initialize(self.workspace)
        self.db = sqlite3.connect(self.workspace / 'catalog.sqlite3')
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.job = jobs.create_fmm(self.db, Path('research/FMM/v1/input'), limits={'model_calls': 0})
        self.set_area([[2, 44], [4.25, 44], [4.25, 42.375], [3.3125, 42.375],
                       [3.3125, 40.5], [2, 40.5], [2, 44]])
        self.grid = dict(crs='EPSG:4326', bbox_xy=[2, 40.5, 4.25, 44], width=9, height=7,
                         transform=[2, .25, 0, 44, 0, -.5], native_resolution=None)
        png = BytesIO()
        Image.new('RGB', (9, 7), 'red').save(png, format='PNG')
        self.original = png.getvalue()
        self.digest = hashlib.sha256(self.original).hexdigest()
        self.blob = self.workspace / 'blobs' / self.digest
        self.blob.write_bytes(self.original)
        with self.db:
            self.db.execute("INSERT INTO evidence(id, description, rights, sha256) VALUES ('e', 'control', 'cleared', ?)",
                            (self.digest,))
            self.db.execute("INSERT INTO evidence_restriction VALUES ('e', 'restricted', 'Solo investigación local')")
        self.register_crop(1, 'a')

    def set_area(self, *rings: list[list[float]]) -> None:
        event = self.db.execute('SELECT payload FROM job_event WHERE job_id = ?', (self.job,)).fetchone()[0]
        payload = json.loads(event)
        payload['scope']['geometry'] = dict(type='Polygon', coordinates=rings)
        with self.db:
            self.db.execute('UPDATE job_event SET payload = ? WHERE job_id = ?', (json.dumps(payload), self.job))

    def register_crop(self, candidate: int, layer: str) -> None:
        metadata = dict(service='cim/foto1976')
        grant = dict(job=self.job, candidate=candidate, provider='idemallorca', service='cim/foto1976',
                     layer=layer, uses=['local_research'], license='prueba', attribution='prueba', authority='prueba')
        payload = dict(grant=grant, grid=self.grid, parameters=dict(LAYERS=layer))
        with self.db:
            self.db.execute('INSERT INTO candidate(id, job_id, provider, title, url, origin, evidence_id) '
                            "VALUES (?, ?, 'idemallorca', 'control', ?, 'search', 'e')",
                            (candidate, self.job, f'https://example.test/{layer}'))
            self.db.execute('INSERT INTO candidate_metadata VALUES (?, ?)', (candidate, json.dumps(metadata)))
            self.db.execute('INSERT INTO map_crop(candidate_id, evidence_id, payload) VALUES (?, ?, ?)',
                            (candidate, 'e', json.dumps(payload)))

    def partition(self, candidate: int = 1, tile_size: int = 5) -> regions.Partition:
        return regions.open_regions(self.db, self.workspace, self.job, candidate, tile_size)

    def test_partial_windows_row_major_and_exterior_inside_bbox(self) -> None:
        partition = self.partition()
        self.assertEqual([r.window for r in partition.regions], [(0, 0, 5, 5), (5, 0, 4, 5), (0, 5, 5, 2)])
        top_left, top_right, bottom_left = partition.regions
        self.assertEqual(top_left.describe()['bbox_xy'], (2, 41.5, 3.25, 44))
        self.assertEqual(top_right.describe()['bbox_xy'], (3.25, 41.5, 4.25, 44))
        self.assertEqual(bottom_left.describe()['bbox_xy'], (2, 40.5, 3.25, 41.5))
        self.assertEqual(top_left.included, ((), ((1, 5),), ((1, 5),), ((1, 5),), ((1, 5),)))
        self.assertEqual(top_right.included, ((), ((0, 3),), ((0, 3),), (), ()))
        self.assertEqual(bottom_left.included, (((1, 5),), ()))
        self.assertEqual(top_right.describe()['view_to_original'], (5, 1, 0, 0, 0, 1))
        self.assertEqual(top_right.locate(2.5, 1.5), (3.875, 43.25))
        self.assertEqual(top_right.pixel(3.875, 43.25), (2.5, 1.5))
        self.assertEqual(top_left.locate(4.5, 3.5), (3.125, 42.25))
        self.assertEqual(bottom_left.pixel(2.375, 41.25), (1.5, .5))
        for col, row in [(0.5, 3.5), (3.5, 1.5), (2.5, 0.5), (-1, 1), (4, 1), (0, float('nan'))]:
            with self.subTest(col=col, row=row), self.assertRaisesRegex(ValueError, 'Píxel excluido'):
                top_right.locate(col, row)
        with self.assertRaisesRegex(ValueError, 'Píxel excluido'):
            top_right.pixel(3.5, 42)

    def test_excludes_pixel_touched_by_hole_even_when_center_is_inside(self) -> None:
        self.set_area([[2, 44], [4.25, 44], [4.25, 40.5], [2, 40.5], [2, 44]],
                      [[2.99, 42.99], [3.02, 42.99], [3.01, 42.96], [2.99, 42.99]])
        region, = self.partition(tile_size=9).regions
        # A tiny hole touches columns 3 and 4 on row 2, without covering either centre.
        self.assertEqual(region.included[2], ((1, 3), (5, 8)))
        self.assertEqual(region.included[1], ((1, 8),))

    def test_inspection_is_repeatable_and_scoped_to_acquisition(self) -> None:
        before = jobs.status(self.db, self.job)

        def cli(*args: str) -> dict:
            with patch.object(sys, 'argv', ['retropalma', 'research', '--workspace', str(self.workspace),
                                            'job', 'regions', str(self.job), '1', '--tile-size', '5', *args]), \
                    redirect_stdout(StringIO()) as output:
                __main__.main()
            return json.loads(output.getvalue())

        manifest = cli()
        region_id = manifest['regions'][1]['id']
        self.assertEqual(cli(), manifest)
        inspected = cli('--region', region_id)
        self.assertEqual(inspected['region']['included_spans'], [[], [[0, 3]], [[0, 3]], [], []])
        self.assertEqual(inspected['acquisition']['sha256'], self.digest)
        self.assertEqual(inspected['acquisition']['candidate'], 1)
        self.assertEqual(jobs.status(self.db, self.job), before)
        self.assertEqual(list(self.blob.parent.iterdir()), [self.blob])
        self.assertEqual(self.blob.read_bytes(), self.original)
        self.register_crop(2, 'b')
        for other in (self.partition(2), self.partition(tile_size=3)):
            with self.assertRaisesRegex(ValueError, 'Región inválida o ajena'):
                other.region(region_id)
        for job_id, candidate in [(self.job + 1, 1), (self.job, 99)]:
            with self.assertRaisesRegex(ValueError, 'adquisición WMS autorizada'):
                regions.open_regions(self.db, self.workspace, job_id, candidate)

    def test_legacy_fmm_job_recovers_the_pinned_polygon(self) -> None:
        job = jobs.create_fmm(self.db, Path('research/FMM/v1/input'))
        payload = json.loads(self.db.execute('SELECT payload FROM job_event WHERE job_id = ?', (job,)).fetchone()[0])
        expected = payload['scope'].pop('geometry')
        with self.db:
            self.db.execute('UPDATE job_event SET payload = ? WHERE job_id = ?', (json.dumps(payload), job))
        legacy = jobs.fmm_scope(self.db, job)
        assert legacy is not None
        self.assertNotIn('geometry', legacy)
        self.assertEqual(jobs.area_geometry(legacy), expected)

    def test_rejects_invalid_parameters_revoked_permission_and_changed_blob(self) -> None:
        for size in (0, True, 1025):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, 'Tamaño de región'):
                self.partition(tile_size=size)
        with self.db:
            self.db.execute("UPDATE evidence_restriction SET kind = 'unknown'")
        with self.assertRaisesRegex(ValueError, 'adquisición WMS autorizada'):
            self.partition()
        with self.db:
            self.db.execute("UPDATE evidence_restriction SET kind = 'restricted'")
        self.blob.write_bytes(self.original + b'x')
        with self.assertRaisesRegex(ValueError, 'SHA-256 del original no coincide'):
            self.partition()
