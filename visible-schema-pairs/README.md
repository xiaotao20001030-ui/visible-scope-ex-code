# VisibleSchema Pairs | CPU reproduction

Project repository [visible-scope-ex-code](https://github.com/xiaotao20001030-ui/visible-scope-ex-code). See [rights and attribution](RIGHTS.md) and [data notes](DATA.md). The public records support frozen-score aggregation and the 88-case replay.

## Reproduce the reported values

Extract the archive. From its top directory run

    python3 -I reproduce.py

Use CPython 3.10 or newer with the standard sqlite3 module. The local preflight used Python 3.13. No packages, network, databases, model weights or GPU are needed. The command verifies SHA-256 digests, tests the auditor on synthetic SQLite examples, reconstructs A-only choices and held-out B results, then checks every output row against the frozen reference values. It writes results/table_N.csv in paper row order. Use --output PATH to choose another directory. A mismatch terminates the command with a nonzero exit status.

The reference is the signed VisibleSchema Pairs manuscript. The numerical checks cover Tables 2, 4–9 and 13–26. Tables 3 and 12 have separate evidence files for example queries and order-sensitive cases. Tables 1, 10 and 11 describe the design, prior work and record fields. The source of the check values is data/reference_values.json, transcribed from the table fragments. The script derives its results independently from item records. The reference is used only for comparison.

## Optional SQLite replay

To re-execute the 88 disagreements, supply the original BIRD dev database directory with DB_ID/DB_ID.sqlite files. Each used database is hash-checked and opened read-only. Use an isolated environment when executing untrusted SQL.

    python3 -I code/replay_multiset.py --db-root /path/to/dev_databases --cases data/cases_replayed.jsonl --db-manifest data/database_manifest.json --out results/replayed.jsonl --summary results/replay_summary.json

Compare replayed.jsonl against data/multiset_results.jsonl by case. This optional path checks output sets, bags and order. The main command uses recorded scores and replay outcomes. It does not rerun inference or execute the benchmark SQL. Full raw databases and weights are obtained separately.

## Scope audit example

    python3 code/toy.py toy
    python3 code/visible_scope.py toy/toy.sqlite toy/cases.jsonl

See code/visible_scope.py for the SQLite authorizer and the treatment of unresolved or unsupported reads. The synthetic example directory must be new.
