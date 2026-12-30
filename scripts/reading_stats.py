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

from dariaccess.stats import mcnemar_exact

PAIRS = (("eng_Latn", "prs_Arab"), ("pes_Arab", "prs_Arab"), ("eng_Latn", "pes_Arab"))
DRAWS = 5000


def main() -> None:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    key = data["key"]
    right = {c: {q: a == key[q] for q, a in r.items()} for c, r in data["replies"].items()}
    print(f"{data['model']}, {len(key)} questions")
    for condition, marks in right.items():
        unread = sum(not a for a in data["replies"][condition].values())
        print(
            f"  {condition:11} {sum(marks.values()) / len(key):.1%}  (unreadable replies: {unread})"
        )
    rng = random.Random(0)
    for a, b in PAIRS:
        if a not in right or b not in right:
            continue
        by_passage: dict[int, list[int]] = defaultdict(list)
        for q in key:
            by_passage[data["passage"][q]].append(right[a][q] - right[b][q])
        groups = list(by_passage.values())
        draws = []
        for _ in range(DRAWS):
            sample = [x for g in rng.choices(groups, k=len(groups)) for x in g]
            draws.append(sum(sample) / len(sample))
        draws.sort()
        only_a = sum(right[a][q] and not right[b][q] for q in key)
        only_b = sum(right[b][q] and not right[a][q] for q in key)
        gap = (only_a - only_b) / len(key)
        low, high = draws[int(0.025 * DRAWS)], draws[int(0.975 * DRAWS) - 1]
        print(
            f"  {a} minus {b}: {gap * 100:+.1f} points, 95% interval {low * 100:+.1f} to "
            f"{high * 100:+.1f}; only {a} right {only_a}, only {b} right {only_b}, "
            f"exact McNemar p = {mcnemar_exact(only_a, only_b):.2g}"
        )


if __name__ == "__main__":
    main()
