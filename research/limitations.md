# Limitations

## Current state
- **No human has validated any Dari, Iranian Persian or Romanized Dari content.** There are no reviewers. All pilot items and lexicon entries are unreviewed drafts.
- **The 20-task pilot tests the pipeline.** It cannot support claims about any language or model (see the power table in the [analysis plan](statistical_analysis_plan.md)).
- No confirmatory result exists. Any smoke-test number describes software behaviour on unvalidated items.
- **The tests in [section 10 of the literature review](literature_review.md) are exploratory.** They were not in the analysis plan, cover three models, and use public benchmark text that models may have seen. The word-choice test measures vocabulary, not quality. Claude Opus 5.6 was both a tested model and the tool used to run and score the tests; scoring uses fixed rules in `scripts/`, and an independent rerun is needed.

## Construct validity
- **Translation effects.** An item drafted in one language and rendered in another may differ in difficulty or naturalness. `original_language` and `derivation` are recorded so this can be examined, not removed.
- **Unreviewed items.** The drafted Dari may drift towards Iranian Persian, which would shrink a true variety difference. It may also be unusually easy for models.
- **Romanized Dari has no standard spelling.** One spelling per prompt understates natural variation. Ariana Nexus says it uses prompts typed by native speakers for this reason [@ariana-nexus-llm-eval].
- **Mixed-script documents.** Romanized prompts keep source documents in Arabic script, because official documents would arrive that way. This condition therefore measures a romanized *question*, not fully romanized input.
- **Answer format.** Multiple-choice letters are easy to score but make success easier than real use, and may hide language-specific generation problems. AAII found understanding stronger than writing [@afghaneval-aaii-2026].
- **Model-specific tokens.** Token counts from one model's tokenizer do not generalise.

## External validity
- Fictional documents avoid outdated policy facts but simplify real ones.
- One written form cannot represent all Dari speakers or regions.
- A locally run, quantised model does not represent commercial services.

## Language technology
- Lexical markers are evidence about text, never about a person's nationality, ethnicity or residence.
- Much vocabulary is shared. Absence of a marker is not evidence of the other variety.
- `fa`-tagged resources do not identify the variety [@iana-subtags].

## Literature review
- Searches were in English, on one day, with limited recall. Dari- and Persian-language scholarship is under-covered.
- "We did not find" is not "does not exist".
