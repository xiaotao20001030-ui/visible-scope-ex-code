# VisibleSchema Pairs

**Auditing execution under budgeted schema selection for Text-to-SQL**
Tao Xiao · Northeast Normal University

This release links the database fields shown to each generator with its predicted SQL, execution label and available evidence about the fields it reads. It covers BIRD and Spider. It separates the effect of a controlled omission from the frequency of hidden reads under real retrieval.

## Reproduce the paper tables

Run from the root of the extracted release with Python 3.10+ and the standard sqlite3 module.

    python3 -I visible-schema-pairs/qwen14/reproduce.py

The full command checks 23 numerical tables with 150 rows, including Tables 18 and 23, and writes CSV files under visible-schema-pairs/results/. It runs the audit tests, verifies the recorded hashes and checks 8,807 recovered Qwen3-14B predictions and 2,122 available compilation traces. It uses frozen ordinary scores. No model inference, credentials, database downloads or network access are needed. The earlier base command in visible-schema-pairs/README.md covers 146 rows.

## Inspect the evidence

- [Qwen3-14B predictions and read events](../visible-schema-pairs/qwen14/REPLAY.md) can be exported with their ordered visible columns. The export uses only this release.
- [API-B predictions](../visible-schema-pairs/data/api_b_predictions.jsonl) contain all 3,438 extracted texts, including failures.
- [Base data notes](../visible-schema-pairs/DATA.md) explain the schema variants, interventions and coverage comparisons.

To write a new local file with predictions, run

    python3 -I visible-schema-pairs/qwen14/verify_predictions.py --output qwen14_expanded.jsonl

## Optional checks with original databases

The following command replays 88 Coder-7B disagreement cases on the hash-matched BIRD development databases. It checks sets, duplicate rows and row order where applicable.

    python3 -I visible-schema-pairs/qwen14/reproduce.py --db-root /path/to/dev_databases

The next command recompiles 2,122 Qwen3-14B predictions using SQLite EXPLAIN. The root must contain BIRD and Spider directories with DB_ID/DB_ID.sqlite underneath. This verifies read events. Recomputing ordinary answer labels requires the respective benchmark evaluators and references.

    python3 -I visible-schema-pairs/qwen14/verify_predictions.py --db-root /path/to/snapshots

## Reuse

Original software uses Apache-2.0. Our original data contributions use CC BY-SA 4.0 to the extent of our rights. See [scope and upstream notices](../visible-schema-pairs/RIGHTS.md) and [supplement terms](../visible-schema-pairs/qwen14/NOTICE.md), including service restrictions on API-B outputs. Keep database snapshots separate. Treat all AI-generated SQL as untrusted text.

[Project on GitHub](https://github.com/xiaotao20001030-ui/visible-scope-ex-code) · [Earlier experiments and generation scripts](https://github.com/xiaotao20001030-ui/visible-scope-ex-code/blob/6ab29a0ead8dce9af173382758d6b450d6b73ad7/README.md)

[Zenodo release on GitHub](https://github.com/xiaotao20001030-ui/visible-scope-ex-code/releases/tag/visible-schema-pairs-v1.2)
