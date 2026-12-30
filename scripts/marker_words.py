"""Which variety does a text look like, using words learned from professional translations?

A check on word_choice.py that does not use DariKit's lexicon. Marker words are those that
FLORES-200's professional translators used far more often in one variety than the other.
They are learned from sentences outside the ones being scored. Every lexicon word is left
out, and spacing and spelling variants are merged first.

    uv run python scripts/marker_words.py --flores DIR --text NAME=translations.json ...

Translation files map FLORES sentence numbers to text, as word_choice.py --save-text writes.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from darikit.lexicon import default_lexicon
from word_choice import words as split_words

MIN_SENTENCES = 6
MIN_RATIO = 6.0
# Spacing and spelling habits differ between the two translations. They are not vocabulary.
SPELLING = str.maketrans("أإآؤۀ\u200c", "اااوه ")
AFFIXES = """
    می نمی بی ها های هایی هایش هایشان ای ی ام ات اش ایم اید اند
    مان تان شان تر ترین گان گی کننده
"""


def words(text: str) -> list[str]:
    found = (re.sub(r"^ن?می(?=..)", "", w) for w in split_words(text.translate(SPELLING)))
    return [w for w in found if w not in AFFIXES.split()]


def learn(own: list[set[str]], other: list[set[str]], skip: set[str]) -> set[str]:
    a, b = Counter(w for s in own for w in s), Counter(w for s in other for w in s)
    return {
        w
        for w, n in a.items()
        if n >= MIN_SENTENCES and n >= MIN_RATIO * (b[w] + 0.5) and w not in skip
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--flores", type=Path, required=True)
    parser.add_argument("--text", nargs="+", required=True, metavar="NAME=FILE")
    parser.add_argument("--show-words", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    texts = {}
    for item in args.text:
        name, _, file = item.partition("=")
        texts[name] = {int(k): v for k, v in json.loads(Path(file).read_text("utf-8")).items()}
    scored = set.intersection(*(set(t) for t in texts.values()))
    lines = {
        lang: [
            line
            for split in ("dev", "devtest")
            for line in (args.flores / f"{lang}.{split}").read_text(encoding="utf-8").splitlines()
        ]
        for lang in ("prs_Arab", "pes_Arab")
    }
    train = {
        lang: [set(words(s)) for i, s in enumerate(rows) if i not in scored]
        for lang, rows in lines.items()
    }
    skip = {
        w
        for e in default_lexicon().entries
        for form in (e.lemma, *e.variants, *e.iranian_persian_equivalents)
        for w in words(form)
    }
    dari = learn(train["prs_Arab"], train["pes_Arab"], skip)
    iranian = learn(train["pes_Arab"], train["prs_Arab"], skip)
    print(
        f"{len(dari)} Dari markers, {len(iranian)} Iranian markers, {len(scored)} sentences scored"
    )
    if args.show_words:
        print("Dari:", " ".join(sorted(dari)), "\nIranian:", " ".join(sorted(iranian)))

    texts["professional Dari"] = {i: lines["prs_Arab"][i] for i in scored}
    texts["professional Iranian Persian"] = {i: lines["pes_Arab"][i] for i in scored}
    record: dict[str, dict[str, int]] = {}
    for name, text in texts.items():
        tokens = [w for i in scored for w in words(text[i])]
        d, p = sum(w in dari for w in tokens), sum(w in iranian for w in tokens)
        record[name] = {"dari": d, "iranian": p}
        share = f"{d / (d + p):.0%}" if d + p else "none"
        print(f"{name}: {d} Dari, {p} Iranian marker words; Dari share {share}")
    if args.output:
        summary = {
            "sentences": len(scored),
            "dari_markers": len(dari),
            "iranian_markers": len(iranian),
            "texts": record,
        }
        args.output.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
