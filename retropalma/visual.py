"""Local readability checks on original bytes authorized for inspection."""
from hashlib import sha256
from io import BytesIO

from PIL import Image, ImageChops, __version__ as pillow_version


PARAMETERS = {
    'min_valid_pixels': 64, 'min_coverage': 0.5, 'min_range': 24,
    'edge_step': 32, 'min_edges': 8, 'wide_step': 4,
    'noise_step': 8, 'noise_ratio': 0.8, 'noise_density': 0.25, 'blur_ratio': 0.45,
    'min_alpha': 32,
    'min_wide_peak': 32,
}


def _differences(gray, mask, step):
    """Horizontal and vertical differences along fully valid segments."""
    histogram = [0] * 256
    for dx, dy in ((step, 0), (0, step)):
        width, height = gray.width - dx, gray.height - dy
        if min(width, height) <= 0:
            continue
        start = (0, 0, width, height)
        end = (dx, dy, gray.width, gray.height)
        valid = mask.crop(start)
        for i in range(1, step + 1):
            x, y = (i, 0) if dx else (0, i)
            valid = ImageChops.darker(valid, mask.crop((x, y, width + x, height + y)))
        diff = ImageChops.difference(gray.crop(start), gray.crop(end))
        histogram = [a + b for a, b in zip(histogram, diff.histogram(valid))]
    pairs = sum(histogram)
    return {
        'pairs': pairs,
        'mean': sum(i * n for i, n in enumerate(histogram)) / pairs if pairs else 0,
        'peak': max((i for i, n in enumerate(histogram) if n), default=0),
        'edges': sum(histogram[PARAMETERS['edge_step']:]),
        'change_density': sum(histogram[PARAMETERS['noise_step']:]) / pairs if pairs else 0,
    }


def _level_range(channel, mask):
    levels = [i for i, n in enumerate(channel.histogram(mask)) if n]
    return levels[-1] - levels[0]


def _classify(metrics):
    p = PARAMETERS
    if not metrics['valid_pixels']:
        return 'uninterpretable', ['no_data' if metrics['visible_pixels'] else 'transparent']
    if not any(metrics['rgba_ranges']):
        return 'uninterpretable', ['uniform_valid_pixels']
    if not metrics['readable_pixels']:
        return 'review', ['low_opacity']

    near, wide = metrics['adjacent'], metrics['wide']
    ratio = metrics['mean_ratio']
    reasons = []
    if (metrics['readable_pixels'] < p['min_valid_pixels']
            or metrics['readable_coverage'] < p['min_coverage'] or not wide['pairs']):
        reasons.append('insufficient_coverage')
    if metrics['luma_range'] < p['min_range']:
        reasons.append('low_contrast')
    elif (ratio is not None and ratio >= p['noise_ratio']
          and near['change_density'] >= p['noise_density']):
        reasons.append('possible_noise')
    elif near['edges'] < p['min_edges']:
        if ratio is not None and ratio <= p['blur_ratio'] and wide['peak'] >= p['min_wide_peak']:
            reasons.append('possible_blur')
        else:
            reasons.append('low_texture')
    if reasons:
        return 'review', reasons
    return 'ready', ['distinct_edges']


def assess_visual(original: bytes | None, region: tuple[int, int, int, int] | None = None,
                  *, nodata: tuple[int, int, int] | None = None) -> dict:
    """Assess a half-open pixel box. Only 'ready' passes the quality gate, not rights checks."""
    if nodata is not None and (len(nodata) != 3 or any(type(v) is not int or not 0 <= v <= 255
                                                       for v in nodata)):
        raise ValueError('NoData debe ser un color RGB de 8 bits')
    metrics: dict = {}
    report: dict = {
        'version': 'visual/2', 'pillow': pillow_version, 'parameters': PARAMETERS.copy(),
        'sha256': sha256(original).hexdigest() if original is not None else None,
        'region': list(region) if region is not None else None, 'metrics': metrics,
        'transformations': [], 'mask': None,
        'nodata_rgb': list(nodata) if nodata is not None else None,
    }

    def result(status, *reasons):
        return {**report, 'status': status, 'reasons': list(reasons), 'attempt_reading': status == 'ready'}

    if not original:
        return result('uninterpretable', 'missing_data')
    try:
        with Image.open(BytesIO(original), formats=['PNG', 'JPEG']) as source:
            width, height = source.size
            box = region if region is not None else (0, 0, width, height)
            left, top, right, bottom = box
            if not (all(type(v) is int for v in box) and 0 <= left < right <= width
                    and 0 <= top < bottom <= height):
                raise ValueError('Región fuera de la imagen o vacía')
            report.update(region=list(box), size=[width, height], mode=source.mode)
            if source.mode.startswith('I') or getattr(source, 'is_animated', False):
                return result('review', 'unsupported_format')
            rgba = source.crop(box).convert('RGBA')
    except (OSError, Image.DecompressionBombError):
        return result('uninterpretable', 'unreadable_data')

    report.update(transformations=['crop', 'RGBA'], mask='alpha > 0')
    mask = rgba.getchannel('A').point(lambda a: 255 if a else 0)
    visible = mask.histogram()[255]
    if nodata is not None:
        report['mask'] = 'alpha > 0 and RGB != nodata_rgb'
        matches = Image.new('L', rgba.size, 255)
        for channel, value in zip(rgba.split(), nodata):
            matches = ImageChops.darker(matches, channel.point(lambda v: 255 if v == value else 0))
        mask = ImageChops.subtract(mask, matches)
    valid = mask.histogram()[255]
    coverage = valid / (rgba.width * rgba.height)
    metrics.update(visible_pixels=visible, valid_pixels=valid, coverage=coverage)
    if valid:
        # Check exact uniformity before excluding faint detail from edge measurements.
        metrics['rgba_ranges'] = [_level_range(channel, mask) for channel in rgba.split()]
    report['detail_mask'] = 'valid and alpha >= min_alpha'
    opaque = rgba.getchannel('A').point(lambda a: 255 if a >= PARAMETERS['min_alpha'] else 0)
    detail = ImageChops.darker(mask, opaque)
    readable = detail.histogram()[255]
    metrics.update(readable_pixels=readable, readable_coverage=readable / (rgba.width * rgba.height))
    if readable:
        report['transformations'].append('L')
        gray = rgba.convert('L')
        near = _differences(gray, detail, 1)
        wide = _differences(gray, detail, PARAMETERS['wide_step'])
        ratio = near['mean'] / wide['mean'] if wide['mean'] else None
        metrics.update(luma_range=_level_range(gray, detail), adjacent=near, wide=wide, mean_ratio=ratio)
    status, reasons = _classify(metrics)
    return result(status, *reasons)
