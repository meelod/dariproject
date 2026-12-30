"""Count a local Ollama model's tokens on the same sentences in several languages.

    uv run python scripts/token_check.py FLORES_DIR --model qwen3.6:35b-a3b

FLORES_DIR holds FLORES-200 devtest files such as `prs_Arab.devtest`, one sentence
per line. Get them from their source: they are not copied into this repository.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

LANGUAGES = ("eng_Latn", "prs_Arab", "pes_Arab")
BATCH = 15


def count_tokens(client: httpx.Client, model: str, text: str) -> int:
    options = {"num_predict": 1, "num_ctx": 8192, "temperature": 0}
    body = {"model": model, "prompt": text, "raw": True, "stream": False, "options": options}
    response = client.post("/api/generate", json=body).raise_for_status()
    return int(response.json()["prompt_eval_count"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("flores_dir", type=Path)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sentences", type=int, default=300)
    parser.add_argument("--url", default="http://localhost:11434")
    args = parser.parse_args()

    counts: dict[str, list[int]] = {}
    with httpx.Client(base_url=args.url, timeout=300) as client:
        for language in LANGUAGES:
            path = args.flores_dir / f"{language}.devtest"
            lines = path.read_text(encoding="utf-8").splitlines()[: args.sentences]
            if len(lines) < args.sentences:
                parser.error(f"{path} has only {len(lines)} sentences")
            counts[language] = [
                count_tokens(client, args.model, "\n".join(lines[i : i + BATCH]))
                for i in range(0, len(lines), BATCH)
            ]

    english = counts["eng_Latn"]
    for language, tokens in counts.items():
        ratios = [a / b for a, b in zip(tokens, english, strict=True)]
        print(
            f"{language}: {sum(tokens)} tokens, {sum(tokens) / sum(english):.2f}x English "
            f"(batches of {BATCH}: {min(ratios):.2f} to {max(ratios):.2f})"
        )

    if args.output:
        record = {
            "model": args.model,
            "sentences": args.sentences,
            "batch": BATCH,
            "tokens": {language: sum(tokens) for language, tokens in counts.items()},
        }
        args.output.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
