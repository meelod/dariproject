# Statistical analysis plan

**Status: DRAFT, not frozen. Version 0.1, 2026-12-29.** Freeze it (version, date, dataset checksum, commit) before any run intended for publication. Anything decided after seeing results must be labelled exploratory.

## 1. Purpose and what the pilot is for
The 20-task pilot checks items, prompts, parsing and scoring. **It cannot support inference.** Pilot outputs may be used to fix defects and to estimate the discordance rate, not to test H1. Pilot items are not reused in the confirmatory test split.

## 2. Hypotheses
- **Primary, H1 (two-sided):** for a given model under the baseline prompt, the probability of a strictly correct answer differs between `eng_Latn` and `prs_Arab`.
- **Secondary (two-sided):** S1 `prs_Latn` vs `prs_Arab`; S2 `prs_Arab` vs `pes_Arab`; S3 explicit instruction vs baseline in `prs_Arab`; S4 lexicon-assisted vs baseline in `prs_Arab`.
- **Descriptive only:** tokens, latency, cost, domain breakdowns.

## 3. Outcomes
- **Primary:** strict correctness (0/1) on automatically scored items: multiple choice, exact match, numeric, structured, required facts. An unparseable answer is incorrect and is also counted separately.
- **Secondary:** required-fact coverage; prohibited-inference rate; cost per successful task; tokens relative to English.
- `human_rubric` items stay `pending_human` and are never auto-scored. LLM judges are not used.

## 4. Units and sampling
- The unit is the **underlying task** (`task_id`). Its four language versions are repeated measures, never independent observations.
- Tasks are purposively written to domain quotas. They are not a random sample of user needs, so results generalise to this task set, not to all use.
- Models are analysed separately. Pooling across models needs a model that represents them as a separate source of variation.
- Default is one deterministic generation per item (temperature 0, fixed seed). If repeated samples are drawn, average within task before testing.

## 5. Analysis
1. **Estimate:** paired difference in proportions correct, `p_eng − p_prs`, and the Dari/English ratio (undefined when English is zero).
2. **Interval:** 95% percentile bootstrap, resampling whole `task_id` clusters; 10,000 resamples; recorded seed.
3. **Test:** exact two-sided McNemar on discordant pairs, α = 0.05 for H1.
4. **Multiplicity:** Holm correction across S1–S4 within a model. If several models are each given a confirmatory H1, Holm also applies across models.
5. **Effect sizes:** risk difference with its interval, and the discordant-pair counts (b, c).
6. **Mixed-effects logistic regression** (condition fixed; task random) only at the ~200-task stage, as a sensitivity analysis.
7. Report each estimate with n. Do not write "no difference" for a non-significant result; report the interval.

## 6. Missing data, errors and exclusions
- API or runtime errors are retried up to the configured limit, then recorded.
- **Primary analysis:** complete pairs, excluding tasks with an error in either condition.
- **Sensitivity:** all pairs, counting errors as incorrect. If the two disagree in sign or conclusion, report both with equal prominence.
- Refusals and unparseable answers are **not** missing; they are incorrect.
- Exclude a task (all conditions) only if a reviewer, blind to model outputs, finds it wrong or non-equivalent. List exclusions with reasons.

## 7. Power
Exact unconditional power of the two-sided exact McNemar test at α = 0.05. **The gaps and discordance rates are assumptions chosen to span plausible values; none is an estimate from data.** "Discordance" is the share of tasks that are correct in exactly one of the two languages.

| Assumed gap | Assumed discordance | n = 20 | n = 200 |
|---:|---:|---:|---:|
| 0.05 | 0.20 | 0.01 | 0.30 |
| 0.05 | 0.30 | 0.02 | 0.22 |
| 0.10 | 0.20 | 0.03 | 0.88 |
| 0.10 | 0.30 | 0.05 | 0.70 |
| 0.10 | 0.40 | 0.05 | 0.57 |
| 0.15 | 0.30 | 0.10 | 0.97 |
| 0.20 | 0.30 | 0.20 | 1.00 |
| 0.30 | 0.40 | 0.45 | 1.00 |

- With n = 20, at least 6 discordant tasks, all in one direction, are needed for p < 0.05 (6 of 6 gives p = 0.031; 5 of 5 gives 0.063). That is why the pilot is not a test.
- n counts **automatically scored tasks with complete pairs**. If a fifth of 200 tasks need human scoring, power is lower than shown.
- A 5-point gap is not reliably detectable even at 200 tasks. State this when reporting.
- Recompute with the pilot's observed discordance before freezing.

## 8. Planned subgroups (descriptive)
Domain, difficulty, evaluation type, original language of the item, and document-grounded vs not. Cells will be small; report intervals and no subgroup p-values.

## 9. Confounders
| Threat | Handling |
|---|---|
| Translation changes difficulty | record original language; compare authored-in-Dari with authored-in-English subsets |
| AI-drafted items may lean Iranian or be unnatural | native validation required before a confirmatory run |
| Romanized prompts keep Arabic-script documents | report S1 separately for items with and without a document |
| Letter-only answers hide generation quality | report by evaluation type; add human-rated open answers |
| Option position effects | same option order in all four conditions |
| Prompt wording of instructions | fixed templates, versioned; sensitivity to one alternative wording |
| Model version drift | record digest, quantisation, backend and date |
| Training contamination | keep the test split unpublished until evaluation ends |

## 10. Interpretation limits
- Differences are associations for a given model, prompt set and task set. Interventions are within-task comparisons and support narrower causal statements about the prompt change only.
- No statement about Dari speakers, Afghanistan, or AI systems in general.

## 11. Freeze checklist
- [ ] Items approved by at least two independent native reviewers, with agreement reported
- [ ] Ethics question resolved ([RESEARCH_ETHICS.md](../RESEARCH_ETHICS.md))
- [ ] Confirmatory models, prompts and seeds listed
- [ ] Discordance estimate updated and power recomputed
- [ ] Dataset checksum and commit recorded here
