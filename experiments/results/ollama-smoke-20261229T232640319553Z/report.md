# Run ollama-smoke-20261229T232640319553Z

> **NOT A RESEARCH RESULT.** 80 of 80 prompts come from items no human has validated. Differences may come from the drafting.
>
> 1 responses were cut off at the output token limit.

| Setting | Value |
| --- | --- |
| Model | ollama / qwen3.6:35b-a3b |
| Version | 0ce5ff81f9ffdf89dd8192ca7b5d34cefd8996a875b3aaaaafaf5c4813569eba |
| Quantization | nvfp4 |
| Backend | ollama 0.40.25 |
| Sampling | `{"temperature": 0.0, "top_p": 1.0, "max_tokens": 1024, "seed": 20261229}` |
| Dataset SHA-256 | `280205acf67d1749323ffe34c6931a5b102c82e66e1fd9474bf9e973b41df427` |
| Git commit | not committed |
| Started | 2026-12-29T23:26:40.319553+00:00 |

## Outcomes by condition

| Intervention | Condition | Correct / gradable | Accuracy | Unparseable | Errors | Awaiting human | Fact coverage | Median latency (s) | Cost / success |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | eng_Latn | 18 / 18 | 1.00 | 0 | 0 | 2 | 1.00 | 0.14 | n/a |
| baseline | prs_Arab | 18 / 18 | 1.00 | 0 | 0 | 2 | 1.00 | 0.13 | n/a |
| baseline | pes_Arab | 18 / 18 | 1.00 | 0 | 0 | 2 | 1.00 | 0.16 | n/a |
| baseline | prs_Latn | 17 / 18 | 0.94 | 0 | 0 | 2 | 1.00 | 0.13 | n/a |

Unparseable answers count as incorrect. Open-ended items are never scored automatically. Cost per success applies the existing cost-of-pass idea and is n/a without configured prices.

## Planned paired comparisons

| Contrast (A − B) | Pairs | Difference | 95% bootstrap CI | Only A right | Only B right | Exact McNemar p | Holm p | Difference, errors as wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1: eng_Latn − prs_Arab | 18 | +0.00 | [+0.00, +0.00] | 0 | 0 | 1.000 | n/a | +0.00 |
| S1: prs_Latn − prs_Arab | 18 | -0.06 | [-0.17, +0.00] | 0 | 1 | 1.000 | 1.000 | -0.06 |
| S2: prs_Arab − pes_Arab | 18 | +0.00 | [+0.00, +0.00] | 0 | 0 | 1.000 | 1.000 | +0.00 |

Intervals use 10000 resamples of tasks. The task is the unit of analysis. A two-sided p below 0.05 needs at least 6 discordant tasks, so a pilot of 20 tasks cannot support conclusions either way.

## Prompt size relative to English (baseline)

| Condition | Input tokens | Characters | Graphemes | UTF-8 bytes |
| --- | --- | --- | --- | --- |
| eng_Latn | 1.00× | 1.00× | 1.00× | 1.00× |
| prs_Arab | 1.39× | 0.90× | 0.88× | 1.55× |
| pes_Arab | 1.38× | 0.91× | 0.88× | 1.57× |
| prs_Latn | 1.51× | 1.04× | 1.04× | 1.17× |

Token counts include the chat template added by the server.
