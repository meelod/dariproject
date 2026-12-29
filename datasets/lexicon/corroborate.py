"""Record which lexicon lemmas also occur in public Dari word lists.

Usage: uv run python datasets/lexicon/corroborate.py AAII_MARKERS.csv DARIBERT_VOCAB.csv

Download the two files at the revisions below first; this script does not use
the network. A match means that someone else listed the same spelling. It does
not mean that a Dari speaker approved our entry.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from darikit.lexicon import match_key

DATA = Path(__file__).parents[2] / "packages/darikit/src/darikit/data/lexicon.jsonl"
AAII = (
    "https://github.com/FraidoonOmarzai/Dari-Pashto-LLM-v0.1/blob/"
    "2cf63442bae7778cf6ac7485032bbb45ddf04c55/eval/dialect_markers.csv",
    "2cf63442bae7778cf6ac7485032bbb45ddf04c55",
)
DARIBERT = (
    "https://huggingface.co/hahang/DariBERT/blob/"
    "bae1b4f14b18a2d4efc32f33ead70e939b474861/dariBERT_v1_training_vocabulary.csv",
    "bae1b4f14b18a2d4efc32f33ead70e939b474861",
)


def main(aaii_path: str, daribert_path: str) -> None:
    found: dict[str, list[dict[str, str]]] = {}

    def add(source: tuple[str, str], form: str, gloss: str, equivalent: str) -> None:
        record = {
            "url": source[0],
            "revision": source[1],
            "listed_gloss": gloss.strip(),
            "listed_equivalent": equivalent.strip(),
        }
        found.setdefault(match_key(form), []).append(record)

    with open(aaii_path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["lang"] == "prs":
                add(AAII, row["afghan_form"], row["meaning"], row["other_form"])
    with open(daribert_path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            add(DARIBERT, row["dari"], row["english"], row["persian"])

    entries = [json.loads(line) for line in DATA.read_text("utf-8").splitlines()]
    for entry in entries:
        entry["corroboration"] = found.get(match_key(entry["lemma"]), [])
    DATA.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), "utf-8")
    print(f"{sum(bool(e['corroboration']) for e in entries)} of {len(entries)} lemmas are listed")
    for entry in entries:
        for item in entry["corroboration"]:
            print(entry["lemma"], entry["english_glosses"], "|", item["listed_gloss"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
