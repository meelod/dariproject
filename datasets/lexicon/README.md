# Lexicon data

The files are kept inside the package so that they ship with it. There is no second copy here:

- [`lexicon.jsonl`](../../packages/darikit/src/darikit/data/lexicon.jsonl): 100 entries
- [`expressions.jsonl`](../../packages/darikit/src/darikit/data/expressions.jsonl): 12 expressions

The schema is defined in [`lexicon.py`](../../packages/darikit/src/darikit/lexicon.py). Check the files with `uv run darikit validate-lexicon`.

## Status

Every record was drafted by an AI model (Claude) on 2026-12-29 and is `unverified`. Examples, usage register and regional notes are empty because nobody has supplied them.

`marks_dari` and `iranian_markers` say which words count as evidence in `detect_variety`. They are the drafter's judgement and need review like everything else.

## Corroboration

44 of the 100 lemmas also appear in at least one of two public lists:

| List | Revision | License |
| --- | --- | --- |
| [AAII dialect markers](https://github.com/FraidoonOmarzai/Dari-Pashto-LLM-v0.1) | `2cf6344` | Apache-2.0 (repository code) |
| [DariBERT vocabulary](https://huggingface.co/hahang/DariBERT) | `bae1b4f` | Apache-2.0 |

`corroborate.py` computes this and stores the matching gloss and equivalent. **A match is not validation.** It shows only that someone else listed the same spelling. The DariBERT list contains visible spelling errors, and AI drafting may have drawn on similar sources. None of the 12 expressions was checked this way.
