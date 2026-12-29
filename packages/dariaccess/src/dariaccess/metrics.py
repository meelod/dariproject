"""Descriptive metrics. All eight named metrics are project-defined measures.

Every ratio returns None, never 0 or infinity, when its denominator is zero.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from statistics import fmean, median

from pydantic import BaseModel

from .schema import Condition, EvaluationType, ResponseRecord, ScoreRecord


def _ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator else None


def language_performance_gap(
    english_accuracy: float | None, dari_accuracy: float | None
) -> float | None:
    """English accuracy minus Dari accuracy; negative when Dari does better."""
    if english_accuracy is None or dari_accuracy is None:
        return None
    return english_accuracy - dari_accuracy


def relative_performance_ratio(
    english_accuracy: float | None, dari_accuracy: float | None
) -> float | None:
    """Dari accuracy divided by English accuracy."""
    if english_accuracy is None or dari_accuracy is None:
        return None
    return _ratio(dari_accuracy, english_accuracy)


def tokenization_overhead(dari_tokens: int, english_tokens: int) -> float | None:
    """Dari tokens divided by English tokens, for equivalent content only."""
    return _ratio(dari_tokens, english_tokens)


def intervention_gain(
    baseline_accuracy: float | None, intervention_accuracy: float | None
) -> float | None:
    """Intervention accuracy minus baseline accuracy."""
    if baseline_accuracy is None or intervention_accuracy is None:
        return None
    return intervention_accuracy - baseline_accuracy


def cost_per_successful_task(total_cost: float | None, successes: int) -> float | None:
    """Total spend, failures included, divided by successful tasks."""
    return None if total_cost is None else _ratio(total_cost, successes)


def dialect_substitution_rate(human_labels: Iterable[bool | None]) -> float | None:
    """Share of evaluable responses a human marked as inappropriately substituted.

    None marks a response the reviewer could not evaluate. Labels must come
    from people: marker counts are not a substitute for this judgement.
    """
    evaluable = [label for label in human_labels if label is not None]
    return _ratio(sum(evaluable), len(evaluable))


def information_omission_rate(missing_facts: int, required_facts: int) -> float | None:
    """Share of required facts absent from the responses."""
    return _ratio(missing_facts, required_facts)


def incremental_cost_effectiveness(
    baseline_cost: float, intervention_cost: float, baseline_successes: int, successes: int
) -> float | None:
    """Extra cost per extra success.

    None when the intervention adds no successes. With fewer successes the
    quotient would be negative and look like a saving, so it is not reported.
    """
    gained = successes - baseline_successes
    return (intervention_cost - baseline_cost) / gained if gained > 0 else None


class GroupSummary(BaseModel):
    """Aggregates for one intervention in one language condition.

    ``n_scored`` counts parsed answers only. ``accuracy`` is over scored plus
    unparseable; ``accuracy_errors_as_wrong`` also counts failed calls, except
    those on human-rubric items, which never enter an accuracy.
    """

    intervention: str
    condition: Condition
    n: int
    n_scored: int
    n_correct: int
    n_unparseable: int
    n_error: int
    n_pending_human: int
    accuracy: float | None
    accuracy_errors_as_wrong: float | None
    mean_fact_coverage: float | None
    input_tokens: int | None
    output_tokens: int | None
    mean_latency_s: float | None
    median_latency_s: float | None
    total_cost_usd: float | None
    n_cost_unknown: int
    cost_per_success_usd: float | None


def _total(values: Sequence[int | None]) -> int | None:
    known = [v for v in values if v is not None]
    return sum(known) if known else None


def summarize(
    scores: Sequence[ScoreRecord], responses: Sequence[ResponseRecord]
) -> list[GroupSummary]:
    """Group by (intervention, condition). Pass one run, or runs meant to be pooled."""
    scored: dict[tuple[str, Condition], list[ScoreRecord]] = defaultdict(list)
    answered: dict[tuple[str, Condition], list[ResponseRecord]] = defaultdict(list)
    for s in scores:
        scored[s.intervention, s.condition].append(s)
    for r in responses:
        answered[r.intervention, r.condition].append(r)
    score_keys = sorted((s.run_id, s.item_id, s.intervention) for s in scores)
    response_keys = sorted((r.run_id, r.item_id, r.intervention) for r in responses)
    if score_keys != response_keys or len(set(score_keys)) != len(score_keys):
        raise ValueError("scores and responses must match one to one, without duplicates")

    order = list(Condition)
    summaries = []
    for key in sorted(scored, key=lambda k: (k[0], order.index(k[1]))):
        group, calls = scored[key], answered[key]
        count = {
            status: sum(s.status == status for s in group)
            for status in ("scored", "unparseable", "error", "pending_human")
        }
        correct = sum(s.correct is True for s in group)
        gradable = count["scored"] + count["unparseable"]
        gradable_errors = sum(
            s.status == "error" and s.evaluation_type is not EvaluationType.HUMAN_RUBRIC
            for s in group
        )
        coverage = [s.fact_coverage for s in group if s.fact_coverage is not None]
        latency = [r.latency_s for r in calls if r.latency_s is not None]
        costs = [r.cost_usd for r in calls if r.cost_usd is not None]
        # A failed call may report no cost; a completed one without a cost
        # makes the total unknown rather than understated.
        unknown = sum(r.cost_usd is None and r.error is None for r in calls)
        cost = sum(costs) if costs and not unknown else None
        summaries.append(
            GroupSummary(
                intervention=key[0],
                condition=key[1],
                n=len(group),
                n_scored=count["scored"],
                n_correct=correct,
                n_unparseable=count["unparseable"],
                n_error=count["error"],
                n_pending_human=count["pending_human"],
                accuracy=_ratio(correct, gradable),
                accuracy_errors_as_wrong=_ratio(correct, gradable + gradable_errors),
                mean_fact_coverage=fmean(coverage) if coverage else None,
                input_tokens=_total([r.input_tokens for r in calls]),
                output_tokens=_total([r.output_tokens for r in calls]),
                mean_latency_s=fmean(latency) if latency else None,
                median_latency_s=median(latency) if latency else None,
                total_cost_usd=cost,
                n_cost_unknown=unknown,
                cost_per_success_usd=cost_per_successful_task(cost, correct),
            )
        )
    return summaries
