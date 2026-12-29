# Research questions

Scope was narrowed after the [literature review](literature_review.md). All hypotheses are two-sided. A null result, or Dari outperforming English, is a reportable outcome.

## Primary

**RQ1.** For the same underlying practical task, does the probability of a strictly correct answer differ between English and Afghan Dari in Arabic script?
- *Hypothesis H1:* the paired difference is not zero.
- *Why it is open:* AAII's native raters scored two 8B models fairly highly on Dari questions [@afghaneval-aaii-2026], without an English pair.

## Secondary

| ID | Question | Contrast |
|---|---|---|
| RQ2 | Does typing Dari in Latin letters change success? | `prs_Latn` vs `prs_Arab` |
| RQ3 | Does variety matter when script is held constant? | `prs_Arab` vs `pes_Arab` |
| RQ4 | Do an explicit Dari instruction or retrieved vocabulary improve success? | intervention vs baseline, within `prs_Arab` |
| RQ5 | How do tokens, latency and cost per successful task differ by condition? | all, paired by task |
| RQ6 | What does each additional success from an intervention cost? | incremental cost over incremental successes |

RQ2 keeps language constant and varies script. RQ3 does the reverse. Together they address the script/variety confound that Arnob and Mahi report for Tajiki [@arnob-mahi-2026-one].

## Deferred

- **Dialect and cultural fidelity** needs native raters and is AfghanEval's focus. We measure it only as a supporting outcome once reviewers exist, ideally with a shared protocol.
- **Policy (original RQ7)** waits for Phase 5 and measured inputs.
- **Translation-pipeline and few-shot conditions** wait for validated translations and examples.

## Mapping to the original brief

RQ1, RQ3 and RQ5 there map to RQ1–RQ3 and RQ5 here; RQ4 and RQ6 map directly; RQ2 (vocabulary, register, culture) and RQ7 (policy) are deferred.
