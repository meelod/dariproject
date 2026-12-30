"""Does a model write Dari as well as it reads it, and is what it writes Dari?

Translates FLORES-200 sentences with a local Ollama model and scores them with chrF
against the professional translations. Text requested in Dari is also scored against the
Iranian Persian translation, to see which one it is closer to.

    uv run --with sacrebleu python scripts/translation_check.py --flores DIR \\
        --model qwen3.6:35b-a3b --output result.json

FLORES is not copied into this repository.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

NAMES = {
    "eng_Latn": "English",
    "prs_Arab": "Afghan Dari",
    "pes_Arab": "Iranian Persian (Farsi)",
}
DIRECTIONS = (
    ("eng_Latn", "prs_Arab"),
    ("eng_Latn", "pes_Arab"),
    ("prs_Arab", "eng_Latn"),
    ("pes_Arab", "eng_Latn"),
)


def translate(client: httpx.Client, model: str, text: str, source: str, target: str) -> str:
    prompt = (
        f"Translate this {NAMES[source]} sentence into {NAMES[target]}. "
        f"Reply with only the translation.\n\n{text}"
    )
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "seed": 0, "num_predict": 400, "num_ctx": 4096},
    }
    response = client.post("/api/chat", json=body).raise_for_status()
    return str(response.json()["message"]["content"]).strip()


def main() -> None:
    from sacrebleu.metrics.chrf import CHRF

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--flores", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sentences", type=int, default=100)
    parser.add_argument("--url", default="http://localhost:11434")
    args = parser.parse_args()

    metric = CHRF()
    total = len((args.flores / "eng_Latn.devtest").read_text(encoding="utf-8").splitlines())
    picked = range(0, total, total // args.sentences)[: args.sentences]
    text = {}
    for lang in NAMES:
        lines = (args.flores / f"{lang}.devtest").read_text(encoding="utf-8").splitlines()
        text[lang] = [lines[i] for i in picked]

    scores: dict[str, list[float]] = {}
    with httpx.Client(base_url=args.url, timeout=300) as client, ThreadPoolExecutor(2) as pool:
        for source, target in DIRECTIONS:

            def one(sentence: str, source: str = source, target: str = target) -> str:
                return translate(client, args.model, sentence, source, target)

            outputs = list(pool.map(one, text[source]))
            references = ["prs_Arab", "pes_Arab"] if target != "eng_Latn" else ["eng_Latn"]
            for reference in references:
                name = f"{source}->{target} scored against {reference}"
                scores[name] = [
                    metric.sentence_score(o, [r]).score
                    for o, r in zip(outputs, text[reference], strict=True)
                ]
                print(f"{name}: {sum(scores[name]) / len(scores[name]):.1f}", flush=True)
    record = {"model": args.model, "sentence_numbers": list(picked), "chrf": scores}
    args.output.write_text(json.dumps(record) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
