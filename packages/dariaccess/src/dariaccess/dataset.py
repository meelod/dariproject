"""Loading, integrity checks and checksums for benchmark JSONL files."""

from __future__ import annotations

import hashlib
import unicodedata
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from dariaccess.schema import BenchmarkItem, Condition, EvaluationType, ResponseRecord
from dariaccess.scoring import score


class DatasetError(Exception):
    """A dataset file could not be read as valid benchmark items."""


@dataclass(frozen=True)
class Issue:
    level: Literal["error", "warning"]
    where: str
    message: str


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checksum_path(path: Path) -> Path:
    return path.with_name(path.name + ".sha256")


def write_checksum(path: Path) -> str:
    digest = sha256_file(path)
    checksum_path(path).write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    return digest


def load_items(path: Path) -> list[BenchmarkItem]:
    """Read a JSONL file, reporting every malformed line at once."""
    if not path.is_file():
        raise DatasetError(f"dataset not found: {path}")
    items: list[BenchmarkItem] = []
    problems: list[str] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            items.append(BenchmarkItem.model_validate_json(line))
        except ValidationError as exc:
            for error in exc.errors():
                field = ".".join(str(part) for part in error["loc"]) or "item"
                problems.append(f"line {number}: {field}: {error['msg']}")
    if problems:
        raise DatasetError(f"{path} is invalid:\n  " + "\n  ".join(problems))
    if not items:
        raise DatasetError(f"{path} contains no items")
    return items


# Properties that must not vary between language versions of one task.
_INVARIANT = (
    "version",
    "domain",
    "subdomain",
    "difficulty",
    "original_language",
    "evaluation_type",
    "split",
    "rubric_id",
    "numeric_tolerance",
)
_SAME_ANSWER = {EvaluationType.MULTIPLE_CHOICE, EvaluationType.NUMERIC}


def _fingerprint(item: BenchmarkItem) -> str:
    text = unicodedata.normalize("NFKC", f"{item.context}\n{item.prompt}").casefold()
    return " ".join(text.split())


def _reference_problem(item: BenchmarkItem) -> str | None:
    """A reference answer that fails its own scoring means the answer key is wrong."""
    answer = ResponseRecord(
        run_id="check",
        item_id=item.item_id,
        task_id=item.task_id,
        condition=item.condition,
        intervention="none",
        domain=item.domain,
        difficulty=item.difficulty,
        provider="none",
        model="none",
        system_prompt="",
        user_prompt="",
        parameters={},
        seed=None,
        timestamp="",
        response_text=item.reference_answer,
    )
    verdict = score(item, answer)
    if verdict.status == "pending_human" or verdict.correct:
        return None
    missing = f" (missing: {', '.join(verdict.missing_facts)})" if verdict.missing_facts else ""
    return f"reference_answer does not pass its own scoring{missing}"


def check_items(items: Sequence[BenchmarkItem]) -> list[Issue]:
    """Cross-item checks that a per-item schema cannot express."""
    issues: list[Issue] = []
    by_task: dict[str, list[BenchmarkItem]] = defaultdict(list)
    by_text: dict[str, list[BenchmarkItem]] = defaultdict(list)
    for item in items:
        by_task[item.task_id].append(item)
        by_text[_fingerprint(item)].append(item)
        if problem := _reference_problem(item):
            issues.append(Issue("error", item.item_id, problem))

    for task_id, group in sorted(by_task.items()):
        conditions = [item.condition for item in group]
        for condition in Condition:
            count = conditions.count(condition)
            if count != 1:
                problem = "missing" if count == 0 else f"duplicated ({count} times)"
                issues.append(Issue("error", task_id, f"condition {condition.value} is {problem}"))
        for name in _INVARIANT:
            if len({getattr(item, name) for item in group}) > 1:
                issues.append(Issue("error", task_id, f"{name} differs between conditions"))
        if len({tuple(sorted(item.options)) for item in group}) > 1:
            issues.append(Issue("error", task_id, "option labels differ between conditions"))
        if len({tuple(f.id for f in item.required_facts) for item in group}) > 1:
            issues.append(Issue("error", task_id, "required fact ids differ between conditions"))
        if (
            group[0].evaluation_type in _SAME_ANSWER
            and len({i.reference_answer for i in group}) > 1
        ):
            issues.append(Issue("error", task_id, "reference_answer differs between conditions"))

    for group in by_text.values():
        tasks = sorted({item.task_id for item in group})
        if len(tasks) > 1:
            splits = {item.split for item in group}
            level: Literal["error", "warning"] = "error" if len(splits) > 1 else "warning"
            issues.append(Issue(level, ", ".join(tasks), "identical text used by several tasks"))

    unvalidated = sum(not item.human_validated for item in items)
    if unvalidated:
        issues.append(
            Issue(
                "warning",
                "dataset",
                f"{unvalidated} of {len(items)} items have no human validation; "
                "results describe the pipeline, not the languages",
            )
        )
    return issues


def check_checksum(path: Path) -> Issue | None:
    sidecar = checksum_path(path)
    if not sidecar.is_file():
        return Issue("warning", path.name, "no .sha256 file; integrity cannot be checked")
    expected = sidecar.read_text(encoding="utf-8").split()[0]
    if expected != sha256_file(path):
        return Issue("error", path.name, "checksum mismatch: file changed since it was recorded")
    return None
