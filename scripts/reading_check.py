"""Does a model read a passage as well in Dari as in English?

Belebele has no Dari version, but its passages are FLORES-200 sentences, and FLORES-200
has professional Dari translations. This rebuilds each passage in Dari and asks the
original English question about it, so only the passage language changes.

    uv run python scripts/reading_check.py --flores DIR --belebele DIR \\
        --model qwen3.6:35b-a3b --output result.json

FLORES needs `<lang>.dev` and `<lang>.devtest`; Belebele needs `eng_Latn.jsonl`. Neither
dataset is copied into this repository. Runs against a local Ollama server.

`--languages` accepts any FLORES codes, so other languages can be compared on the same
questions. `--translate-first LANG` has the model put the passage into English before
it answers, to separate not understanding the passage from not finding the answer.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

LANGUAGES = ("eng_Latn", "prs_Arab", "pes_Arab")
NO_PASSAGE = "no_passage"


@dataclass(frozen=True)
class Question:
    id: str
    passage_id: int
    passages: dict[str, str]
    question: str
    options: tuple[str, ...]
    answer: str


def squash(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.lower())


def split_passage(passage: str, sentences: dict[str, int]) -> list[int]:
    """Find the FLORES sentences that make up a Belebele passage, in order."""
    rest, found = squash(passage), []
    while rest:
        end = next((k for k in range(len(rest), 0, -1) if rest[:k] in sentences), None)
        if end is None:
            raise ValueError(f"passage is not made of FLORES sentences: {passage[:60]}")
        found.append(sentences[rest[:end]])
        rest = rest[end:]
    return found


def load(flores: Path, belebele: Path, languages: Sequence[str]) -> list[Question]:
    text = {
        lang: [
            line
            for split in ("dev", "devtest")
            for line in (flores / f"{lang}.{split}").read_text(encoding="utf-8").splitlines()
        ]
        for lang in {"eng_Latn", *languages}
    }
    sentences = {squash(s): i for i, s in enumerate(text["eng_Latn"])}
    questions = []
    for line in (belebele / "eng_Latn.jsonl").read_text(encoding="utf-8").splitlines():
        row: dict[str, Any] = json.loads(line)
        parts = split_passage(row["flores_passage"], sentences)
        questions.append(
            Question(
                id=f"{parts[0]}:{row['question_number']}",
                passage_id=parts[0],
                passages={lang: " ".join(text[lang][i] for i in parts) for lang in languages},
                question=row["question"],
                options=tuple(row[f"mc_answer{i}"] for i in range(1, 5)),
                answer=str(row["correct_answer_num"]),
            )
        )
    return questions


def translate(client: httpx.Client, model: str, passage: str) -> str:
    prompt = f"Translate this passage into English. Reply with only the translation.\n\n{passage}"
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "seed": 0, "num_predict": 700, "num_ctx": 4096},
    }
    response = client.post("/api/chat", json=body).raise_for_status()
    return str(response.json()["message"]["content"]).strip()


def ask(client: httpx.Client, model: str, item: Question, condition: str) -> str:
    options = "\n".join(f"{i}) {text}" for i, text in enumerate(item.options, 1))
    passage = "" if condition == NO_PASSAGE else f"Passage:\n{item.passages[condition]}\n\n"
    prompt = f"{passage}Question: {item.question}\n{options}\n\nReply with only the number of the correct option."
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0, "seed": 0, "num_predict": 8, "num_ctx": 4096},
    }
    if not model.startswith("phi"):
        body["think"] = False
    response = client.post("/api/chat", json=body).raise_for_status()
    match = re.search(r"[1-4]", response.json()["message"]["content"])
    return match.group() if match else ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--flores", type=Path, required=True)
    parser.add_argument("--belebele", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="a fixed random sample of N questions")
    parser.add_argument("--languages", nargs="+", default=list(LANGUAGES))
    parser.add_argument("--translate-first", metavar="LANG")
    parser.add_argument("--skip-no-passage", action="store_true")
    parser.add_argument("--url", default="http://localhost:11434")
    args = parser.parse_args()

    questions = load(args.flores, args.belebele, args.languages)
    if args.limit:
        questions = random.Random(0).sample(questions, args.limit)
    replies: dict[str, dict[str, str]] = {}
    with httpx.Client(base_url=args.url, timeout=300) as client, ThreadPoolExecutor(2) as pool:
        conditions = list(args.languages)
        if args.translate_first:
            source, name = args.translate_first, f"{args.translate_first}_translated_first"
            texts = sorted({q.passages[source] for q in questions})
            english = dict(
                zip(texts, pool.map(lambda t: translate(client, args.model, t), texts), strict=True)
            )
            for q in questions:
                q.passages[name] = english[q.passages[source]]
            conditions.append(name)
        if not args.skip_no_passage:
            conditions.append(NO_PASSAGE)
        for condition in conditions:
            answers = list(
                pool.map(lambda q, c=condition: ask(client, args.model, q, c), questions)
            )
            replies[condition] = {q.id: a for q, a in zip(questions, answers, strict=True)}
            right = sum(a == q.answer for q, a in zip(questions, answers, strict=True))
            print(
                f"{condition}: {right}/{len(questions)} = {right / len(questions):.1%}", flush=True
            )
    record = {
        "model": args.model,
        "questions": len(questions),
        "key": {q.id: q.answer for q in questions},
        "passage": {q.id: q.passage_id for q in questions},
        "replies": replies,
    }
    args.output.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
