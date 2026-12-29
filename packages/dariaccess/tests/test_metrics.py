from typing import Any

import pytest
from dariaccess import metrics as m
from dariaccess.schema import ResponseRecord, ScoreRecord


def test_named_metrics_by_hand() -> None:
    assert m.language_performance_gap(0.75, 0.5) == 0.25
    assert m.language_performance_gap(0.5, 0.75) == -0.25
    assert m.relative_performance_ratio(0.8, 0.6) == pytest.approx(0.75)
    assert m.tokenization_overhead(150, 60) == 2.5
    assert m.intervention_gain(0.5, 0.625) == 0.125
    assert m.cost_per_successful_task(3.0, 12) == 0.25
    # Three evaluable responses, one substituted; the None is not evaluable.
    assert m.dialect_substitution_rate([True, False, None, False]) == pytest.approx(1 / 3)
    assert m.information_omission_rate(3, 12) == 0.25
    # (5 - 3) dollars for (14 - 10) extra successes.
    assert m.incremental_cost_effectiveness(3.0, 5.0, 10, 14) == 0.5


def test_undefined_is_none() -> None:
    assert m.language_performance_gap(None, 0.5) is None
    assert m.relative_performance_ratio(0.0, 0.5) is None
    assert m.relative_performance_ratio(0.5, None) is None
    assert m.tokenization_overhead(5, 0) is None
    assert m.intervention_gain(0.5, None) is None
    assert m.cost_per_successful_task(1.0, 0) is None
    assert m.cost_per_successful_task(None, 3) is None
    assert m.dialect_substitution_rate([None]) is None
    assert m.information_omission_rate(0, 0) is None
    assert m.incremental_cost_effectiveness(1.0, 2.0, 5, 5) is None
    # Cheaper but worse must not look like a favourable ratio.
    assert m.incremental_cost_effectiveness(2.0, 1.0, 5, 4) is None


def pair(
    n: int, status: str, correct: bool | None, condition: str = "eng_Latn", **extra: Any
) -> tuple[ScoreRecord, ResponseRecord]:
    common: dict[str, Any] = {
        "run_id": "r", "item_id": f"DA_EDU_{n:04}:{condition}", "task_id": f"DA_EDU_{n:04}",
        "condition": condition, "intervention": "baseline", "domain": "education",
        "difficulty": "introductory",
    }  # fmt: skip
    kind = extra.pop("kind", "exact_match")
    coverage = extra.pop("coverage", None)
    score = ScoreRecord(
        **common, evaluation_type=kind, status=status, correct=correct, fact_coverage=coverage
    )
    response = ResponseRecord(
        **common, provider="t", model="t", system_prompt="", user_prompt="", parameters={},
        seed=0, timestamp="t", error="boom" if status == "error" else None, **extra,
    )  # fmt: skip
    return score, response


def test_summary_by_hand() -> None:
    call = {"input_tokens": 10, "output_tokens": 5, "latency_s": 1.0, "cost_usd": 0.01}
    rows = [
        pair(1, "scored", True, coverage=1.0, **call),
        pair(2, "scored", False, coverage=0.5, **call),
        pair(3, "unparseable", False, **(call | {"latency_s": 4.0})),
        pair(4, "error", None),
        pair(5, "error", None, kind="human_rubric"),
        pair(6, "pending_human", None, kind="human_rubric", **call),
        pair(1, "scored", True, "prs_Arab"),
    ]
    english, dari = m.summarize([s for s, _ in rows], [r for _, r in rows])
    assert (english.n, english.n_scored, english.n_correct) == (6, 2, 1)
    assert (english.n_unparseable, english.n_error, english.n_pending_human) == (1, 2, 1)
    assert english.accuracy == pytest.approx(1 / 3)
    # The failed rubric item could never have been auto-graded: 1 / (2 + 1 + 1).
    assert english.accuracy_errors_as_wrong == 0.25
    assert english.mean_fact_coverage == 0.75
    assert (english.input_tokens, english.output_tokens) == (40, 20)
    assert (english.mean_latency_s, english.median_latency_s) == (1.75, 1.0)
    assert english.total_cost_usd == pytest.approx(0.04)
    assert english.cost_per_success_usd == pytest.approx(0.04)
    assert dari.condition == "prs_Arab"
    assert (dari.total_cost_usd, dari.n_cost_unknown, dari.input_tokens) == (None, 1, None)


def test_partly_unknown_cost_is_not_understated() -> None:
    rows = [pair(1, "scored", True, cost_usd=1.0), pair(2, "scored", True)]
    (group,) = m.summarize([s for s, _ in rows], [r for _, r in rows])
    assert (group.total_cost_usd, group.n_cost_unknown) == (None, 1)


def test_summary_needs_matching_unique_records() -> None:
    s, r = pair(1, "scored", True)
    assert m.summarize([], []) == []
    for scores, responses in (([s], []), ([s, s], [r, r])):
        with pytest.raises(ValueError, match="one to one"):
            m.summarize(scores, responses)
