# Dataset card: DariAccess pilot v0.1.0

**What it is.** 20 tasks, each in English, Afghan Dari, Iranian Persian and Romanized Dari: 80 items.

**How it was made.** An AI model (Claude Opus 5.6) wrote every task, translation and answer on 2026-12-29. Fourteen tasks were written first in English and six first in Dari. All people, organizations and documents are fictional.

**Validation: none by a human.** Software checks confirm that conditions are paired, that each automatically scored reference answer passes its own scoring, and that the program outputs and arithmetic answers are right. None of this checks the language.

| Domain | Tasks | | Scoring | Tasks |
| --- | --- | --- | --- | --- |
| Education | 4 | | Multiple choice | 10 |
| Mathematics | 3 | | Numeric | 3 |
| Computer science | 3 | | Exact match | 2 |
| Higher education | 2 | | Required facts | 2 |
| Public services | 2 | | Human rubric | 2 |
| Cultural and pragmatic | 2 | | Structured JSON | 1 |
| Reading comprehension | 2 | | | |
| Digital literacy | 2 | | | |

**Use it for** testing the pipeline and as a draft for reviewers. **Do not use it for** comparing languages or models, or for training.

**Known problems**
- The Dari may lean towards Iranian Persian or read unnaturally.
- Each Romanized item has a single spelling chosen by the model. Real spelling varies widely.
- Romanized tasks with a document keep it in Arabic script (`mixed_script_context`).
- Translated tasks may differ in difficulty between conditions.
- The tasks were chosen to cover domains, not sampled from real needs.

**Licence.** MIT Non-AI: no use for AI training; evaluation is allowed. See [DATA_LICENSES.md](../DATA_LICENSES.md).
