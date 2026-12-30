# Contributing

Open a GitHub issue or pull request. Issues are public, so leave out personal details.

## Who we need most
Afghan Dari speakers. **No fluent speaker has reviewed anything here yet**, so corrections matter more than code. You do not need to program.

## Correcting language content
Tell us, for a lexicon entry, expression or benchmark item:
1. its id;
2. what is wrong or missing;
3. your suggested wording and the context where you would use it;
4. optionally, the region where you know the usage from (never required).

Differences between regions are recorded as variation, not resolved into one "right" form. Do not mark a word wrong because it is also used in Iran.

## Adding entries
- Write entries yourself. Do not paste from dictionaries, news sites or other datasets.
- Give a source and licence for anything external. No licence means we cannot use it.
- New entries start as `unverified`. Only a recorded human review changes that, and the reviewer must not be the entry's author.
- State it if AI drafted the text.

## Benchmark items
All four language versions share one `task_id` and must ask the same thing. Use fictional people and documents. Never post test-split items in public.

## Code
```bash
uv sync --all-packages
make check
```
Add tests for behaviour you change, keep type annotations complete, and never commit credentials. Do not commit fabricated results, citations or reviewer names, even as placeholders.

## Licensing of contributions
Code is contributed under [Apache-2.0](LICENSE), and data and documentation under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). By contributing you confirm that you have the right to do so.

## Corrections and removal
Anyone may ask for content to be corrected or removed. See [GOVERNANCE.md](GOVERNANCE.md).
