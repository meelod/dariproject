# DariKit and DariAccess

Two open-source Python projects that ask one question: do people get comparable help from AI systems whatever language they write in?

**Website: [meelodwaheed.com/dariproject](https://meelodwaheed.com/dariproject/)**, including the [early findings](https://meelodwaheed.com/dariproject/findings/) and [all pilot results](https://meelodwaheed.com/dariproject/all-results/).

- **[DariKit](packages/darikit/README.md)** processes Afghan Dari text: normalization, tokenization, and a lexicon that records where each entry came from.
- **[DariAccess](packages/dariaccess/README.md)** gives a language model the same practical task in English, Afghan Dari, Iranian Persian and Romanized Dari, and compares the outcomes task by task.

> **Status: working software and small exploratory tests.** The vocabulary and all 20 pilot tasks are drafts that no Dari speaker has checked, so pilot scores are not evidence about Dari or about any model.

**Early results.** Separate tests use professionally translated text instead of our drafts. They are exploratory, cover three models and have not been reviewed by a Dari speaker.

- **Reading:** the gap between English and Dari ranged from about 1 to 35 points, depending on the model and set-up.
- **Writing:** asked for Afghan Dari, Qwen 3.6 35B chose the Iranian Persian word in 221 of 239 cases. Claude Opus 5.6 chose the Dari word in 227.
- **Length:** the same sentences took 1.49 times as many tokens in Dari as in English with Qwen's tokenizer.

Methods, tables and limits are in [section 10 of the literature review](research/literature_review.md).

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
| `website/` | The project website (Next.js, static) |
| `research/` | [Literature review](research/literature_review.md), [analysis plan](research/statistical_analysis_plan.md), [limitations](research/limitations.md), licensing |
| [PROJECT_PLAN.md](PROJECT_PLAN.md), [TODO.md](TODO.md), [DECISIONS.md](DECISIONS.md) | What is next, and why things are the way they are |

## Real data and fixtures

| Material | What it is |
| --- | --- |
| Lexicon, expressions, pilot tasks | Drafts, marked `unverified` |
| Runs named `mock-*` | Random answers from a fake model |
| Runs named `ollama-*` | Real model answers to unvalidated tasks: a pipeline test only |
| Human reviews | None yet |

## Website

The site reads its data from this repository. After changing tasks, vocabulary or published runs, refresh it:

```bash
uv run python scripts/export_site_data.py
```

Preview it at `localhost:4310` (needs Node 20.9 or newer):

```bash
npm --prefix website install
```

```bash
npm --prefix website run dev
```

Pushing to `main` publishes it.

## Development

```bash
make check
```

This runs lint, type checks, tests and data validation. Everything works without API keys, a GPU or a network connection once dependencies are installed.

Dari speakers can help without writing code: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Code is under [Apache-2.0](LICENSE). The original data and documentation are under [CC BY 4.0](LICENSES/CC-BY-4.0.txt): use them freely, with credit. See [DATA_LICENSES.md](DATA_LICENSES.md) for third-party material.
