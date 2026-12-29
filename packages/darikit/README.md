# DariKit

A small Python library for Afghan Dari text: normalization and tokenization that keep track of source offsets, plus a lexicon that records where each entry came from.

> **No Dari speaker has checked the language data yet.** All 100 lexicon entries and 12 expressions were drafted by an AI model and are marked `unverified`. Use them to build and test software, not as a reference for Dari.

## Install

DariKit is not on PyPI. From the repository root, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync --all-packages
```

It needs Python 3.11 or newer, and depends only on Pydantic and Typer.

## Use

```python
from darikit import (
    build_context,
    detect_variety,
    lookup,
    normalize,
    suggest_adaptations,
    tokenize,
    transliterate,
)

result = normalize("كـــتاب", return_metadata=True)
result.text  # 'کتاب'
[t.rule for t in result.transformations]  # ['tatweel', 'arabic_kaf']
result.original_span(0, 4)  # (0, 7)

[t.text for t in tokenize("نمره ۱۲٫۵ گرفتم.")]
# ['نمره', '۱۲٫۵', 'گرفتم', '.']

lookup("پوهنتون")[0].entry.english_glosses  # ('university',)
detect_variety("من به پوهنتون می‌روم.").classification  # 'insufficient_evidence'
[c.text for c in transliterate("pohantoon").words[0].candidates][:3]
# ['پوهنتون', 'پوهنطون', 'پوهانتون']

[(s.original, s.replacements) for s in suggest_adaptations("دانشجو به بیمارستان رفت")]
# [('دانشجو', ('محصل',)), ('بیمارستان', ('شفاخانه',))]

print(build_context("Where is the university hospital?").text)
# Afghan Dari vocabulary notes:
# - پوهنتون: university (Iranian Persian: دانشگاه)
# - شفاخانه: hospital (Iranian Persian: بیمارستان)
```

On the command line:

```console
$ darikit lookup پوهنتون
پوهنتون  [prs_000001]  noun, education
  English: university
  Iranian Persian: دانشگاه
  Romanized: pohantoon, pohanton
  Status: unverified

$ darikit detect "پوهنتون نزدیک شفاخانه است"
prs
  prs: پوهنتون [prs_000001, unverified]
  prs: شفاخانه [prs_000044, unverified]
```

The commands are `normalize`, `tokenize`, `lookup`, `explain`, `transliterate`, `detect` and `validate-lexicon`. All but the last accept `--json`, and all that take text accept `-` for standard input. `lookup` and `explain` exit with 1 when nothing is recorded; invalid input exits with 2.

## What each part does

| Function | Behaviour | Limits |
| --- | --- | --- |
| `normalize` | `conservative` (default) repairs encoding only. `aggressive` also removes vowel marks and unifies digits, and is meant for matching. | Only NFC composition is reversible. The result keeps the original text and spans. |
| `tokenize`, `sentences` | Exact source spans. URLs, emails, decimals and `می‌روم` stay whole. | File names split at the dot. There is no abbreviation list and no verb joining. |
| `lookup`, `search`, `get_*` | Exact, normalized, stem and opt-in fuzzy matching. | An ending is recognised only when a zero-width non-joiner sets it off. |
| `detect_variety` | Returns the marker words found. Abstains below two distinct markers. | Not evaluated on labelled data, so `confidence` is always `None`. |
| `transliterate` | Several candidates per word, lexicon first and then rules. | Short vowels missing from the source stay missing. English words are not recognised. |
| `suggest_adaptations` | Lists possible word changes and never edits the text. Skips quoted passages. | Names are not detected. Words with several recorded senses are withheld by default. |
| `explain` | Recorded expressions and words found in a text. | An empty result means "not recorded". |
| `build_context` | Vocabulary notes for an LLM prompt, by word matching. | Whole-word English matches ignore context. |

`detect_variety` describes wording, not people. Dari and Iranian Persian share most of their vocabulary, and a writer in Afghanistan may choose a word marked here as Iranian. Do not use the result to infer nationality, ethnicity or residence.

## Why another tokenizer

[Hazm](https://github.com/roshan-research/hazm) is a mature toolkit for Persian and does far more than DariKit. With default settings, version 0.12.1 split `۱۲٫۵`, email addresses and URLs into pieces, rewrote `آمده بودند` as `آمده_بودند`, and its normalizer changed the Pashto word `پښتو` to `پستو`. Dari text often contains Pashto names, and DariKit needs exact offsets, so it has its own small tokenizer. To see the comparison:

```bash
uv run --with hazm python scripts/compare_tokenizers.py
```

These are selected cases, not an accuracy benchmark.

## Language codes

DariKit uses ISO 639-3 codes: `prs` for Dari and `pes` for Iranian Persian. Both belong to the macrolanguage `fas`, whose two-letter code is `fa`, so data labelled `fa` does not say which variety it holds. The code does not give the script either: Romanized Dari is still `prs`, and is written `prs_Latn` where the script matters. The codes also hide regional variation within Dari, which this lexicon does not yet record.

## Correct an entry

If you speak Dari, corrections are the most useful contribution you can make. You do not need to write code.

1. Find the entry's id with `darikit lookup WORD`.
2. Open an issue giving the id, what is wrong, what you would write instead, and where that usage is common if you know.
3. To edit it yourself, change its line in `src/darikit/data/lexicon.jsonl` and run `darikit validate-lexicon`.

An entry can leave `unverified` only when a reviewer id is recorded. Use a pseudonymous id, not a name. If you disagree with an earlier reviewer, set the status to `disputed` and keep both ids.

Code and lexicon are under the [MIT Non-AI License](LICENSE): AI training on them is not allowed.
