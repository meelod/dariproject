# DariAccess

DariAccess gives a language model the same task in four language conditions and compares the outcomes task by task.

| Condition | Meaning |
| --- | --- |
| `eng_Latn` | English |
| `prs_Arab` | Afghan Dari |
| `pes_Arab` | Iranian Persian |
| `prs_Latn` | Romanized Afghan Dari |

> **The pilot tasks are AI-drafted and unvalidated.** Results from them test the pipeline. Do not quote them as findings about a language or a model.

## Run an experiment

From the repository root, after `uv sync --all-packages`:

```bash
uv run dariaccess validate-data datasets/benchmark/pilot_v0.1.0.jsonl
```

```bash
uv run dariaccess estimate-cost --config experiments/configs/mock.yaml
```

```bash
uv run dariaccess run --config experiments/configs/mock.yaml
```

`run` prints a run id and writes `manifest.json`, `responses.jsonl`, `scores.jsonl` and `report.md` under `experiments/results/`. The mock model answers at random with the same success rate in every condition, so any gap in a mock report is noise.

Other commands: `evaluate`, `report`, `analyze`, `compare`, `export`, `list-models`. Each has `--help`.

## Run a local model

**Ollama.** See what is installed (nothing is downloaded for you), then set `model.model` in a copy of `experiments/configs/ollama_smoke.yaml`:

```bash
uv run dariaccess list-models
```

**llama.cpp, MLX and other OpenAI-compatible servers.** Start the server yourself, then use this `model` section. This adapter is tested against simulated responses only, not yet against a live server.

```yaml
model:
  provider: openai_compatible
  model: the-name-your-server-reports
  base_url: http://localhost:8080/v1
```

A server that is not on this machine is refused unless the config sets `allow_external: true` and gives prices. The run stops before the first request if its worst-case cost exceeds `limits.max_cost_usd`, which is 0 by default.

## Interventions

| Name | What changes |
| --- | --- |
| `baseline` | Nothing: the task alone |
| `explicit_language` | A system prompt names the language variety. Applied in all four conditions |
| `lexicon_assisted` | A system prompt lists matching DariKit vocabulary. Dari conditions only |

## Scoring

- Multiple choice, numbers, exact values, JSON and required facts are scored by rules.
- An answer that cannot be read without guessing is `unparseable`. It counts as wrong and is reported separately.
- Open-ended answers wait for human raters. No language model grades anything.
- Required facts match listed wordings, so an unlisted paraphrase is missed and a negated fact can be accepted. Read the answers before trusting a score.

Comparisons pair the same task across conditions, with bootstrap intervals over tasks and an exact McNemar test. See the [analysis plan](../../research/statistical_analysis_plan.md).

## Get tasks reviewed

Create a form for a reviewer. It is one HTML file that works offline:

```bash
uv run dariaccess review-export datasets/benchmark/pilot_v0.1.0.jsonl --condition prs_Arab --reviewer r1 --output review_r1.html
```

The reviewer opens it in a browser and sends back the file it saves. Check the returned files and list disagreements:

```bash
uv run dariaccess review-import datasets/benchmark/pilot_v0.1.0.jsonl review_r1.json review_r2.json
```

Importing never edits a task. A person applies the corrections and records the reviewer ids. Reviews of a task that has since changed are refused.

## Not built yet

Adapters for the Anthropic, Gemini and Transformers libraries, import of human ratings of model answers, resuming an interrupted run, and the economic simulation.
