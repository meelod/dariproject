"""A deterministic stand-in for a model, for testing the pipeline only.

It answers correctly with one fixed probability in *every* condition, so it can
never produce something that looks like a real language disparity by design.
Differences between conditions in a mock run are pure sampling noise.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable

from dariaccess.providers.base import GenerationRequest, GenerationResult, ModelInfo
from dariaccess.schema import BenchmarkItem, EvaluationType


class MockProvider:
    name = "mock"

    def __init__(self, items: Iterable[BenchmarkItem], accuracy: float = 0.7) -> None:
        if not 0 <= accuracy <= 1:
            raise ValueError("mock accuracy must be between 0 and 1")
        self._items = {item.item_id: item for item in items}
        self._accuracy = accuracy

    def describe(self) -> ModelInfo:
        return ModelInfo(version="1", backend="mock")

    def list_models(self) -> list[str]:
        return ["mock"]

    def generate(self, request: GenerationRequest) -> GenerationResult:
        item = self._items[request.item_id]
        key = f"{request.seed}|{request.item_id}|{request.system}".encode()
        draw = int.from_bytes(hashlib.sha256(key).digest()[:8], "big") / 2**64
        text = self._right(item) if draw < self._accuracy else self._wrong(item)
        return GenerationResult(
            text=text,
            input_tokens=len((request.system + request.user).split()),
            output_tokens=len(text.split()),
            finish_reason="stop",
        )

    @staticmethod
    def _right(item: BenchmarkItem) -> str:
        if item.evaluation_type is EvaluationType.REQUIRED_FACTS:
            return " ".join(fact.any_of[0] for fact in item.required_facts)
        return item.reference_answer

    @staticmethod
    def _wrong(item: BenchmarkItem) -> str:
        if item.evaluation_type is EvaluationType.MULTIPLE_CHOICE:
            return next(label for label in item.options if label != item.reference_answer)
        if item.evaluation_type is EvaluationType.NUMERIC:
            return str(float(item.reference_answer) + item.numeric_tolerance + 1)
        return "[mock incorrect answer]"
