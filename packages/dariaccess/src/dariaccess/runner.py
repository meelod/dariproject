"""Planning, cost estimation and execution of an experiment."""

from __future__ import annotations

import json
import os
import platform
import random
import subprocess
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import regex

from dariaccess.config import ConfigError, RunConfig
from dariaccess.dataset import sha256_file
from dariaccess.prompts import Intervention, Prompt, applies, build_prompt
from dariaccess.providers import GenerationRequest, ModelInfo, Provider, ProviderError
from dariaccess.schema import BenchmarkItem, ResponseRecord

_TEMPLATE_ALLOWANCE = 64


class RunError(Exception):
    """A run could not be planned, executed or read."""


@dataclass(frozen=True)
class PlannedCall:
    item: BenchmarkItem
    intervention: Intervention
    prompt: Prompt


@dataclass(frozen=True)
class Estimate:
    requests: int
    input_tokens: int
    max_output_tokens: int
    max_cost_usd: float | None


def plan(config: RunConfig, items: Sequence[BenchmarkItem]) -> list[PlannedCall]:
    """All calls, in a seeded random order so time effects don't track language."""
    if config.task_ids is not None:
        unknown = set(config.task_ids) - {item.task_id for item in items}
        if unknown:
            raise ConfigError(f"unknown task_ids: {', '.join(sorted(unknown))}")
    chosen = [
        item
        for item in items
        if item.condition in config.conditions
        and (config.task_ids is None or item.task_id in config.task_ids)
    ]
    calls = [
        PlannedCall(item, intervention, build_prompt(item, intervention))
        for intervention in config.interventions
        for item in chosen
        if applies(intervention, item.condition)
    ]
    if not calls:
        raise ConfigError("the configuration selects no items")
    random.Random(config.sampling.seed).shuffle(calls)
    return calls


def estimate(config: RunConfig, calls: Sequence[PlannedCall]) -> Estimate:
    """An upper bound, not a forecast: one token per UTF-8 byte, full-length output.

    The per-call allowance covers the chat template a server wraps around a prompt.
    """
    input_tokens = sum(
        len((c.prompt.system + c.prompt.user).encode()) + _TEMPLATE_ALLOWANCE for c in calls
    )
    output_tokens = len(calls) * config.sampling.max_tokens
    attempts = 1 + config.limits.max_retries
    cost = None
    if config.pricing is not None:
        cost = attempts * _cost(config, input_tokens, output_tokens)
    return Estimate(len(calls), input_tokens, output_tokens, cost)


def _cost(config: RunConfig, input_tokens: int, output_tokens: int) -> float:
    assert config.pricing is not None
    return (
        input_tokens * config.pricing.input_per_mtok_usd
        + output_tokens * config.pricing.output_per_mtok_usd
    ) / 1_000_000


def check_limits(config: RunConfig, bound: Estimate) -> None:
    limits = config.limits
    if bound.requests > limits.max_requests:
        raise RunError(
            f"{bound.requests} requests planned but limits.max_requests is {limits.max_requests}"
        )
    if bound.max_cost_usd is not None and bound.max_cost_usd > limits.max_cost_usd:
        raise RunError(
            f"worst-case cost ${bound.max_cost_usd:.4f} exceeds limits.max_cost_usd "
            f"${limits.max_cost_usd:.4f}; nothing was sent"
        )


def _git_commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip()


def execute(
    config: RunConfig,
    items: Sequence[BenchmarkItem],
    provider: Provider,
    *,
    on_progress: Callable[[int, int], None] | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> Path:
    """Run every planned call, writing each response as it arrives."""
    calls = plan(config, items)
    bound = estimate(config, calls)
    check_limits(config, bound)
    info = provider.describe()

    started = datetime.now(UTC)
    run_id = f"{config.name}-{started:%Y%m%dT%H%M%S%fZ}"
    run_dir = config.output_dir / run_id
    run_dir.mkdir(parents=True)
    # Relative paths keep records portable and free of the user's folder names.
    recorded = config.model_dump(mode="json")
    for key in ("dataset", "output_dir"):
        recorded[key] = Path(os.path.relpath(recorded[key], run_dir)).as_posix()
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "started_at": started.isoformat(),
        "completed_at": None,
        "planned_requests": len(calls),
        "config": recorded,
        "dataset_sha256": sha256_file(config.dataset),
        "items_without_human_validation": sum(not c.item.human_validated for c in calls),
        "model_info": asdict(info),
        "estimate": asdict(bound),
        "software": {
            "dariaccess": version("dariaccess"),
            "darikit": version("darikit"),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "git_commit": _git_commit(),
        },
    }
    _write_json(run_dir / "manifest.json", manifest)
    with (run_dir / "responses.jsonl").open("w", encoding="utf-8") as sink:
        for index, call in enumerate(calls, 1):
            record = _call_model(config, provider, info, run_id, call, sleep)
            sink.write(record.model_dump_json() + "\n")
            sink.flush()
            if on_progress:
                on_progress(index, len(calls))
    manifest["completed_at"] = datetime.now(UTC).isoformat()
    _write_json(run_dir / "manifest.json", manifest)
    return run_dir


def _call_model(
    config: RunConfig,
    provider: Provider,
    info: ModelInfo,
    run_id: str,
    call: PlannedCall,
    sleep: Callable[[float], None],
) -> ResponseRecord:
    sampling = config.sampling
    prompt = call.prompt
    request = GenerationRequest(
        item_id=call.item.item_id,
        system=prompt.system,
        user=prompt.user,
        temperature=sampling.temperature,
        top_p=sampling.top_p,
        max_tokens=sampling.max_tokens,
        seed=sampling.seed,
    )
    result = None
    error: str | None = None
    latency: float | None = None
    retries = 0
    while True:
        begin = time.perf_counter()
        try:
            result = provider.generate(request)
            latency = time.perf_counter() - begin
            error = None
            break
        except ProviderError as exc:
            error = str(exc)
            if not exc.retryable or retries >= config.limits.max_retries:
                break
            retries += 1
            sleep(2.0**retries)
    cost = None
    if (
        config.pricing is not None
        and result is not None
        and result.input_tokens is not None
        and result.output_tokens is not None
    ):
        cost = _cost(config, result.input_tokens, result.output_tokens)
    return ResponseRecord(
        run_id=run_id,
        item_id=call.item.item_id,
        task_id=call.item.task_id,
        condition=call.item.condition,
        intervention=call.intervention.value,
        domain=call.item.domain,
        difficulty=call.item.difficulty,
        provider=provider.name,
        model=config.model.model,
        model_version=info.version,
        quantization=info.quantization,
        backend=info.backend,
        system_prompt=prompt.system,
        user_prompt=prompt.user,
        parameters={
            "temperature": sampling.temperature,
            "top_p": sampling.top_p,
            "max_tokens": sampling.max_tokens,
            **config.model.options,
            "lexicon_terms": prompt.lexicon_terms,
        },
        seed=sampling.seed,
        timestamp=datetime.now(UTC).isoformat(),
        latency_s=latency,
        input_tokens=result.input_tokens if result else None,
        output_tokens=result.output_tokens if result else None,
        cost_usd=cost,
        finish_reason=result.finish_reason if result else None,
        error=error,
        retry_count=retries,
        response_text=result.text if result else "",
        prompt_chars=len(prompt.user),
        prompt_graphemes=len(regex.findall(r"\X", prompt.user)),
        prompt_bytes=len(prompt.user.encode()),
    )


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_jsonl(path: Path) -> Iterable[str]:
    if not path.is_file():
        raise RunError(f"missing file: {path}")
    return (line for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def load_manifest(run_dir: Path) -> dict[str, Any]:
    path = run_dir / "manifest.json"
    if not path.is_file():
        raise RunError(f"no run found at {run_dir}")
    manifest: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return manifest


def load_responses(run_dir: Path) -> list[ResponseRecord]:
    return [
        ResponseRecord.model_validate_json(line) for line in read_jsonl(run_dir / "responses.jsonl")
    ]
