from dataclasses import dataclass
from typing import Protocol

from .fixture import PROPOSALS


@dataclass(frozen=True)
class ToolCall:
    tool: str
    arguments: dict[str, object]


@dataclass(frozen=True)
class Step:
    call: ToolCall
    result: dict[str, object]


class ModelProvider(Protocol):
    def next_call(self, history: tuple[Step, ...]) -> ToolCall | None: ...


class SimulatedModel:
    def next_call(self, history: tuple[Step, ...]) -> ToolCall | None:
        if not history:
            return ToolCall('import_fixture', {})
        if 'error' in history[-1].result:
            return None
        if len(history) == 1:
            return ToolCall('list_evidence', {})
        index = len(history) - 2
        if index >= len(PROPOSALS):
            return None
        _, claim, reason, references = PROPOSALS[index]
        return ToolCall('propose', {'claim': claim, 'justification': reason,
                                    'evidence': list(references)})
