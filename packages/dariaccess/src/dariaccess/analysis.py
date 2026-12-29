"""The comparisons planned in research/statistical_analysis_plan.md, and the run report."""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dariaccess.dataset import load_items, sha256_file
from dariaccess.metrics import GroupSummary, summarize
from dariaccess.prompts import Intervention
from dariaccess.runner import RunError, load_manifest, load_responses, read_jsonl
from dariaccess.schema import Condition, ResponseRecord, ScoreRecord
from dariaccess.scoring import score
from dariaccess.stats import PairedResult, holm, intervention_comparison, paired_comparison

BOOTSTRAP_RESAMPLES = 10_000


@dataclass(frozen=True)
class Comparison:
    """One planned contrast; errors are dropped in ``main`` and wrong in ``sensitivity``."""

    label: str
    main: PairedResult
    sensitivity: PairedResult
    holm_p: float | None


def evaluate(run_dir: Path) -> list[ScoreRecord]:
    """Score a run against the exact dataset it used and store the verdicts."""
    manifest = load_manifest(run_dir)
    dataset = (run_dir / manifest["config"]["dataset"]).resolve()
    items = {item.item_id: item for item in load_items(dataset)}
    if sha256_file(dataset) != manifest["dataset_sha256"]:
        raise RunError(f"{dataset} has changed since this run; its scores would not be valid")
    scores = [score(items[r.item_id], r) for r in load_responses(run_dir)]
    (run_dir / "scores.jsonl").write_text(
        "".join(s.model_dump_json() + "\n" for s in scores), encoding="utf-8"
    )
    return scores


def load_scores(run_dir: Path) -> list[ScoreRecord]:
    if not (run_dir / "scores.jsonl").is_file():
        return evaluate(run_dir)
    return [ScoreRecord.model_validate_json(line) for line in read_jsonl(run_dir / "scores.jsonl")]


def planned_comparisons(scores: Sequence[ScoreRecord], *, seed: int = 0) -> list[Comparison]:
    """H1 and S1-S4, skipping contrasts the run did not collect."""
    baseline = Intervention.BASELINE.value
    resamples = BOOTSTRAP_RESAMPLES
    present = {(s.intervention, s.condition) for s in scores}
    pairs: list[tuple[str, PairedResult, PairedResult]] = []

    for name, a, b in (
        ("H1", Condition.ENGLISH, Condition.DARI),
        ("S1", Condition.ROMANIZED_DARI, Condition.DARI),
        ("S2", Condition.DARI, Condition.IRANIAN_PERSIAN),
    ):
        if {(baseline, a), (baseline, b)} <= present:
            main, strict = (
                paired_comparison(
                    scores, a, b, baseline, n_boot=resamples, seed=seed, errors_as_wrong=wrong
                )
                for wrong in (False, True)
            )
            pairs.append((f"{name}: {a.value} − {b.value}", main, strict))
    for name, arm in (
        ("S3", Intervention.EXPLICIT_LANGUAGE.value),
        ("S4", Intervention.LEXICON_ASSISTED.value),
    ):
        dari = Condition.DARI
        if {(arm, dari), (baseline, dari)} <= present:
            main, strict = (
                intervention_comparison(
                    scores, arm, baseline, dari, n_boot=resamples, seed=seed, errors_as_wrong=wrong
                )
                for wrong in (False, True)
            )
            pairs.append((f"{name}: {arm} − {baseline} ({dari.value})", main, strict))

    # The plan corrects the secondary family only; H1 stands alone.
    family = [
        i
        for i, (label, main, _) in enumerate(pairs)
        if not label.startswith("H1") and main.mcnemar_p is not None
    ]
    adjusted = dict(zip(family, holm([pairs[i][1].mcnemar_p or 0.0 for i in family]), strict=True))
    return [
        Comparison(label, main, strict, adjusted.get(i))
        for i, (label, main, strict) in enumerate(pairs)
    ]


def tokenization_overhead(responses: Sequence[ResponseRecord]) -> dict[Condition, dict[str, float]]:
    """Prompt size relative to English over tasks answered in both, baseline only."""
    base = [r for r in responses if r.intervention == Intervention.BASELINE.value]
    english = {r.task_id: r for r in base if r.condition is Condition.ENGLISH}
    fields = ("input_tokens", "prompt_chars", "prompt_graphemes", "prompt_bytes")
    result: dict[Condition, dict[str, float]] = {}
    for condition in Condition:
        rows = [r for r in base if r.condition is condition and r.task_id in english]
        ratios: dict[str, float] = {}
        for name in fields:
            both = [(getattr(r, name), getattr(english[r.task_id], name)) for r in rows]
            known = [(x, y) for x, y in both if x is not None and y is not None]
            total = sum(y for _, y in known)
            if total:
                ratios[name] = sum(x for x, _ in known) / total
        if ratios:
            result[condition] = ratios
    return result


def _fmt(value: float | None, pattern: str = "{:.2f}") -> str:
    return "n/a" if value is None else pattern.format(value)


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    return [
        "| " + " | ".join(header) + " |",
        "|" + " --- |" * len(header),
        *("| " + " | ".join(row) + " |" for row in rows),
        "",
    ]


def _warnings(manifest: dict[str, Any], responses: Sequence[ResponseRecord]) -> list[str]:
    notes: list[str] = []
    if manifest["config"]["model"]["provider"] == "mock":
        notes.append(
            "**FIXTURE DATA.** A mock provider produced these answers at random. "
            "They say nothing about any model or language."
        )
    unvalidated = manifest["items_without_human_validation"]
    if unvalidated:
        notes.append(
            f"**NOT A RESEARCH RESULT.** {unvalidated} of {manifest['planned_requests']} prompts "
            "come from items no human has validated. Differences may come from the drafting."
        )
    if manifest["completed_at"] is None or len(responses) < manifest["planned_requests"]:
        notes.append(
            f"**INCOMPLETE RUN.** {len(responses)} of {manifest['planned_requests']} responses."
        )
    truncated = sum(r.finish_reason == "length" for r in responses)
    if truncated:
        notes.append(f"{truncated} responses were cut off at the output token limit.")
    return notes


def render_report(run_dir: Path) -> str:
    """A Markdown report computed entirely from the files in the run directory."""
    manifest = load_manifest(run_dir)
    responses = load_responses(run_dir)
    scores = load_scores(run_dir)
    config, info = manifest["config"], manifest["model_info"]
    lines = [f"# Run {manifest['run_id']}", ""]
    for note in _warnings(manifest, responses):
        lines += [f"> {note}", ">"]
    lines[-1] = ""
    lines += _table(
        ["Setting", "Value"],
        [
            ["Model", f"{config['model']['provider']} / {config['model']['model']}"],
            ["Version", str(info["version"] or "unknown")],
            ["Quantization", str(info["quantization"] or "unknown")],
            ["Backend", str(info["backend"] or "unknown")],
            ["Sampling", "`" + json.dumps(config["sampling"]) + "`"],
            ["Dataset SHA-256", f"`{manifest['dataset_sha256']}`"],
            ["Git commit", str(manifest["software"]["git_commit"] or "not committed")],
            ["Started", manifest["started_at"]],
        ],
    )
    lines += ["## Outcomes by condition", ""]
    lines += _table(
        [
            "Intervention", "Condition", "Correct / gradable", "Accuracy", "Unparseable",
            "Errors", "Awaiting human", "Fact coverage", "Median latency (s)", "Cost / success",
        ],
        [_summary_row(s) for s in summarize(scores, responses)],
    )  # fmt: skip
    lines += [
        "Unparseable answers count as incorrect. Open-ended items are never scored "
        "automatically. Cost per success applies the existing cost-of-pass idea and is n/a "
        "without configured prices.",
        "",
        "## Planned paired comparisons",
        "",
    ]
    comparisons = planned_comparisons(scores)
    if comparisons:
        lines += _table(
            [
                "Contrast (A − B)", "Pairs", "Difference", "95% bootstrap CI", "Only A right",
                "Only B right", "Exact McNemar p", "Holm p", "Difference, errors as wrong",
            ],
            [_comparison_row(c) for c in comparisons],
        )  # fmt: skip
        lines += [
            f"Intervals use {BOOTSTRAP_RESAMPLES} resamples of tasks. The task is the unit of analysis. "
            "A two-sided p below 0.05 needs at least 6 "
            "discordant tasks, so a pilot of 20 tasks cannot support conclusions either way.",
            "",
        ]
    else:
        lines += ["This run collected none of the planned contrasts.", ""]

    overhead = tokenization_overhead(responses)
    if overhead:
        lines += ["## Prompt size relative to English (baseline)", ""]
        lines += _table(
            ["Condition", "Input tokens", "Characters", "Graphemes", "UTF-8 bytes"],
            [
                [
                    condition.value,
                    *(
                        _fmt(ratios.get(name), "{:.2f}×")
                        for name in (
                            "input_tokens", "prompt_chars", "prompt_graphemes", "prompt_bytes",
                        )
                    ),
                ]
                for condition, ratios in overhead.items()
            ],
        )  # fmt: skip
        if config["model"]["provider"] == "mock":
            lines += ["Mock token counts are whitespace-separated words, not tokens.", ""]
        lines += ["Token counts include the chat template added by the server.", ""]
    return "\n".join(lines)


def _summary_row(s: GroupSummary) -> list[str]:
    return [
        s.intervention,
        s.condition.value,
        f"{s.n_correct} / {s.n_scored + s.n_unparseable}",
        _fmt(s.accuracy),
        str(s.n_unparseable),
        str(s.n_error),
        str(s.n_pending_human),
        _fmt(s.mean_fact_coverage),
        _fmt(s.median_latency_s),
        _fmt(s.cost_per_success_usd, "${:.6f}"),
    ]


def _comparison_row(c: Comparison) -> list[str]:
    main = c.main
    interval = "n/a"
    if main.ci_low is not None and main.ci_high is not None:
        interval = f"[{main.ci_low:+.2f}, {main.ci_high:+.2f}]"
    return [
        c.label,
        str(main.n_pairs),
        _fmt(main.difference, "{:+.2f}"),
        interval,
        str(main.only_a_correct),
        str(main.only_b_correct),
        _fmt(main.mcnemar_p, "{:.3f}"),
        _fmt(c.holm_p, "{:.3f}"),
        _fmt(c.sensitivity.difference, "{:+.2f}"),
    ]


def export_csv(run_dir: Path, target: Path) -> int:
    """One row per response, joined with its score."""
    responses = load_responses(run_dir)
    scores = {(s.item_id, s.intervention): s for s in load_scores(run_dir)}
    rows = []
    for r in responses:
        s = scores[r.item_id, r.intervention]
        row = r.model_dump(mode="json")
        row["parameters"] = json.dumps(row["parameters"], ensure_ascii=False)
        row |= {
            "evaluation_type": s.evaluation_type.value,
            "score_status": s.status,
            "correct": s.correct,
            "fact_coverage": s.fact_coverage,
            "missing_facts": ";".join(s.missing_facts),
            "parsed_answer": s.parsed_answer,
        }
        rows.append(row)
    if not rows:
        raise RunError("the run has no responses to export")
    with target.open("w", encoding="utf-8", newline="") as sink:
        writer = csv.DictWriter(sink, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)
