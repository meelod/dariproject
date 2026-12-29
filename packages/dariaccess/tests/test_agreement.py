import pytest
from dariaccess.agreement import cohen_kappa, krippendorff_alpha, raw_agreement, weighted_kappa
from hypothesis import given
from hypothesis import strategies as st

# Reliability data of the worked example in K. Krippendorff, "Computing
# Krippendorff's Alpha-Reliability" (4 observers, 12 units, missing data).
_ = None
KRIPPENDORFF = [
    [1, 2, 3, 3, 2, 1, 4, 1, 2, _, _, _],
    [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, _, 3],
    [_, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, _],
    [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, _],
]


@pytest.mark.parametrize(
    ("level", "published"), [("nominal", 0.743), ("ordinal", 0.815), ("interval", 0.849)]
)
def test_alpha_matches_published_example(level: str, published: float) -> None:
    assert krippendorff_alpha(KRIPPENDORFF, level) == pytest.approx(published, abs=0.0005)


def test_cohen_kappa_by_hand() -> None:
    # Yes/Yes 20, Yes/No 5, No/Yes 10, No/No 15:
    # po = 35/50 = .7, pe = .5*.6 + .5*.4 = .5, kappa = .2/.5 = .4
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert raw_agreement(a, b) == 0.7
    assert cohen_kappa(a, b) == pytest.approx(0.4)


def test_weighted_kappa_by_hand() -> None:
    a, b = [1, 2, 3, 3], [1, 3, 3, 1]
    # Linear: observed 0+1+0+2 = 3. Expected over all 16 pairs of
    # a{1:1,2:1,3:2} and b{1:2,3:2}: (0+4) + (2+2) + 2*(4+0) = 16.
    # 1 - 4*3/16 = .25
    assert weighted_kappa(a, b, [1, 2, 3], "linear") == pytest.approx(0.25)
    # Quadratic: observed 0+1+0+4 = 5; expected (0+8) + (2+2) + 2*(8+0) = 28.
    # 1 - 4*5/28 = 2/7
    assert weighted_kappa(a, b, [1, 2, 3]) == pytest.approx(2 / 7)


def test_undefined_and_invalid() -> None:
    assert raw_agreement([], []) is None
    assert cohen_kappa([], []) is None
    assert cohen_kappa(["x", "x"], ["x", "x"]) is None
    assert weighted_kappa([1, 1], [1, 1], [1, 2]) is None
    assert krippendorff_alpha([]) is None
    assert krippendorff_alpha([[1, None], [None, 2]]) is None
    assert krippendorff_alpha([["x", "x"], ["x", "x"]]) is None
    with pytest.raises(ValueError, match="same items"):
        raw_agreement([1], [1, 2])
    with pytest.raises(ValueError, match="outside the scale"):
        weighted_kappa([1], [9], [1, 2])
    with pytest.raises(ValueError, match="unique"):
        weighted_kappa([1], [1], [1, 1])
    with pytest.raises(ValueError, match="one entry per unit"):
        krippendorff_alpha([[1], [1, 2]])
    with pytest.raises(ValueError, match="numeric"):
        krippendorff_alpha([["a", "b"], ["a", "a"]], "ordinal")


labels = st.lists(st.tuples(st.integers(1, 5), st.integers(1, 5)), min_size=1, max_size=30)


@given(labels)
def test_coefficients_are_symmetric_and_at_most_one(pairs: list[tuple[int, int]]) -> None:
    a, b = [p[0] for p in pairs], [p[1] for p in pairs]
    scale = [1, 2, 3, 4, 5]
    for value, swapped in (
        (cohen_kappa(a, b), cohen_kappa(b, a)),
        (weighted_kappa(a, b, scale), weighted_kappa(b, a, scale)),
        (krippendorff_alpha([a, b], "ordinal"), krippendorff_alpha([b, a], "ordinal")),
    ):
        assert (value is None) == (swapped is None)
        if value is not None:
            assert value <= 1 + 1e-9
            assert value == pytest.approx(swapped)


@given(st.lists(st.booleans(), min_size=2, max_size=20))
def test_weighted_equals_unweighted_for_two_categories(a: list[bool]) -> None:
    b = a[1:] + a[:1]
    plain, weighted = cohen_kappa(a, b), weighted_kappa(a, b, [False, True], "linear")
    assert plain == (None if weighted is None else pytest.approx(weighted))
