"""The interface every model backend implements."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class ProviderError(Exception):
    """A model call failed. ``retryable`` marks transient failures."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


@dataclass(frozen=True)
class GenerationRequest:
    item_id: str
    system: str
    user: str
    temperature: float
    top_p: float
    max_tokens: int
    seed: int


@dataclass(frozen=True)
class GenerationResult:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    finish_reason: str | None = None


@dataclass(frozen=True)
class ModelInfo:
    version: str | None = None
    quantization: str | None = None
    backend: str | None = None


class Provider(Protocol):
    name: str

    def describe(self) -> ModelInfo: ...

    def list_models(self) -> list[str]: ...

    def generate(self, request: GenerationRequest) -> GenerationResult: ...


def as_dict(value: Any, what: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProviderError(f"unexpected {what} from server")
    return value


def as_int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None
