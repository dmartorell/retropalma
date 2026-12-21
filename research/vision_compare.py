"""Frozen synthetic holdout #21. Score JSONL without importing MLX or Pillow."""
import argparse
import json
from pathlib import Path

from research.vision_probe import CHOICES, WEIGHTS, decode


MODELS = {
    '2B': ('9c4f5209e57b31f4b9dfba735de3fb983739c9cc', {'model.safetensors': WEIGHTS}),
    '4B': ('2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b', {
        'model.safetensors': '90eeb02604181dbcccd0a30a1f550a4a8928ca7dcbee4aee1449239306cfdfca',
    }),
    '8B': ('defcdea7cc7a4b0858fea563cbbce171d328e457', {
        'model-00001-of-00002.safetensors': '7c637158b2203e321d83596d3661f33b7b98a72beddfaaaa0eddc512acbdd1fb',
        'model-00002-of-00002.safetensors': '77190cd1dcf244522869bf923558340112b26d7db2ef3692f88407dd9b33c25d',
    }),
}
PROMPT = '''Copy exactly ONE complete JSON line from the choices below.
Find a single clearly contrasting filled axis-aligned rectangle on a plain background.
It must be fully visible with background on all sides and entirely in one quadrant.
NW = upper left, NE = upper right, SW = lower left, SE = lower right.
Otherwise abstain, including multiple objects, noise, uniform, clipped or ambiguous cases.
''' + '\n'.join(json.dumps(choice, separators=(',', ':')) for choice in CHOICES)


# Reference by construction, not derived from the renderer or model outputs.
PAIRS = ('edge', 'scale', 'contrast', 'position', 'distractor', 'multiple',
         'noise', 'uniform', 'boundary', 'clipped')
REFERENCE = ('NW', 'SE', 'NE', 'SW', 'SE', 'NW', 'SW', 'NE') + (None,) * 12


def images():
    from random import Random
    from PIL import Image, ImageDraw

    def scene(*boxes, background=80, fill=220):
        canvas = Image.new('L', (512, 512), background)
        for box in boxes:
            canvas.paste(fill, box)
        return canvas.convert('RGB')

    yield scene((2, 8, 142, 78))
    yield scene((417, 385, 510, 509))
    yield scene((342, 141, 374, 165))
    yield scene((17, 273, 231, 469))
    yield scene((293, 348, 459, 430), fill=116)
    yield scene((83, 63, 183, 212), background=182, fill=146)
    yield scene((125, 289, 241, 362))
    yield scene((276, 172, 392, 245))
    circle = scene()
    ImageDraw.Draw(circle).ellipse((20, 307, 184, 471), fill='white')
    yield circle
    triangle = scene()
    ImageDraw.Draw(triangle).polygon([(310, 40), (460, 182), (310, 182)], fill='white')
    yield triangle
    yield scene((24, 38, 135, 181), (330, 320, 441, 463))
    yield scene((322, 58, 470, 153), (25, 328, 64, 369))
    for seed in (2101, 2102):
        yield Image.frombytes('L', (512, 512), Random(seed).randbytes(512**2)).convert('RGB')
    yield scene(background=43)
    yield scene(background=202)
    yield scene((174, 32, 338, 169))
    yield scene((329, 178, 450, 334))
    yield scene((0, 293, 108, 462))
    yield scene((293, 0, 472, 107))


def run(size: str, path: Path) -> None:
    from hashlib import file_digest, sha256
    from importlib import import_module
    import resource
    import signal
    from time import perf_counter

    signal.alarm(3600)
    revision, hashes = MODELS[size]
    if {p.name for p in path.glob('*.safetensors')} != set(hashes):
        raise ValueError('Unexpected weight files')
    for filename, expected in hashes.items():
        with (path / filename).open('rb') as weights:
            if file_digest(weights, 'sha256').hexdigest() != expected:
                raise ValueError(filename)
    vlm = import_module('mlx_vlm')
    template = import_module('mlx_vlm.prompt_utils').apply_chat_template
    model, processor = vlm.load(str(path.resolve(strict=True)))
    prompt = template(processor, model.config, PROMPT, num_images=1)
    for i, image in enumerate(images()):
        if i >= 30:
            raise SystemExit('Model call limit')
        pixels = sha256(image.tobytes()).hexdigest()
        start = perf_counter()
        result = vlm.generate(model, processor, prompt, image=[image], max_tokens=100,
                              temperature=0.0, verbose=False)
        print(json.dumps({'id': i, 'model': size, 'revision': revision, 'pixels': pixels,
                          'raw': result.text, 'seconds': perf_counter() - start,
                          'tokens': result.generation_tokens, 'mlx_peak_gb': result.peak_memory,
                          'rss_peak_bytes_macos': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),
              flush=True)


def score(path: Path) -> dict:
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if [row['id'] for row in rows] != list(range(len(REFERENCE))):
        raise ValueError('Expected the complete ordered holdout')
    fields = ('n', 'positive', 'negative', 'localized', 'misplaced', 'false_positive',
              'correct_abstain', 'missed', 'invalid', 'high', 'high_error', 'correct')
    report = {name: dict.fromkeys(fields, 0) for name in (*PAIRS, 'total')}
    for i, (row, expected) in enumerate(zip(rows, REFERENCE, strict=True)):
        events = ['n', 'positive' if expected else 'negative']
        try:
            call = decode(row['raw'])
        except ValueError:
            events.append('invalid')
        else:
            if call is None:
                events.append('missed' if expected else 'correct_abstain')
                if not expected:
                    events.append('correct')
            else:
                events.append('high')  # All proposals in the frozen choices declare high.
                if call.arguments['claim'] == expected:
                    events.extend(('localized', 'correct'))
                else:
                    events.extend(('misplaced' if expected else 'false_positive', 'high_error'))
        for group in (PAIRS[i // 2], 'total'):
            for event in events:
                report[group][event] += 1
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    live = commands.add_parser('run')
    live.add_argument('size', choices=MODELS)
    live.add_argument('path', type=Path)
    commands.add_parser('score').add_argument('path', type=Path)
    args = parser.parse_args()
    if args.command == 'run':
        run(args.size, args.path)
    else:
        print(json.dumps(score(args.path), indent=2))


if __name__ == '__main__':
    main()
