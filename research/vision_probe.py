"""Standalone synthetic control for #15. No catalog or tool execution."""
import argparse
from dataclasses import asdict
from importlib import import_module
import json
from pathlib import Path
from random import Random
from time import perf_counter

from retropalma.model import ToolCall


CHOICES = [
    {'reason': reason, 'tool': 'abstain', 'quadrant': None, 'confidence': 'low'}
    for reason in ('uniform', 'noise', 'unclear')
] + [
    {'reason': 'rectangle', 'tool': 'propose', 'quadrant': quadrant, 'confidence': 'high'}
    for quadrant in ('NW', 'NE', 'SW', 'SE')
]


def decode(raw: str) -> ToolCall | None:
    raw = raw.strip()
    if raw.startswith('```json\n') and raw.endswith('\n```'):
        raw = raw.removeprefix('```json\n').removesuffix('\n```')
    data = json.loads(raw)
    if data not in CHOICES:
        raise ValueError('Invalid choice')
    if data['tool'] == 'abstain':
        return None
    return ToolCall('propose', {
        'evidence': ['control'], 'claim': data['quadrant'],
        'justification': f"{data['confidence']}: {data['reason']}",
    })


PROMPT = '''Classify this image. Copy exactly ONE full JSON line from the choices below.
NW = upper left, NE = upper right, SW = lower left, SE = lower right.
Use abstain unless a single bounded rectangle clearly contrasts with a plain background.
''' + '\n'.join(json.dumps(choice, separators=(',', ':')) for choice in CHOICES)
WEIGHTS = '4750d95a2162829e127a94e83ac350d498d02070aab216c4687da48804a06ffb'


def controls():
    from PIL import Image

    for expected, x, y in [('NW', 64, 80), ('SE', 320, 336), ('NE', 320, 80), ('SW', 64, 336)]:
        image = Image.new('L', (512, 512), 96)
        image.paste(224, (x, y, x + 128, y + 96))
        yield expected, image.convert('RGB')
    noise = Random(15).randbytes(512 * 512)
    yield None, Image.frombytes('L', (512, 512), noise).convert('RGB')
    yield None, Image.new('RGB', (512, 512), (96, 96, 96))


def main() -> None:
    from hashlib import file_digest
    import resource

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    path = parser.parse_args().model.resolve(strict=True)
    with (path / 'model.safetensors').open('rb') as weights:
        if file_digest(weights, 'sha256').hexdigest() != WEIGHTS:
            raise SystemExit('Unexpected model weights')

    # Optional dependencies are loaded only for the live probe.
    vlm = import_module('mlx_vlm')
    template = import_module('mlx_vlm.prompt_utils').apply_chat_template
    start = perf_counter()
    model, processor = vlm.load(str(path))
    prompt = template(processor, model.config, PROMPT, num_images=1)
    print(json.dumps({'load_s': perf_counter() - start, 'weights': WEIGHTS}))
    passed = True
    for expected, image in controls():
        start = perf_counter()
        result = vlm.generate(model, processor, prompt, image=[image], max_tokens=100,
                              temperature=0.0, verbose=False)
        elapsed = perf_counter() - start
        try:
            call = decode(result.text)
            actual = call.arguments['claim'] if call else None
            record = {'call': asdict(call) if call else None, 'match': expected == actual}
        except ValueError as error:
            record = {'invalid': str(error), 'match': False}
        passed = passed and bool(record['match'])
        print(json.dumps({**record, 'expected': expected, 'raw': result.text, 'seconds': elapsed,
                          'tokens': result.generation_tokens, 'mlx_peak_gb': result.peak_memory,
                          'rss_peak_bytes_macos': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}),
              flush=True)
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
