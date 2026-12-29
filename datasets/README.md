# Datasets

| Path | Contents | Status |
| --- | --- | --- |
| `benchmark/pilot_v0.1.0.jsonl` | 20 tasks × 4 language conditions | AI-drafted, **no human validation** |
| `benchmark/rubrics.yaml` | Rubrics for the open-ended tasks | Draft, not piloted |
| `lexicon/` | Pointer to the DariKit lexicon | AI-drafted, **no human validation** |
| `validation/` | Completed review files go here | Empty: there are no reviewers yet |

`*.sha256` files record checksums. `dariaccess validate-data` checks them; after an
intentional edit, bump the item versions and run it with `--write-checksum`.

Nothing here contains real people, applicants, organizations or services.
