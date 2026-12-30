# Reading test answers

Each file holds a model's answers by question id, the answer key and, where recorded, token counts. Results and limits are in [the literature review, section 10](../../research/literature_review.md).

Score a file from the repository root:

```bash
uv run python scripts/reading_stats.py experiments/reading/qwen3.6-35b-a3b.json
```

The questions come from [Belebele](https://github.com/facebookresearch/belebele) and the Dari passages were rebuilt from [FLORES-200](https://github.com/facebookresearch/flores), both CC BY-SA 4.0. Passage and question text is not copied here. Counts for the writing tests are in [../writing](../writing), and token counts in [../tokens](../tokens).
