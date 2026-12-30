"""Compare languages in a result file from reading_check.py.

uv run python scripts/reading_stats.py experiments/reading/qwen3.6-35b-a3b.json

Two questions can share a passage, so intervals resample whole passages.
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from dariaccess.stats import mcnemar_exact

PAIRS = (("eng_Latn", "prs_Arab"), ("pes_Arab", "prs_Arab"), ("eng_Latn", "pes_Arab"))
DRAWS = 5000


def compare(
    data: dict[str, Any], a: str, b: str, rng: random.Random, draws: int = DRAWS
) -> dict[str, Any]:
    """Language `a` minus language `b` on the same questions, in points."""
    key, replies = data["key"], data["replies"]
    by_passage: dict[int, list[int]] = defaultdict(list)
    only_a = only_b = 0
    for q, answer in key.items():
        right_a, right_b = replies[a][q] == answer, replies[b][q] == answer
        by_passage[data["passage"][q]].append(right_a - right_b)
        only_a += right_a and not right_b
        only_b += right_b and not right_a
    groups = [(sum(g), len(g)) for g in by_passage.values()]
    means = []
    for _ in range(draws):
        sample = rng.choices(groups, k=len(groups))
        means.append(sum(s for s, _ in sample) / sum(n for _, n in sample))
    means.sort()
    return {
        "difference": (only_a - only_b) / len(key) * 100,
        "low": means[int(0.025 * draws)] * 100,
        "high": means[int(0.975 * draws) - 1] * 100,
        "only_a": only_a,
        "only_b": only_b,
        "p": mcnemar_exact(only_a, only_b),
    }


def main() -> None:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    key = data["key"]
    print(f"{data['model']}, {len(key)} questions")
    for condition, answers in data["replies"].items():
        right = sum(answers[q] == a for q, a in key.items())
        unread = sum(not a for a in answers.values())
        print(f"  {condition:11} {right / len(key):.1%}  (unreadable replies: {unread})")
    rng = random.Random(0)
    for a, b in PAIRS:
        if a not in data["replies"] or b not in data["replies"]:
            continue
        c = compare(data, a, b, rng)
        print(
            f"  {a} minus {b}: {c['difference']:+.1f} points, 95% interval {c['low']:+.1f} to "
            f"{c['high']:+.1f}; only {a} right {c['only_a']}, only {b} right {c['only_b']}, "
            f"exact McNemar p = {c['p']:.2g}"
        )


if __name__ == "__main__":
    main()
