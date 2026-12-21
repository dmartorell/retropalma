import hashlib
from io import BytesIO
from random import Random
import unittest

from PIL import Image, ImageFilter

from retropalma.visual import assess_visual


def png(image):
    buffer = BytesIO()
    image.save(buffer, 'PNG')
    return buffer.getvalue()


def rectangle(level=224):
    image = Image.new('L', (128, 128), 96)
    image.paste(level, (32, 32, 96, 96))
    return image


class VisualTest(unittest.TestCase):
    def test_development_controls(self):
        clear = rectangle()
        noise = Image.frombytes('L', clear.size, Random(19).randbytes(128 * 128))
        ramp = Image.frombytes('L', clear.size, bytes(range(128)) * 128)
        moderate_noise = noise.point(lambda v: 96 + v // 5)
        faint_alpha = clear.convert('RGBA')
        faint_alpha.putalpha(1)
        controls = [
            (rectangle(96), 'uninterpretable', 'uniform_valid_pixels'),
            (Image.new('RGBA', clear.size), 'uninterpretable', 'transparent'),
            (noise, 'review', 'possible_noise'),
            (moderate_noise, 'review', 'possible_noise'),
            (faint_alpha, 'review', 'low_opacity'),
            (clear.filter(ImageFilter.GaussianBlur(3)), 'review', 'possible_blur'),
            (rectangle(104), 'review', 'low_contrast'),
            (ramp, 'review', 'low_texture'),
            (clear, 'ready', 'distinct_edges'),
        ]
        for image, status, reason in controls:
            original = png(image)
            digest = hashlib.sha256(original).hexdigest()
            for region in (None, (0, 0, 64, 64)):
                with self.subTest(reason=reason, region=region):
                    report = assess_visual(original, region)
                    self.assertEqual(report, assess_visual(original, region))
                    self.assertEqual(report['sha256'], digest)
                    self.assertEqual(report['status'], status)
                    self.assertEqual(report['reasons'], [reason])
                    self.assertEqual(report['attempt_reading'], status == 'ready')
                    if image is ramp:
                        self.assertEqual(report['metrics']['mean_ratio'], 0.25)

    def test_faint_structure_does_not_supply_edges_on_opaque_background(self):
        image = rectangle().convert('RGBA')
        image.paste((224, 224, 224, 31), (32, 32, 96, 96))
        report = assess_visual(png(image))
        self.assertEqual(report['metrics']['coverage'], 1)
        self.assertEqual(report['metrics']['readable_coverage'], 0.75)
        self.assertEqual(report['metrics']['adjacent']['edges'], 0)
        self.assertEqual(report['status'], 'review')

    def test_missing_or_broken_data_never_passes(self):
        for original in (None, b'', b'not an image', png(rectangle())[:50]):
            report = assess_visual(original)
            self.assertEqual(report['status'], 'uninterpretable')
            self.assertFalse(report['attempt_reading'])

    def test_region_excludes_structure_outside_and_rejects_padding(self):
        original = png(rectangle())
        report = assess_visual(original, (32, 32, 96, 96))
        self.assertEqual(report['reasons'], ['uniform_valid_pixels'])
        self.assertEqual(report['region'], [32, 32, 96, 96])
        for box in ((0, 0, 129, 128), (-1, 0, 32, 32), (8, 8, 8, 9)):
            with self.assertRaises(ValueError):
                assess_visual(original, box)

    def test_hidden_pixels_and_mask_boundary_do_not_create_detail(self):
        image = rectangle().convert('RGBA')
        image.paste((0, 0, 0, 0), (32, 32, 96, 96))
        report = assess_visual(png(image))
        self.assertEqual(report['metrics']['coverage'], 0.75)
        self.assertEqual(report['reasons'], ['uniform_valid_pixels'])
        image.paste((255, 255, 255, 255), (0, 0, 1, 1))
        report = assess_visual(png(image))
        self.assertEqual(report['metrics']['adjacent']['edges'], 2)
        self.assertEqual(report['status'], 'review')

    def test_declared_nodata_only_and_no_edges_across_a_gap(self):
        image = Image.new('RGB', (64, 64), 'black')
        image.paste('white', (33, 0, 64, 64))
        image.paste('red', (31, 0, 33, 64))
        original = png(image)
        nodata = (255, 0, 0)
        report = assess_visual(original, (31, 0, 33, 64), nodata=nodata)
        self.assertEqual(report['reasons'], ['no_data'])
        self.assertFalse(report['attempt_reading'])
        report = assess_visual(original, nodata=nodata)
        self.assertEqual(report['metrics']['wide']['peak'], 0)
        self.assertEqual(report['metrics']['valid_pixels'], 62 * 64)
        self.assertEqual(report['reasons'], ['low_texture'])
        self.assertEqual(assess_visual(original)['metrics']['valid_pixels'], 64 * 64)

    def test_sparse_coverage_requires_review_even_with_clear_edges(self):
        image = rectangle().convert('RGBA')
        image.paste((0, 0, 0, 0), (48, 0, 128, 128))
        report = assess_visual(png(image))
        self.assertEqual(report['reasons'], ['insufficient_coverage'])
        self.assertFalse(report['attempt_reading'])

    def test_equal_luminance_does_not_prove_uniformity(self):
        image = Image.new('RGB', (32, 32), (255, 0, 0))
        image.paste((0, 130, 0), (0, 0, 16, 16))
        report = assess_visual(png(image))
        self.assertEqual(report['metrics']['luma_range'], 0)
        self.assertEqual(report['status'], 'review')
