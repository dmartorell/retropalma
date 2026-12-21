"""Lazy MLX adapter for the reviewed #21 candidate. No model hub identifiers."""
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
from typing import Any

from .model import ImageRequest, ToolCall


PROMPT = '''Inspect one aerial image. Gray padding is not evidence. Return only one JSON object.
If ambiguous, clipped or unclear, return {"tool":"abstain","arguments":{}}.
Otherwise give one point on a distinct visible feature in input pixels (0..255, top left origin).
Use feature bright_band or dark_band with interpretation linear_pattern, or angular_outline
with roof_like. Uncertainty is high, medium or low. Do not infer use, duration or absence.
Format: {"tool":"propose_visual","arguments":{"x":INTEGER,"y":INTEGER,"feature":"...",
"interpretation":"...","uncertainty":"..."}}'''


class LocalVision:
    model = 'Qwen3-VL-4B-Instruct-4bit'
    version = '2fd8dacbdb8f1e54b8c005f081ec5bf79c56376b'
    capabilities: tuple[str, ...] = ('image',)

    def __init__(self, path: Path):
        self.path = path
        self.engine: Any = None

    def _load(self) -> None:
        path = self.path.resolve(strict=True)
        weights = path / 'model.safetensors'
        if list(path.glob('*.safetensors')) != [weights]:
            raise ValueError('Se requieren los pesos locales 4B de #21')
        digest = hashlib.sha256()
        with weights.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        if digest.hexdigest() != '90eeb02604181dbcccd0a30a1f550a4a8928ca7dcbee4aee1449239306cfdfca':
            raise ValueError('SHA-256 de pesos 4B incorrecto')
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['TRANSFORMERS_OFFLINE'] = '1'
        vlm = import_module('mlx_vlm')
        template = import_module('mlx_vlm.prompt_utils').apply_chat_template
        model, processor = vlm.load(str(path))
        self.engine = vlm, model, processor, template(processor, model.config, PROMPT, num_images=1)

    def generate(self, request: ImageRequest) -> str:
        from PIL import Image
        if self.engine is None:
            self._load()
        vlm, model, processor, prompt = self.engine
        image = Image.frombytes('RGB', (request.width, request.height), request.rgb)
        result = vlm.generate(model, processor, prompt, image=[image], max_tokens=150,
                              temperature=0.0, verbose=False)
        return str(result.text)

    def read_image(self, request: ImageRequest) -> ToolCall:
        raw = self.generate(request)
        try:
            obj = json.loads(raw)
        except (ValueError, RecursionError):
            obj = None
        if (isinstance(obj, dict) and obj.keys() == {'tool', 'arguments'}
                and isinstance(obj['tool'], str) and isinstance(obj['arguments'], dict)):
            return ToolCall(obj['tool'], obj['arguments'])
        return ToolCall('invalid', {})
