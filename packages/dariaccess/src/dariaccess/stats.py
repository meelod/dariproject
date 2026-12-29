"""Paired inference. The underlying task, not the response, is the sampling unit."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from pydantic import BaseModel, Field

from .schema import Condition, ScoreRecord


class PairedResult(BaseModel):
    """Comparison of arm A with arm B over tasks answered in both."""

    arm_a: str
    arm_b: str
    n_pairs: int
    dropped_tasks: dict[str, str] = Field(default_factory=dict)
    accuracy_a: float | None = None
    accuracy_b: float | None = None
    difference: float | None = None
    ci_low: float | None = None
    ci_high: float | None = None
    confidence: float = 0.95
    only_a_correct: int = 0
    only_b_correct: int = 0
    mcnemar_p: float | None = None
    n_boot: int
    seed: int
    notes: list[str] = Field(default_factory=list)


def mcnemar_exact(only_a: int, only_b: int) -> float:
    """Exact two-sided McNemar p-value from the discordant counts."""
    if only_a < 0 or only_b < 0:
        raise ValueError("counts must be non-negative")
    n = only_a + only_b
    tail = sum(math.comb(n, i) for i in range(min(only_a, only_b) + 1))
    return min(1.0, 2 * tail / 2**n)


def _quantile(ordered: Sequence[float], q: float) -> float:
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def bootstrap_mean_ci(
    values: Sequence[float], *, n_boot: int, seed: int, confidence: float = 0.95
) -> tuple[float, float] | None:
    """Percentile bootstrap interval for a mean; None with fewer than two values."""
    if n_boot < 1 or not 0 < confidence < 1:
        raise ValueError("n_boot must be positive and confidence between 0 and 1")
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(n_boot))
    tail = (1 - confidence) / 2
    return _quantile(means, tail), _quantile(means, 1 - tail)


def _by_task(scores: Sequence[ScoreRecord]) -> dict[str, ScoreRecord]:
    tasks: dict[str, ScoreRecord] = {}
    for s in scores:
        if s.task_id in tasks:
            raise ValueError(
                f"{s.item_id} has several scores in one arm; compare one run at a time"
            )
        tasks[s.task_id] = s
    return tasks


def _compare(
    name_a: str,
    name_b: str,
    scores_a: Sequence[ScoreRecord],
    scores_b: Sequence[ScoreRecord],
    n_boot: int,
    seed: int,
    errors_as_wrong: bool,
) -> PairedResult:
    arms = (_by_task(scores_a), _by_task(scores_b))
    result = PairedResult(arm_a=name_a, arm_b=name_b, n_pairs=0, n_boot=n_boot, seed=seed)
    pairs: list[tuple[bool, bool]] = []
    for task in sorted(arms[0].keys() | arms[1].keys()):
        outcomes: list[bool] = []
        reasons: list[str] = []
        for name, arm in zip((name_a, name_b), arms, strict=True):
            record = arm.get(task)
            if record is None:
                reasons.append(f"missing in {name}")
            elif record.correct is not None:
                outcomes.append(record.correct)
            elif record.status == "error" and errors_as_wrong:
                outcomes.append(False)
            else:
                reasons.append(f"{record.status} in {name}")
        if reasons:
            result.dropped_tasks[task] = "; ".join(reasons)
        else:
            pairs.append((outcomes[0], outcomes[1]))

    n = result.n_pairs = len(pairs)
    if not n:
        result.notes.append("no usable pairs")
        return result
    result.accuracy_a = sum(a for a, _ in pairs) / n
    result.accuracy_b = sum(b for _, b in pairs) / n
    result.only_a_correct = sum(a and not b for a, b in pairs)
    result.only_b_correct = sum(b and not a for a, b in pairs)
    result.difference = (result.only_a_correct - result.only_b_correct) / n
    result.mcnemar_p = mcnemar_exact(result.only_a_correct, result.only_b_correct)
    differences = [float(a) - float(b) for a, b in pairs]
    interval = bootstrap_mean_ci(differences, n_boot=n_boot, seed=seed)
    if interval:
        result.ci_low, result.ci_high = interval
    if len(set(differences)) == 1:
        result.notes.append("every pair has the same difference: the interval has no width")
    if n < 30:
        result.notes.append(f"only {n} pairs: percentile intervals are unreliable at this size")
    return result


def paired_comparison(
    scores: Sequence[ScoreRecord],
    condition_a: Condition,
    condition_b: Condition,
    intervention: str,
    *,
    n_boot: int = 10_000,
    seed: int = 0,
    errors_as_wrong: bool = False,
) -> PairedResult:
    """Compare two language conditions under one intervention (A minus B)."""
    a, b = (
        [s for s in scores if s.condition == c and s.intervention == intervention]
        for c in (condition_a, condition_b)
    )
    return _compare(condition_a.value, condition_b.value, a, b, n_boot, seed, errors_as_wrong)


def intervention_comparison(
    scores: Sequence[ScoreRecord],
    intervention_a: str,
    intervention_b: str,
    condition: Condition,
    *,
    n_boot: int = 10_000,
    seed: int = 0,
    errors_as_wrong: bool = False,
) -> PairedResult:
    """Compare two interventions within one language condition (A minus B)."""
    a, b = (
        [s for s in scores if s.condition == condition and s.intervention == i]
        for i in (intervention_a, intervention_b)
    )
    return _compare(intervention_a, intervention_b, a, b, n_boot, seed, errors_as_wrong)


def holm(pvalues: Sequence[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order."""
    if any(not 0 <= p <= 1 for p in pvalues):
        raise ValueError("p-values must lie between 0 and 1")
    m = len(pvalues)
    adjusted = [0.0] * m
    running = 0.0
    for rank, index in enumerate(sorted(range(m), key=lambda i: pvalues[i])):
        running = max(running, min(1.0, (m - rank) * pvalues[index]))
        adjusted[index] = running
    return adjusted
