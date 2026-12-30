# Decisions

Newest last. Each entry says what was decided, why, and what would change it.

**D1. Narrower research contribution (2026-12-29).** DariAccess measures the *same* practical task across English, Afghan Dari, Iranian Persian and Romanized Dari, with cost per successful task and gains from cheap prompt changes. Dialect fidelity and cultural knowledge are not claimed as novel, because [AfghanEval](research/literature_review.md) already covers or plans them. Revisit once AfghanEval v1.0 is out.

**D2. No claim of a new cost metric.** "Cost per successful task" applies the published cost-of-pass idea.

**D3. All Dari content is unverified.** It was drafted by an AI model and no Dari speaker has read it. The schema refuses `reviewed` or `approved` without a reviewer id, and every report carries a warning until items are validated.

**D4. One run uses one model.** This keeps model variation separate from language variation.

**D5. Small in-house tokenizer.** The brief prefers extending an existing one. Hazm 0.12.1 split URLs, email addresses and `۱۲٫۵`, does not report source offsets, and its normalizer changed Pashto letters. `scripts/compare_tokenizers.py` reproduces the comparison.

**D6. Every condition gets the explicit-language instruction.** Applying it to Dari alone could not separate "naming the language helps" from "naming Dari helps".

**D7. Lexicon context goes only to the two Dari conditions,** is retrieved from the task text, never the answer key, and goes in the system prompt. Expression meanings are left out, because they are the answers to the cultural tasks.

**D8. Romanized prompts keep Arabic-script documents.** Real notices are not Romanized. These items are tagged `mixed_script_context` and must be reported separately from fully Romanized ones.

**D9. Automatic scoring is strict.** If an answer cannot be read without guessing, it is `unparseable` and counts as wrong. Open-ended answers wait for people. There is no LLM judge.

**D10. Model-written code is never executed.** Programming tasks ask what a program prints. Executable tests need a real sandbox first.

**D11. Offline HTML review form instead of Streamlit or FastAPI.** Reviewers have not been found and may be remote. One HTML file needs no installation, server or account, and sends nothing.

**D12. Spending is off by default.** Non-local endpoints need explicit consent and prices in the config, and a run stops before the first call if its worst case exceeds the limit.

**D13. Not built yet, and not stubbed.** Anthropic, Gemini and in-process Transformers adapters, `simulate` and the paper belong to later phases. Commands that do not exist are not listed.

**D14. Apache-2.0 for code, CC BY 4.0 for original data and documentation.** Chosen by the author on 2026-12-29. The first public commits, for about an hour, used a MIT Non-AI licence instead; the author replaced it so that the project is open source.

**D15. Numeric tasks allow working (2026-12-29).** The first smoke test asked for a bare number, and the model missed the same shopping sum in all four languages, English included. That measured mental arithmetic. Prompts now allow working and ask for a marked final answer.

**D16. Reference answers must pass their own scoring.** The smoke test marked a correct English answer wrong, because the key listed "photo" but not "photograph". `validate-data` now rejects such keys.

**D17. Early website, eight pages instead of fourteen.** The author asked for it before Phase 6. Pages that would have been empty (model comparison, economics) are short "not measured yet" notes instead. All numbers are exported from stored files, and CI fails if they are out of date. Dari interface text is AI-drafted and says so on the page.
