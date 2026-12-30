"""The reading_check.py questions in batches of 30, to match models that are asked that way.

    uv run python scripts/reading_batch.py --flores DIR --belebele DIR \\
        --model qwen3.6:35b-a3b --output result.json

Uses the same fixed random sample as `reading_check.py --limit 450`.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

import httpx
from reading_check import Question, load

BATCH = 30
INSTRUCTION = (
    "Answer a multiple-choice reading quiz. There are 30 numbered items: a passage, a question "
    "and four options. Choose the option best supported by the passage as written. Answer every "
    "item, even if unsure. Reply with only 30 lines in the form `number:option`, for example "
    "`1:3`, in order, with nothing else."
)


def render(number: int, item: Question, language: str) -> str:
    options = "\n".join(f"{n}) {text}" for n, text in enumerate(item.options, 1))
    return f"### {number}\nPassage: {item.passages[language]}\nQuestion: {item.question}\n{options}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--flores", type=Path, required=True)
    parser.add_argument("--belebele", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--languages", nargs="+", default=["eng_Latn", "prs_Arab"])
    parser.add_argument("--limit", type=int, default=450)
    parser.add_argument("--url", default="http://localhost:11434")
    args = parser.parse_args()

    questions = load(args.flores, args.belebele, args.languages)
    questions = random.Random(0).sample(questions, args.limit)
    replies: dict[str, dict[str, str]] = {}
    tokens: dict[str, list[int]] = {}
    with httpx.Client(base_url=args.url, timeout=900) as client:
        for language in args.languages:
            replies[language], tokens[language] = {}, [0, 0]
            for start in range(0, len(questions), BATCH):
                batch = questions[start : start + BATCH]
                items = "\n\n".join(render(n, q, language) for n, q in enumerate(batch, 1))
                body = {
                    "model": args.model,
                    "messages": [{"role": "user", "content": f"{INSTRUCTION}\n\n{items}"}],
                    "stream": False,
                    "think": False,
                    "options": {"temperature": 0, "seed": 0, "num_predict": 400, "num_ctx": 24576},
                }
                reply = client.post("/api/chat", json=body).raise_for_status().json()
                found = dict(re.findall(r"(\d+)\s*:\s*([1-4])", reply["message"]["content"]))
                replies[language] |= {q.id: found.get(str(n), "") for n, q in enumerate(batch, 1)}
                tokens[language][0] += reply["prompt_eval_count"]
                tokens[language][1] += reply["eval_count"]
            right = sum(replies[language][q.id] == q.answer for q in questions)
            print(f"{language}: {right}/{len(questions)}, tokens in and out {tokens[language]}")
    record = {
        "model": args.model,
        "questions": len(questions),
        "key": {q.id: q.answer for q in questions},
        "passage": {q.id: q.passage_id for q in questions},
        "replies": replies,
        "tokens_in_out": tokens,
    }
    args.output.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
