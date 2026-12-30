"""When asked for Afghan Dari, does a model choose the Dari word or the Iranian one?

Finds FLORES-200 sentences where the professional Dari translation uses a word from
DariKit's lexicon and the professional Iranian Persian translation uses its listed
equivalent. A local Ollama model then translates those sentences into Dari, or into
Iranian Persian with `--ask-for` as a control.

    uv run python scripts/word_choice.py --flores DIR --model qwen3.6:35b-a3b --output result.json

The lexicon is unverified, but every case counted here is one where the professional
translators made the same distinction. FLORES is not copied into this repository.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from darikit.lexicon import default_lexicon

ENDINGS = ("", "ها", "های", "هایی", "ی", "ان", "یی", "هایش", "ش")
ARABIC_TO_PERSIAN = str.maketrans("يك", "یک", "\u200c")


def words(text: str) -> list[str]:
    text = text.translate(ARABIC_TO_PERSIAN)
    return "".join(c if c.isalnum() else " " for c in text).split()


def uses(tokens: list[str], forms: tuple[str, ...]) -> bool:
    """Whole words only, allowing common endings. Multi-word forms must be adjacent."""
    joined = f" {' '.join(tokens)} "
    return any(f" {' '.join(words(form))}{end} " in joined for form in forms for end in ENDINGS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--flores", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ask-for", default="Afghan Dari")
    parser.add_argument("--instruction", default="", help="extra sentence added to the prompt")
    parser.add_argument("--save-text", type=Path, help="keep translations (do not commit them)")
    parser.add_argument("--from-text", type=Path, help="score saved translations instead")
    parser.add_argument("--url", default="http://localhost:11434")
    args = parser.parse_args()

    text = {
        lang: [
            line
            for split in ("dev", "devtest")
            for line in (args.flores / f"{lang}.{split}").read_text(encoding="utf-8").splitlines()
        ]
        for lang in ("eng_Latn", "prs_Arab", "pes_Arab")
    }
    tokens = {lang: [words(s) for s in text[lang]] for lang in ("prs_Arab", "pes_Arab")}
    cases = []
    for entry in default_lexicon().entries:
        dari = (entry.lemma, *entry.variants)
        iranian = tuple(entry.iranian_persian_equivalents)
        for i, (d, p) in enumerate(zip(tokens["prs_Arab"], tokens["pes_Arab"], strict=True)):
            if uses(d, dari) and not uses(d, iranian) and uses(p, iranian) and not uses(p, dari):
                cases.append((entry.lemma, dari, iranian, i))
    print(
        f"{len(cases)} cases, {len({c[0] for c in cases})} words, {len({c[3] for c in cases})} sentences"
    )
    if not args.model and not args.from_text:
        print(Counter(c[0] for c in cases).most_common())
        return

    extra = f" {args.instruction}" if args.instruction else ""

    def translate(i: int) -> str:
        prompt = (
            f"Translate this English sentence into {args.ask_for}."
            f"{extra} Reply with only the translation.\n\n{text['eng_Latn'][i]}"
        )
        body = {
            "model": args.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "seed": 0, "num_predict": 400, "num_ctx": 4096},
        }
        response = client.post("/api/chat", json=body).raise_for_status()
        return str(response.json()["message"]["content"])

    needed = sorted({c[3] for c in cases})
    if args.from_text:
        saved: dict[str, str] = json.loads(args.from_text.read_text(encoding="utf-8"))
        translations = [saved[str(i)] for i in needed]
    else:
        with httpx.Client(base_url=args.url, timeout=300) as client, ThreadPoolExecutor(2) as pool:
            translations = list(pool.map(translate, needed))
    if args.save_text:
        kept = {str(i): t for i, t in zip(needed, translations, strict=True)}
        args.save_text.write_text(json.dumps(kept, ensure_ascii=False, indent=1), "utf-8")
    output = dict(zip(needed, map(words, translations), strict=True))
    result: dict[str, Counter[str]] = {}
    for lemma, dari, iranian, i in cases:
        chose_dari, chose_iranian = uses(output[i], dari), uses(output[i], iranian)
        choice = {(True, True): "both", (True, False): "dari", (False, True): "iranian"}.get(
            (chose_dari, chose_iranian), "neither"
        )
        result.setdefault(lemma, Counter())[choice] += 1
    total = sum(result.values(), Counter())
    print(dict(total))
    for lemma, counts in sorted(result.items(), key=lambda kv: -sum(kv[1].values())):
        print(lemma, dict(counts))
    if args.output:
        record = {
            "model": args.model,
            "asked_for": args.ask_for,
            "instruction": args.instruction,
            "total": total,
            "by_word": result,
        }
        args.output.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main()
