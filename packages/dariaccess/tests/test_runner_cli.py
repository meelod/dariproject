from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from dariaccess import analysis, runner
from dariaccess.cli import app
from dariaccess.config import ConfigError, load_config
from dariaccess.dataset import load_items, write_checksum
from dariaccess.providers import GenerationResult, MockProvider, ModelInfo, ProviderError
from dariaccess.schema import Condition
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[3]
PILOT = REPO / "datasets/benchmark/pilot_v0.1.0.jsonl"
cli = CliRunner()


@pytest.fixture(autouse=True)
def quick_bootstrap(monkeypatch):
    """Interval accuracy is tested in test_stats; here only the plumbing matters."""
    monkeypatch.setattr(analysis, "BOOTSTRAP_RESAMPLES", 200)


def write_config(tmp_path: Path, extra: str = "", accuracy: float = 0.7) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(
        f"""
name: t
dataset: {json.dumps(str(PILOT))}
output_dir: results
model: {{provider: mock, model: mock, options: {{accuracy: {accuracy}}}}}
{extra}
""",
        encoding="utf-8",
    )
    return path


def execute(tmp_path: Path, extra: str = "", provider=None, accuracy: float = 0.7) -> Path:
    config = load_config(write_config(tmp_path, extra))
    items = load_items(config.dataset)
    return runner.execute(
        config, items, provider or MockProvider(items, accuracy), sleep=lambda _: None
    )


ALL = "interventions: [baseline, explicit_language, lexicon_assisted]\nlimits: {max_requests: 240}"


def test_plan_covers_design_and_is_seeded(tmp_path):
    config = load_config(write_config(tmp_path, ALL))
    items = load_items(PILOT)
    calls = runner.plan(config, items)
    # 80 baseline + 80 explicit + 40 lexicon (the two Dari conditions only)
    assert len(calls) == 200
    keys = [(c.item.item_id, c.intervention) for c in calls]
    assert len(set(keys)) == 200
    assert keys == [(c.item.item_id, c.intervention) for c in runner.plan(config, items)]
    config.sampling.seed = 1
    assert keys != [(c.item.item_id, c.intervention) for c in runner.plan(config, items)]


def test_plan_filters_and_rejects_unknown_tasks(tmp_path):
    items = load_items(PILOT)
    config = load_config(write_config(tmp_path, "task_ids: [DA_MAT_0001]\nconditions: [prs_Arab]"))
    assert [c.item.item_id for c in runner.plan(config, items)] == ["DA_MAT_0001:prs_Arab"]
    config.task_ids = ["DA_NOPE_1"]
    with pytest.raises(ConfigError, match="unknown task_ids"):
        runner.plan(config, items)


def test_limits_stop_the_run_before_any_call(tmp_path):
    class Untouchable:
        name = "x"

        def describe(self):
            raise AssertionError("must not be contacted")

    with pytest.raises(runner.RunError, match="max_requests is 5"):
        execute(tmp_path, "limits: {max_requests: 5}", Untouchable())
    prices = "pricing: {input_per_mtok_usd: 1, output_per_mtok_usd: 1, source: test}"
    with pytest.raises(runner.RunError, match="nothing was sent"):
        execute(tmp_path, prices, Untouchable())
    assert not (tmp_path / "results").exists()


def test_cost_bound_exceeds_actual_cost(tmp_path):
    extra = (
        "pricing: {input_per_mtok_usd: 2, output_per_mtok_usd: 4, source: test}\n"
        "limits: {max_cost_usd: 10}"
    )
    run_dir = execute(tmp_path, extra)
    responses = runner.load_responses(run_dir)
    actual = sum(r.cost_usd for r in responses)
    expected = sum(r.input_tokens * 2 + r.output_tokens * 4 for r in responses) / 1e6
    assert actual == pytest.approx(expected)
    assert actual < runner.load_manifest(run_dir)["estimate"]["max_cost_usd"]


class Flaky:
    """Fails a set number of times per item, then answers."""

    name = "flaky"

    def __init__(self, failures: int, retryable: bool = True) -> None:
        self.failures, self.retryable, self.seen = failures, retryable, {}

    def describe(self):
        return ModelInfo()

    def generate(self, request):
        count = self.seen[request.item_id] = self.seen.get(request.item_id, 0) + 1
        if count <= self.failures:
            raise ProviderError("down", retryable=self.retryable)
        return GenerationResult("24")


ONE = "task_ids: [DA_MAT_0001]\nlimits: {max_retries: 2}"


@pytest.mark.parametrize(
    ("failures", "retryable", "retries", "error"),
    [(0, True, 0, None), (2, True, 2, None), (3, True, 2, "down"), (1, False, 0, "down")],
)
def test_retries(tmp_path, failures, retryable, retries, error):
    run_dir = execute(tmp_path, ONE, Flaky(failures, retryable))
    for record in runner.load_responses(run_dir):
        assert (record.retry_count, record.error) == (retries, error)


def test_failed_calls_are_reported_not_hidden(tmp_path):
    run_dir = execute(tmp_path, ONE, Flaky(9))
    scores = analysis.evaluate(run_dir)
    assert {s.status for s in scores} == {"error"}
    h1 = analysis.planned_comparisons(scores)[0]
    assert h1.main.n_pairs == 0
    assert h1.sensitivity.n_pairs == 1


def test_perfect_and_hopeless_models(tmp_path):
    # 18 of 20 tasks are automatically gradable; two wait for a human.
    for accuracy, correct in ((1.0, 18), (0.0, 0)):
        run_dir = execute(tmp_path, accuracy=accuracy)
        groups = analysis.summarize(analysis.evaluate(run_dir), runner.load_responses(run_dir))
        assert [(g.n_correct, g.n_pending_human) for g in groups] == [(correct, 2)] * 4


def test_report_warns_and_matches_scores(tmp_path):
    run_dir = execute(tmp_path, ALL)
    text = analysis.render_report(run_dir)
    assert "FIXTURE DATA" in text
    assert "NOT A RESEARCH RESULT" in text
    assert "INCOMPLETE" not in text
    scores = analysis.load_scores(run_dir)
    right = sum(
        bool(s.correct)
        for s in scores
        if s.condition is Condition.DARI and s.intervention == "baseline"
    )
    assert f"| baseline | prs_Arab | {right} / 18 |" in text
    assert [c.label[:2] for c in analysis.planned_comparisons(scores)] == [
        "H1", "S1", "S2", "S3", "S4",
    ]  # fmt: skip


def test_holm_leaves_h1_uncorrected(tmp_path):
    comparisons = analysis.planned_comparisons(analysis.evaluate(execute(tmp_path, ALL)))
    assert comparisons[0].holm_p is None
    assert all(c.holm_p >= c.main.mcnemar_p for c in comparisons[1:])


def test_manifest_does_not_leak_local_folders(tmp_path):
    run_dir = execute(tmp_path)
    assert str(tmp_path) not in (run_dir / "manifest.json").read_text(encoding="utf-8")
    recorded = runner.load_manifest(run_dir)["config"]["dataset"]
    assert (run_dir / recorded).resolve() == PILOT


def test_interrupted_run_is_flagged(tmp_path):
    run_dir = execute(tmp_path)
    path = run_dir / "responses.jsonl"
    path.write_text("\n".join(path.read_text().splitlines()[:10]) + "\n")
    assert "INCOMPLETE RUN.** 10 of 80" in analysis.render_report(run_dir)


def test_overhead_is_relative_to_english(tmp_path):
    overhead = analysis.tokenization_overhead(runner.load_responses(execute(tmp_path)))
    assert overhead[Condition.ENGLISH] == dict.fromkeys(overhead[Condition.ENGLISH], 1.0)
    # Arabic-script letters take two bytes each in UTF-8.
    assert overhead[Condition.DARI]["prompt_bytes"] > overhead[Condition.DARI]["prompt_chars"]


def test_changed_dataset_blocks_rescoring(tmp_path):
    data = tmp_path / "d.jsonl"
    data.write_text(PILOT.read_text(encoding="utf-8"), encoding="utf-8")
    config = write_config(tmp_path)
    config.write_text(config.read_text().replace(json.dumps(str(PILOT)), "d.jsonl"))
    settings = load_config(config)
    items = load_items(data)
    run_dir = runner.execute(settings, items, MockProvider(items))
    data.write_text(data.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(runner.RunError, match="has changed since this run"):
        analysis.evaluate(run_dir)


# --- command line -----------------------------------------------------------


def invoke(*args: object, code: int = 0) -> str:
    result = cli.invoke(app, [str(a) for a in args], env={"COLUMNS": "200"})
    assert result.exit_code == code, result.output
    return result.output


def test_cli_end_to_end(tmp_path):
    config = write_config(tmp_path, ALL)
    assert "Requests: 200" in invoke("estimate-cost", "-c", config)
    assert "Requests: 200" in invoke("run", "-c", config, "--dry-run")
    assert not (tmp_path / "results").exists()

    ids = []
    for _ in range(2):
        ids.append(invoke("run", "-c", config).split("Run id: ")[1].split()[0])
    results = ["--results-dir", tmp_path / "results"]
    assert (tmp_path / "results" / ids[0] / "report.md").is_file()
    assert "20 await" in invoke("evaluate", "--run-id", ids[0], *results)
    assert "report.md" in invoke("report", "--run-id", ids[0], *results)
    assert "FIXTURE DATA" in invoke("analyze", "--run-id", ids[0], *results)
    assert ids[1] in invoke("compare", *ids, *results)
    target = tmp_path / "out.csv"
    assert "Wrote 200 rows" in invoke("export", "--run-id", ids[0], "-o", target, *results)
    with target.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 200
    assert {"response_text", "correct", "score_status"} <= rows[0].keys()


def test_cli_errors_are_readable(tmp_path):
    assert "config not found" in invoke("run", "-c", tmp_path / "x.yaml", code=1)
    assert "no run 'x'" in invoke("report", "--run-id", "x", "--results-dir", tmp_path, code=1)
    assert "at least two" in invoke("compare", "x", "--results-dir", tmp_path, code=1)
    assert "cannot reach" in invoke("list-models", "--base-url", "http://127.0.0.1:9", code=1)


def test_cli_validate_data(tmp_path):
    assert "80 items, 20 tasks, 0 errors" in invoke("validate-data", PILOT)
    broken = tmp_path / "broken.jsonl"
    lines = PILOT.read_text(encoding="utf-8").splitlines()
    broken.write_text("\n".join(lines[1:]) + "\n", encoding="utf-8")
    assert "eng_Latn is missing" in invoke("validate-data", broken, "--write-checksum", code=1)
    assert not broken.with_name("broken.jsonl.sha256").exists()
    broken.write_text("\n".join(lines) + "\n", encoding="utf-8")
    invoke("validate-data", broken, "--write-checksum")
    assert broken.with_name("broken.jsonl.sha256").exists()


def test_cli_run_refuses_invalid_dataset(tmp_path):
    broken = tmp_path / "broken.jsonl"
    lines = PILOT.read_text(encoding="utf-8").splitlines()
    broken.write_text("\n".join(lines[1:]) + "\n", encoding="utf-8")
    write_checksum(broken)
    config = write_config(tmp_path)
    config.write_text(config.read_text().replace(json.dumps(str(PILOT)), "broken.jsonl"))
    assert "dataset errors" in invoke("run", "-c", config, code=1)


def test_cli_review_round_trip(tmp_path):
    from dariaccess.review import content_hash

    page = tmp_path / "r1.html"
    args = ("--reviewer", "r1", "--condition", "prs_Arab", "-o", page)
    assert "Wrote 20 items" in invoke("review-export", PILOT, *args)
    assert "drafted by an AI system" in page.read_text(encoding="utf-8")

    item = next(i for i in load_items(PILOT) if i.condition is Condition.DARI)
    files = []
    for reviewer, decision in (("r1", "approve"), ("r2", "reject")):
        entry = {
            "reviewer_id": reviewer,
            "item_id": item.item_id,
            "content_hash": content_hash(item),
            "decision": decision,
        }
        body = {
            "format": "dariaccess-review/1",
            "packet_id": "p",
            "reviewer_id": reviewer,
            "consent": True,
            "reviews": [entry],
        }
        files.append(tmp_path / f"{reviewer}.json")
        files[-1].write_text(json.dumps(body))
    before = PILOT.read_bytes()
    assert f"Needs adjudication: {item.item_id}" in invoke("review-import", PILOT, *files)
    assert PILOT.read_bytes() == before
