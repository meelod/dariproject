# DariKit and DariAccess

Two source-available Python projects that ask one question: do people get comparable help from AI systems whatever language they write in?

- **[DariKit](packages/darikit/README.md)** processes Afghan Dari text: normalization, tokenization, and a lexicon that records where each entry came from.
- **[DariAccess](packages/dariaccess/README.md)** gives a language model the same practical task in English, Afghan Dari, Iranian Persian and Romanized Dari, and compares the outcomes task by task.

> **Status: working software, no research results.** The vocabulary and all 20 pilot tasks were drafted by an AI model. No Dari speaker has checked them. Nothing here is evidence about Dari, or about how well any model handles it.

## Quick start

You need [uv](https://docs.astral.sh/uv/). It fetches a suitable Python if you do not have 3.11 or newer.

```bash
uv sync --all-packages
```

```bash
uv run darikit lookup پوهنتون
```

Run the whole pipeline with a fake model, offline:

```bash
uv run dariaccess run --config experiments/configs/mock.yaml
```

To use a real local model, see [Run a local model](packages/dariaccess/README.md#run-a-local-model).

## Layout

| Path | Contents |
| --- | --- |
| `packages/darikit`, `packages/dariaccess` | The two packages, each with its own tests and README |
| `datasets/` | Pilot tasks, rubrics and checksums ([dataset card](datasets/DATASET_CARD.md)) |
| `experiments/` | Run configurations, outputs and the [smoke test note](experiments/SMOKE_TEST.md) |
| `research/` | [Literature review](research/literature_review.md), [analysis plan](research/statistical_analysis_plan.md), [limitations](research/limitations.md), licensing |
| [PROJECT_PLAN.md](PROJECT_PLAN.md), [TODO.md](TODO.md), [DECISIONS.md](DECISIONS.md) | What is next, and why things are the way they are |

## Real data and fixtures

| Material | What it is |
| --- | --- |
| Lexicon, expressions, pilot tasks | AI-drafted, marked `unverified` |
| Runs named `mock-*` | Random answers from a fake model |
| Runs named `ollama-*` | Real model answers to unvalidated tasks: a pipeline test only |
| Human reviews | None yet |

## Development

```bash
make check
```

This runs lint, type checks, tests and data validation. Everything works without API keys, a GPU or a network connection once dependencies are installed.

Dari speakers can help without writing code: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

**No AI training.** Original code, data and documentation are under the [MIT Non-AI License](LICENSE). You may use, change and share them, but not train or fine-tune models on them. Evaluating a model on the benchmark, and asking an AI assistant to read or review the repository, are allowed. Because of this restriction it is not open source under the usual definition. See [DATA_LICENSES.md](DATA_LICENSES.md) for third-party material.
