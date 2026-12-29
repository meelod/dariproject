"""Inter-rater agreement. Functions return None where a coefficient is undefined."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Sequence
from typing import Literal


def _paired(a: Sequence[Hashable], b: Sequence[Hashable]) -> int:
    if len(a) != len(b):
        raise ValueError("raters must label the same items")
    return len(a)


def raw_agreement(a: Sequence[Hashable], b: Sequence[Hashable]) -> float | None:
    """Share of items given the same label."""
    n = _paired(a, b)
    return sum(x == y for x, y in zip(a, b, strict=True)) / n if n else None


def cohen_kappa(a: Sequence[Hashable], b: Sequence[Hashable]) -> float | None:
    """Unweighted Cohen's kappa; None when chance agreement is already perfect."""
    n = _paired(a, b)
    if not n:
        return None
    count_a, count_b = Counter(a), Counter(b)
    # Integer counts keep the "chance agreement equals one" test exact.
    chance = sum(count_a[label] * count_b[label] for label in count_a)
    if chance == n * n:
        return None
    observed = sum(x == y for x, y in zip(a, b, strict=True))
    return (n * observed - chance) / (n * n - chance)


def weighted_kappa(
    a: Sequence[Hashable],
    b: Sequence[Hashable],
    categories: Sequence[Hashable],
    weights: Literal["linear", "quadratic"] = "quadratic",
) -> float | None:
    """Weighted kappa for ordinal labels; ``categories`` lists the scale in order."""
    n = _paired(a, b)
    rank = {category: i for i, category in enumerate(categories)}
    if len(rank) != len(categories):
        raise ValueError("categories must be unique")
    if unknown := (set(a) | set(b)) - rank.keys():
        raise ValueError(f"labels outside the scale: {sorted(map(str, unknown))}")
    power = 1 if weights == "linear" else 2
    observed = sum(abs(rank[x] - rank[y]) ** power for x, y in zip(a, b, strict=True))
    count_a, count_b = Counter(a), Counter(b)
    expected = sum(
        count_a[x] * count_b[y] * abs(rank[x] - rank[y]) ** power for x in count_a for y in count_b
    )
    return 1 - n * observed / expected if expected else None


def krippendorff_alpha(
    ratings: Sequence[Sequence[Hashable | None]],
    level: Literal["nominal", "ordinal", "interval"] = "nominal",
) -> float | None:
    """Krippendorff's alpha for a raters-by-units table; None marks a missing rating.

    Ordinal and interval levels need numeric ratings. Units rated only once
    are unpairable and ignored.
    """
    if len({len(row) for row in ratings}) > 1:
        raise ValueError("every rater needs one entry per unit (use None for missing)")
    units = [[v for v in unit if v is not None] for unit in zip(*ratings, strict=True)]
    units = [unit for unit in units if len(unit) > 1]
    totals = Counter(value for unit in units for value in unit)
    n = totals.total()

    distance: dict[tuple[Hashable, Hashable], float] = {}
    if level == "nominal":
        distance = {(c, k): float(c != k) for c in totals for k in totals}
    else:
        numeric: dict[Hashable, float] = {}
        for value in totals:
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise ValueError(f"{level} ratings must be numeric, got {value!r}")
            numeric[value] = float(value)
        for c in totals:
            for k in totals:
                if level == "interval":
                    gap = numeric[c] - numeric[k]
                else:
                    low, high = sorted((numeric[c], numeric[k]))
                    between = sum(totals[g] for g in totals if low <= numeric[g] <= high)
                    gap = between - (totals[c] + totals[k]) / 2
                distance[c, k] = gap**2

    expected = sum(totals[c] * totals[k] * distance[c, k] for c in totals for k in totals)
    if not expected:
        return None
    observed = sum(
        sum(distance[c, k] for c in unit for k in unit) / (len(unit) - 1) for unit in units
    )
    return 1 - (n - 1) * observed / expected
