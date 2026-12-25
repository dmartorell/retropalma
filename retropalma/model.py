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


@dataclass(frozen=True)
class ImageRequest:
    width: int
    height: int
    rgb: bytes


class ImageProvider(Protocol):
    """Optional independent capability. Text providers need not accept pixels."""
    model: str
    version: str
    capabilities: tuple[str, ...]

    def read_image(self, request: ImageRequest) -> ToolCall: ...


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


class ArchiveModel:
    """Offline fixture: select only identifiers returned by the backend."""

    def next_call(self, history: tuple[Step, ...]) -> ToolCall | None:
        if not history:
            return ToolCall('search_candidates', {'query': 'plano'})
        last = history[-1]
        if 'error' in last.result:
            return None
        match last.call.tool:
            case 'search_candidates':
                rows = last.result['candidates']
                if isinstance(rows, list) and rows:
                    return ToolCall('acquire', {'candidate': rows[0]['id']})
            case 'acquire':
                return ToolCall('register_evidence', {'candidate': last.result['candidate']})
            case 'register_evidence':
                return ToolCall('list_evidence', {})
            case 'list_evidence':
                ref = history[-2].result.get('evidence_id') if len(history) > 1 else None
                rows = last.result['evidence']
                if isinstance(rows, list) and any(r['id'] == ref for r in rows):
                    return ToolCall('propose', {'claim': PROPOSALS[0][1],
                                                'justification': 'El plano identifica el edificio A.',
                                                'evidence': [ref]})
            case 'propose':
                return ToolCall('list_gaps', {})
            case 'list_gaps':
                return ToolCall('generate_report', {})
        return None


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
