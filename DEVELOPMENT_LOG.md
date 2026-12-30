# Development log

## 2026-12-29: Phases 0 to 2

- Checked names: `darikit` and `dariaccess` are free on PyPI and Hugging Face. GitHub has only unrelated near-matches ("darikita").
- Reviewed existing work and narrowed the contribution (D1, D2).
- Built both packages with tests. Hazm was run on a few strings to decide on tokenization (D5).
- Ran the mock experiment, then one approved local smoke test of 80 prompts. It exposed an answer-key error and a poor numeric format ([details](experiments/SMOKE_TEST.md)).
- Found that lexicon context would have revealed the answers to both cultural tasks; expression meanings are now excluded (D7).
- Most code, documents and data were written with AI assistance (Claude). No human has validated the language content.
- Nothing was published, pushed or purchased.

## 2026-12-29: second smoke test and publication

- Reran the 80 prompts after the fixes. Scores were at or near the maximum ([details](experiments/SMOKE_TEST.md)).
- The author chose a public repository under a no-AI-training licence, then changed it to open-source licences the same day (D14).
- Run records now store relative paths, so they do not reveal local folder names.
- Built the website and published it with GitHub Pages at meelodwaheed.com/dariproject.
