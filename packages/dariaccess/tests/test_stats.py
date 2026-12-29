import random

import pytest
from dariaccess.schema import Condition, ScoreRecord
from dariaccess.stats import (
    bootstrap_mean_ci,
    holm,
    intervention_comparison,
    mcnemar_exact,
    paired_comparison,
)
from hypothesis import given
from hypothesis import strategies as st

EN, PRS = Condition.ENGLISH, Condition.DARI


def rec(
    n: int, condition: Condition, correct: bool | None, arm: str = "baseline", status: str = ""
) -> ScoreRecord:
    task = f"DA_EDU_{n:04}"
    return ScoreRecord(
        run_id="r", item_id=f"{task}:{condition.value}", task_id=task, condition=condition,
        intervention=arm, domain="education", difficulty="introductory",
        evaluation_type="exact_match", status=status or "scored", correct=correct,
    )  # fmt: skip


def test_mcnemar_by_hand() -> None:
    # b=1, c=9: 2 * (C(10,0) + C(10,1)) / 2^10 = 22 / 1024
    assert mcnemar_exact(1, 9) == mcnemar_exact(9, 1) == 22 / 1024
    # b=0, c=5: 2 / 32
    assert mcnemar_exact(0, 5) == 0.0625
    assert mcnemar_exact(0, 0) == mcnemar_exact(3, 3) == 1.0
    with pytest.raises(ValueError, match="non-negative"):
        mcnemar_exact(-1, 2)


def test_paired_by_hand() -> None:
    english = [True] * 8 + [False] * 2
    dari = [True] * 4 + [False] * 5 + [True]
    scores = [rec(i, EN, c) for i, c in enumerate(english)]
    scores += [rec(i, PRS, c) for i, c in enumerate(dari)]
    result = paired_comparison(scores, EN, PRS, "baseline", n_boot=2000, seed=3)
    # Tasks 4-7 only English, task 9 only Dari: 0.8 - 0.5 = (4 - 1) / 10.
    assert (result.n_pairs, result.accuracy_a, result.accuracy_b) == (10, 0.8, 0.5)
    assert (result.only_a_correct, result.only_b_correct) == (4, 1)
    assert result.difference == pytest.approx(0.3)
    assert result.mcnemar_p == 0.375  # 2 * (1 + 5) / 32
    assert result.ci_low is not None and result.ci_high is not None
    assert result.ci_low < 0.3 < result.ci_high
    assert "only 10 pairs" in result.notes[0]
    shuffled = random.Random(1).sample(scores, len(scores))
    assert paired_comparison(shuffled, EN, PRS, "baseline", n_boot=2000, seed=3) == result


def test_bootstrap_interval_against_normal_theory() -> None:
    # 100 zeros and 100 ones: SE = 0.5 / sqrt(200) = 0.03536, so 0.5 +/- 0.0693.
    interval = bootstrap_mean_ci([0.0] * 100 + [1.0] * 100, n_boot=10_000, seed=0)
    assert interval == pytest.approx((0.4307, 0.5693), abs=0.01)
    with pytest.raises(ValueError, match="positive"):
        bootstrap_mean_ci([0.0, 1.0], n_boot=0, seed=0)


def test_dropped_tasks_and_error_sensitivity() -> None:
    scores = [
        rec(1, EN, True), rec(1, PRS, None, status="error"),
        rec(2, EN, True),
        rec(3, EN, None, status="pending_human"), rec(3, PRS, True),
        rec(4, EN, True), rec(4, PRS, True), rec(4, PRS, False, arm="other"),
    ]  # fmt: skip
    result = paired_comparison(scores, EN, PRS, "baseline", n_boot=50)
    assert result.n_pairs == 1
    assert result.dropped_tasks == {
        "DA_EDU_0001": "error in prs_Arab",
        "DA_EDU_0002": "missing in prs_Arab",
        "DA_EDU_0003": "pending_human in eng_Latn",
    }
    assert result.ci_low is None
    worst = paired_comparison(scores, EN, PRS, "baseline", n_boot=50, errors_as_wrong=True)
    assert (worst.n_pairs, worst.only_a_correct) == (2, 1)
    assert "DA_EDU_0001" not in worst.dropped_tasks


def test_no_pairs_and_no_variation() -> None:
    empty = paired_comparison([], EN, PRS, "baseline")
    assert (empty.n_pairs, empty.difference, empty.notes) == (0, None, ["no usable pairs"])
    same = [rec(i, c, True) for i in range(5) for c in (EN, PRS)]
    result = paired_comparison(same, EN, PRS, "baseline", n_boot=50)
    assert (result.ci_low, result.ci_high, result.mcnemar_p) == (0.0, 0.0, 1.0)
    assert "no width" in result.notes[0]


def test_pooled_runs_are_refused() -> None:
    with pytest.raises(ValueError, match="one run at a time"):
        paired_comparison([rec(1, EN, True), rec(1, EN, True)], EN, PRS, "baseline")


def test_intervention_comparison() -> None:
    scores = [rec(i, PRS, i < 2) for i in range(4)]
    scores += [rec(i, PRS, i < 3, arm="lexicon") for i in range(4)]
    result = intervention_comparison(scores, "lexicon", "baseline", PRS, n_boot=100)
    assert (result.arm_a, result.n_pairs, result.difference) == ("lexicon", 4, 0.25)


def test_holm_by_hand() -> None:
    # Sorted: .005*4=.02, .01*3=.03, .03*2=.06, .04*1=.04 raised to .06.
    assert holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm([0.9, 0.8]) == [1.0, 1.0]
    assert holm([]) == []
    with pytest.raises(ValueError, match="between 0 and 1"):
        holm([1.5])


@given(st.lists(st.floats(0, 1), max_size=12))
def test_holm_bounds_and_order(pvalues: list[float]) -> None:
    adjusted = holm(pvalues)
    bonferroni = [min(1.0, p * len(pvalues)) for p in pvalues]
    for p, a, b in zip(pvalues, adjusted, bonferroni, strict=True):
        assert p <= a <= b + 1e-12 or a == pytest.approx(b)
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    assert [adjusted[i] for i in order] == sorted(adjusted)


@given(st.integers(0, 40), st.integers(0, 40))
def test_mcnemar_is_a_symmetric_probability(b: int, c: int) -> None:
    assert 0 < mcnemar_exact(b, c) <= 1
    assert mcnemar_exact(b, c) == mcnemar_exact(c, b)
