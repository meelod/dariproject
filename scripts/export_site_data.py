"""Write the website's data files from the repository's own data and stored runs.

Every number on the site comes from here, so nothing is typed in by hand.
Use --check to fail if the committed files are out of date.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

from dariaccess import analysis, runner
from dariaccess.dataset import load_items
from dariaccess.metrics import summarize
from darikit.lexicon import default_lexicon
from reading_stats import compare

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "website" / "src" / "data"
RUNS = {
    "ollama-smoke-20261229T232640319553Z": "Run 2, after fixes",
    "ollama-smoke-20261229T232121378251Z": "Run 1",
}


def tasks() -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for item in load_items(ROOT / "datasets/benchmark/pilot_v0.1.0.jsonl"):
        task = grouped.setdefault(
            item.task_id,
            {
                "id": item.task_id,
                "domain": item.domain,
                "subdomain": item.subdomain,
                "difficulty": item.difficulty,
                "evaluationType": item.evaluation_type.value,
                "originalLanguage": item.original_language,
                "items": {},
            },
        )
        task["items"][item.condition.value] = {
            "prompt": item.prompt,
            "context": item.context,
            "options": item.options,
            "reference": item.reference_answer,
            "mixedScript": "mixed_script_context" in item.tags,
            "code": "code_context" in item.tags,
            "status": item.validation_status.value,
        }
    return list(grouped.values())


def run(run_id: str, label: str) -> dict[str, Any]:
    folder = ROOT / "experiments" / "results" / run_id
    manifest = runner.load_manifest(folder)
    responses = runner.load_responses(folder)
    scores = {s.item_id: s for s in analysis.load_scores(folder)}
    answers = {
        r.item_id: {
            "text": r.response_text,
            "status": scores[r.item_id].status,
            "correct": scores[r.item_id].correct,
            "parsed": scores[r.item_id].parsed_answer,
            "missing": scores[r.item_id].missing_facts,
            "outputTokens": r.output_tokens,
            "cutOff": r.finish_reason == "length",
        }
        for r in sorted(responses, key=lambda r: r.item_id)
    }
    return {
        "id": run_id,
        "label": label,
        "model": manifest["config"]["model"]["model"],
        "quantization": manifest["model_info"]["quantization"],
        "backend": manifest["model_info"]["backend"],
        "sampling": manifest["config"]["sampling"],
        "date": manifest["started_at"][:10],
        "answers": answers,
        "summary": {
            g.condition.value: {
                "correct": g.n_correct,
                "gradable": g.n_scored + g.n_unparseable,
                "pending": g.n_pending_human,
            }
            for g in summarize(list(scores.values()), responses)
        },
        "size": {
            condition.value: {
                "tokens": round(ratios["input_tokens"], 2),
                "characters": round(ratios["prompt_chars"], 2),
                "bytes": round(ratios["prompt_bytes"], 2),
            }
            for condition, ratios in analysis.tokenization_overhead(responses).items()
        },
        "comparisons": [
            {
                "label": c.label.split(": ", 1)[1],
                "pairs": c.main.n_pairs,
                "onlyA": c.main.only_a_correct,
                "onlyB": c.main.only_b_correct,
                "difference": round(c.main.difference or 0.0, 3),
                "low": c.main.ci_low,
                "high": c.main.ci_high,
            }
            for c in analysis.planned_comparisons(list(scores.values()))
        ],
    }


def lexicon() -> dict[str, Any]:
    lex = default_lexicon()
    return {
        "entries": [
            {
                "id": e.id,
                "lemma": e.lemma,
                "variants": list(e.variants),
                "english": list(e.english_glosses),
                "iranian": list(e.iranian_persian_equivalents),
                "romanized": list(e.romanizations),
                "domain": e.domain,
                "listed": len(e.corroboration) > 0,
                "status": e.validation_status,
            }
            for e in lex.entries
        ],
        "expressions": [
            {
                "id": x.id,
                "expression": x.expression,
                "literal": x.literal_meaning,
                "meaning": x.intended_meaning,
                "status": x.validation_status,
            }
            for x in lex.expressions
        ],
    }


def stored(path: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((ROOT / "experiments" / path).read_text(encoding="utf-8"))
    return data


def reading(path: str, name: str) -> dict[str, Any]:
    data = stored(f"reading/{path}.json")
    key = data["key"]
    gap = compare(data, "eng_Latn", "prs_Arab", random.Random(0))
    return {
        "model": name,
        "questions": len(key),
        "correct": {
            language: sum(answers[q] == a for q, a in key.items())
            for language, answers in data["replies"].items()
        },
        "gap": {k: round(gap[k], 1) for k in ("difference", "low", "high")},
    }


def languages() -> list[dict[str, Any]]:
    """Every passage language on the shared 450 questions, against Dari."""
    data = stored("reading/qwen3.6-35b-a3b_languages.json")
    full = stored("reading/qwen3.6-35b-a3b.json")["replies"]
    for code in ("eng_Latn", "prs_Arab", "pes_Arab"):
        data["replies"][code] = full[code]
    rows = []
    for code, answers in data["replies"].items():
        row: dict[str, Any] = {
            "code": code,
            "correct": sum(answers[q] == a for q, a in data["key"].items()),
            "questions": len(data["key"]),
        }
        if code != "prs_Arab":
            versus = compare(data, "prs_Arab", code, random.Random(0), draws=3000)
            row |= {k: round(versus[k], 1) for k in ("difference", "low", "high")}
        rows.append(row)
    return sorted(rows, key=lambda row: -row["correct"])


def findings() -> dict[str, Any]:
    requests = {
        "qwen": "qwen_words_asked-dari",
        "qwenInstructed": "qwen_words_asked-dari-instructed",
        "qwenIranian": "qwen_words_asked-iranian",
        "claude": "claude_words_asked-dari",
    }
    choices = {name: stored(f"writing/{file}.json") for name, file in requests.items()}
    lexicon = {e.lemma: e for e in default_lexicon().entries}
    counts = {lemma: sum(c.values()) for lemma, c in choices["qwen"]["by_word"].items()}
    batch = stored("reading/qwen3.6-35b-a3b_batch.json")
    return {
        "readingSingle": [
            reading("qwen3.6-35b-a3b", "Qwen 3.6 35B"),
            reading("phi3-mini", "Phi-3 Mini"),
        ],
        "readingBatch": [
            reading("claude-opus-5.6_batch", "Claude Opus 5.6"),
            reading("qwen3.6-35b-a3b_batch", "Qwen 3.6 35B"),
        ],
        "languages": languages(),
        "writing": {
            name: {k: c["total"].get(k, 0) for k in ("dari", "iranian", "both", "neither")}
            for name, c in choices.items()
        },
        "words": [
            {
                "dari": lemma,
                "iranian": lexicon[lemma].iranian_persian_equivalents[0],
                "english": lexicon[lemma].english_glosses[0],
                "cases": counts[lemma],
                "qwen": choices["qwen"]["by_word"][lemma].get("dari", 0),
                "claude": choices["claude"]["by_word"][lemma].get("dari", 0),
            }
            for lemma in sorted(counts, key=lambda lemma: (-counts[lemma], lemma))
        ],
        "markers": stored("writing/marker_words.json"),
        "tokens": stored("tokens/qwen3.6-35b-a3b.json"),
        "tokensPerCorrect": {
            language: round(
                sum(batch["tokens_in_out"][language])
                / sum(answers[q] == a for q, a in batch["key"].items())
            )
            for language, answers in batch["replies"].items()
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without writing")
    check = parser.parse_args().check
    files = {
        "tasks.json": tasks(),
        "runs.json": [run(run_id, label) for run_id, label in RUNS.items()],
        "lexicon.json": lexicon(),
        "findings.json": findings(),
    }
    stale = []
    for name, value in files.items():
        text = json.dumps(value, ensure_ascii=False, indent=1) + "\n"
        path = TARGET / name
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        print(f"out of date: {', '.join(stale)}; run scripts/export_site_data.py", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
