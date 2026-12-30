# Local smoke tests, 2026-12-29

**These are pipeline checks, not research results.** The tasks are unvalidated drafts and too few for any conclusion.

Both runs gave the 20 pilot tasks in four conditions, baseline prompt only, to `qwen3.6:35b-a3b` in Ollama 0.40.25 at temperature 0 with thinking off. All 160 calls succeeded without retries, and every automatically scored answer could be parsed.

| Condition | Run 1, as first scored | Run 1, corrected answer key | Run 2, after fixes |
| --- | --- | --- | --- |
| English | 15 / 18 | 16 / 18 | 18 / 18 |
| Afghan Dari | 17 / 18 | 17 / 18 | 18 / 18 |
| Iranian Persian | 16 / 18 | 16 / 18 | 18 / 18 |
| Romanized Dari | 15 / 18 | 15 / 18 | 17 / 18 |

Two open-ended tasks per condition await human rating.

- Run 1: [ollama-smoke-20261229T232121378251Z](results/ollama-smoke-20261229T232121378251Z/report.md)
- Run 2: [ollama-smoke-20261229T232640319553Z](results/ollama-smoke-20261229T232640319553Z/report.md)

## What run 1 exposed

1. **An answer-key error.** "One photograph" was marked wrong because the key listed only "photo". `validate-data` now catches this kind of error.
2. **A poor numeric format.** Asking for a bare number made the model fail one sum in all four languages. Prompts now allow working.
3. **Cut-off answers.** Three open-ended answers hit the 512-token limit, now 1,024.

## What run 2 showed

- The numeric fix worked: every maths answer was correct in all four conditions.
- The one miss is a genuine model error. Asked in Romanized Dari for the last bus arriving before 8:30, it answered 8:45 instead of 7:15.
- One open-ended Dari answer still hit the limit, at 1,024 tokens.
- **The tasks are too easy for this model.** With scores at or near the maximum, they cannot show a difference between languages. The next version needs harder tasks, or smaller models as well.
- Compared with English, the same prompts used 1.39 times the tokens in Dari, 1.38 times in Iranian Persian and 1.51 times in Romanized Dari. This holds for this model's tokenizer and these unvalidated prompts only.

## About the stored files

Folder paths in the manifests were changed from absolute to relative before publication. The answer key changed after run 1, so the tool refuses to rescore that run, although its stored scores and report remain readable. Run 2 used the data file described below.

## Dataset version
Both runs used the pilot file as of commit `b09cc39`. Its `source` and `provenance` labels were reworded later, which changes the file checksum. Prompts, answers and scoring rules are the same, but rescoring these runs needs the file from that commit.
