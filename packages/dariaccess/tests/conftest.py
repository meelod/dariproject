from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from dariaccess.schema import BenchmarkItem

REPO = Path(__file__).resolve().parents[3]
PILOT = REPO / "datasets" / "benchmark" / "pilot_v0.1.0.jsonl"
CONDITIONS = [("eng", "Latn"), ("prs", "Arab"), ("pes", "Arab"), ("prs", "Latn")]


def build_item(**overrides: Any) -> BenchmarkItem:
    fields: dict[str, Any] = {
        "task_id": "DA_TST_0001",
        "version": "0.1.0",
        "domain": "mathematics",
        "subdomain": "arithmetic",
        "difficulty": "introductory",
        "original_language": "eng",
        "language": "eng",
        "script": "Latn",
        "prompt": "What is 2 + 2?",
        "reference_answer": "4",
        "evaluation_type": "numeric",
        "source": "test fixture",
        "license": "CC0-1.0",
        "provenance": "human_authored",
        "synthetic": False,
        "validation_status": "unverified",
        "split": "pilot",
    }
    fields.update(overrides)
    fields.setdefault(
        "derivation",
        "authored" if fields["language"] == fields["original_language"] else "translated",
    )
    return BenchmarkItem(**fields)


@pytest.fixture
def make_item() -> Callable[..., BenchmarkItem]:
    return build_item


@pytest.fixture
def make_task() -> Callable[..., list[BenchmarkItem]]:
    def build(task_id: str = "DA_TST_0001", **overrides: Any) -> list[BenchmarkItem]:
        return [
            build_item(
                **{
                    "task_id": task_id,
                    "language": language,
                    "script": script,
                    "prompt": f"{task_id} {language} {script}",
                    **overrides,
                }
            )
            for language, script in CONDITIONS
        ]

    return build
