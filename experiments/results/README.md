# Run outputs

Each run gets a directory here containing `manifest.json`, `responses.jsonl`,
`scores.jsonl` and `report.md`. They are git-ignored by default. Commit one
deliberately (`git add -f`) when a document cites it.

Runs with `provider: mock` are fixtures. Runs on unvalidated items test the
pipeline and must not be quoted as findings about any language.
