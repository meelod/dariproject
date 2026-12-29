"""Command-line interface."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.progress import Progress
from rich.table import Table

from dariaccess import analysis, dataset, review, runner
from dariaccess.config import ConfigError, load_config
from dariaccess.metrics import summarize
from dariaccess.providers import OllamaProvider, OpenAICompatibleProvider, ProviderError
from dariaccess.providers import create_provider as build_provider
from dariaccess.schema import Condition

app = typer.Typer(
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
    help="Paired evaluation of LLM task success across four language conditions.",
)
out = Console()
err = Console(stderr=True)

RESULTS = Path("experiments/results")
ConfigOption = Annotated[Path, typer.Option("--config", "-c", help="Experiment YAML file.")]
RunOption = Annotated[str, typer.Option("--run-id", help="Run directory name.")]
ResultsOption = Annotated[Path, typer.Option("--results-dir", help="Where runs are stored.")]
DataArgument = Annotated[Path, typer.Argument(help="Benchmark JSONL file.")]


@contextmanager
def _friendly_errors() -> Iterator[None]:
    try:
        yield
    except (
        ConfigError,
        dataset.DatasetError,
        runner.RunError,
        ProviderError,
        review.ReviewImportError,
        ValueError,
        OSError,
    ) as exc:
        err.print(f"[red]Error:[/red] {exc}", highlight=False, soft_wrap=True)
        raise typer.Exit(1) from exc


def _run_dir(results_dir: Path, run_id: str) -> Path:
    path = results_dir / run_id
    if not (path / "manifest.json").is_file():
        known = sorted(p.parent.name for p in results_dir.glob("*/manifest.json"))
        hint = "\n  ".join(known[-10:]) if known else "none"
        raise runner.RunError(f"no run {run_id!r} in {results_dir}. Runs there:\n  {hint}")
    return path


@app.command("validate-data")
def validate_data(
    path: DataArgument,
    write_checksum: Annotated[
        bool, typer.Option(help="Record a new checksum if there are no errors.")
    ] = False,
) -> None:
    """Check schema, language pairing, split leakage and checksum."""
    with _friendly_errors():
        items = dataset.load_items(path)
        issues = dataset.check_items(items)
        if write_checksum and not any(i.level == "error" for i in issues):
            dataset.write_checksum(path)
        if checksum := dataset.check_checksum(path):
            issues.append(checksum)
    for issue in issues:
        colour = "red" if issue.level == "error" else "yellow"
        out.print(
            f"[{colour}]{issue.level}[/{colour}] {issue.where}: {issue.message}", soft_wrap=True
        )
    errors = sum(i.level == "error" for i in issues)
    tasks = len({i.task_id for i in items})
    out.print(f"{len(items)} items, {tasks} tasks, {errors} errors")
    if errors:
        raise typer.Exit(1)


@app.command("list-models")
def list_models(
    base_url: Annotated[
        str | None, typer.Option(help="OpenAI-compatible server; default is local Ollama.")
    ] = None,
) -> None:
    """List models already available locally. Nothing is downloaded."""
    with _friendly_errors():
        provider = OpenAICompatibleProvider("", base_url) if base_url else OllamaProvider("")
        for name in provider.list_models():
            out.print(name, highlight=False)


@app.command("estimate-cost")
def estimate_cost(config: ConfigOption) -> None:
    """Show the worst-case volume and cost without calling a model."""
    with _friendly_errors():
        settings = load_config(config)
        calls = runner.plan(settings, dataset.load_items(settings.dataset))
        bound = runner.estimate(settings, calls)
        _print_estimate(bound)
        runner.check_limits(settings, bound)


def _print_estimate(bound: runner.Estimate) -> None:
    cost = "no prices configured" if bound.max_cost_usd is None else f"${bound.max_cost_usd:.4f}"
    out.print(f"Requests: {bound.requests}")
    out.print(f"Input tokens, upper bound: {bound.input_tokens}")
    out.print(f"Output tokens, upper bound: {bound.max_output_tokens}")
    out.print(f"Cost, upper bound including retries: {cost}")


@app.command()
def run(
    config: ConfigOption,
    dry_run: Annotated[bool, typer.Option(help="Plan and estimate only.")] = False,
) -> None:
    """Run an experiment, score it and write a report."""
    with _friendly_errors():
        settings = load_config(config)
        items = dataset.load_items(settings.dataset)
        errors = [i for i in dataset.check_items(items) if i.level == "error"]
        if errors:
            raise dataset.DatasetError(
                f"{len(errors)} dataset errors; run `dariaccess validate-data {settings.dataset}`"
            )
        if dry_run:
            _print_estimate(runner.estimate(settings, runner.plan(settings, items)))
            return
        provider = build_provider(settings.model, items)
        with Progress(console=err) as progress:
            bar = progress.add_task("Calls", total=None)
            run_dir = runner.execute(
                settings,
                items,
                provider,
                on_progress=lambda done, total: progress.update(bar, completed=done, total=total),
            )
        analysis.evaluate(run_dir)
        (run_dir / "report.md").write_text(analysis.render_report(run_dir), encoding="utf-8")
    out.print(f"Run id: {run_dir.name}", highlight=False, soft_wrap=True)
    out.print(f"Report: {run_dir / 'report.md'}", highlight=False, soft_wrap=True)


@app.command()
def evaluate(run_id: RunOption, results_dir: ResultsOption = RESULTS) -> None:
    """Score a run again, for example after fixing the scorer."""
    with _friendly_errors():
        scores = analysis.evaluate(_run_dir(results_dir, run_id))
    pending = sum(s.status == "pending_human" for s in scores)
    out.print(f"Scored {len(scores)} responses; {pending} await human rating")


@app.command()
def report(run_id: RunOption, results_dir: ResultsOption = RESULTS) -> None:
    """Rebuild report.md from the stored run files."""
    with _friendly_errors():
        run_dir = _run_dir(results_dir, run_id)
        (run_dir / "report.md").write_text(analysis.render_report(run_dir), encoding="utf-8")
    out.print(str(run_dir / "report.md"), highlight=False, soft_wrap=True)


@app.command()
def analyze(run_id: RunOption, results_dir: ResultsOption = RESULTS) -> None:
    """Print a run's outcomes and planned comparisons."""
    with _friendly_errors():
        text = analysis.render_report(_run_dir(results_dir, run_id))
    out.print(Markdown(text))


@app.command()
def compare(
    run_ids: Annotated[list[str], typer.Argument(help="Two or more run ids.")],
    results_dir: ResultsOption = RESULTS,
) -> None:
    """Show baseline accuracy side by side. Descriptive only."""
    with _friendly_errors():
        if len(run_ids) < 2:
            raise ValueError("compare needs at least two run ids")
        checksums = set()
        table = Table("Run", "Model", *(c.value for c in Condition))
        for run_id in run_ids:
            run_dir = _run_dir(results_dir, run_id)
            manifest = runner.load_manifest(run_dir)
            checksums.add(manifest["dataset_sha256"])
            groups = summarize(analysis.load_scores(run_dir), runner.load_responses(run_dir))
            cells = {
                g.condition: f"{g.n_correct}/{g.n_scored + g.n_unparseable}"
                for g in groups
                if g.intervention == "baseline"
            }
            table.add_row(
                run_id,
                manifest["config"]["model"]["model"],
                *(cells.get(c, "–") for c in Condition),
            )
        if len(checksums) > 1:
            raise ValueError("these runs used different dataset versions and are not comparable")
    out.print(table)


@app.command()
def export(
    run_id: RunOption,
    output: Annotated[Path, typer.Option("--output", "-o", help="CSV file to write.")],
    results_dir: ResultsOption = RESULTS,
) -> None:
    """Write one CSV row per response."""
    with _friendly_errors():
        count = analysis.export_csv(_run_dir(results_dir, run_id), output)
    out.print(f"Wrote {count} rows to {output}", highlight=False, soft_wrap=True)


@app.command("review-export")
def review_export(
    path: DataArgument,
    output: Annotated[Path, typer.Option("--output", "-o", help="HTML file to write.")],
    reviewer: Annotated[str, typer.Option(help="Anonymous reviewer code, never a name.")],
    condition: Annotated[
        list[Condition] | None, typer.Option(help="Limit to these conditions.")
    ] = None,
    seed: Annotated[int, typer.Option(help="Order seed.")] = 0,
) -> None:
    """Create an offline review form to send to a Dari speaker."""
    with _friendly_errors():
        items = dataset.load_items(path)
        chosen = [i for i in items if condition is None or i.condition in condition]
        review.export_packet(chosen, output, reviewer, seed, sources=items)
    out.print(f"Wrote {len(chosen)} items to {output}", highlight=False, soft_wrap=True)


@app.command("review-import")
def review_import(
    path: DataArgument,
    reviews: Annotated[list[Path], typer.Argument(help="Returned review JSON files.")],
) -> None:
    """Check returned reviews and summarize agreement. Items are not changed."""
    with _friendly_errors():
        items = dataset.load_items(path)
        records = [r for file in reviews for r in review.import_reviews(file, items)]
        summary = review.summarize_reviews(records)
    out.print(f"Reviewers: {summary.n_reviewers}; items reviewed: {summary.n_items}")
    out.print(f"Items with two or more reviews: {summary.n_multiply_reviewed}")
    alpha = summary.krippendorff_alpha
    out.print(f"Krippendorff's alpha: {'undefined' if alpha is None else f'{alpha:.2f}'}")
    for item_id in summary.disputed:
        out.print(f"Needs adjudication: {item_id}", highlight=False)
