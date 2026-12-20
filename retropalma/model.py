from dataclasses import dataclass
from typing import Callable, Protocol, runtime_checkable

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


@runtime_checkable
class MeteredModel(ModelProvider, Protocol):
    provider: str
    model: str
    capabilities: tuple[str, ...]
    tokens: dict[str, int]


@dataclass(frozen=True)
class RemoteRequest:
    evidence_id: str
    original: bytes
    completed_tools: tuple[str, ...]


@dataclass(frozen=True)
class RemoteModel:
    """The backend selects the destination and Evidence, never the model or a document."""
    provider: str
    model: str
    evidence_id: str
    invoke: Callable[[RemoteRequest], ToolCall | None]

    def __post_init__(self) -> None:
        if not all(value.strip() for value in (self.provider, self.model, self.evidence_id)):
            raise ValueError('La transferencia requiere proveedor, modelo y Evidencia')


Inference = ModelProvider | RemoteModel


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
