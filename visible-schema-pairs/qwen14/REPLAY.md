# Qwen3-14B predictions and read evidence

From the repository root, run the following offline with Python 3.10+ and SQLite. Choose a new output path.

    python3 -I visible-schema-pairs/qwen14/verify_predictions.py --output qwen14_expanded.jsonl

The verifier reconstructs 8,807 AI-generated SQL strings, attaches their original ordered column lists and checks the scope decisions and counts for Tables 18 and 23. Omitting `--output` verifies without writing a file. The reconstructed SQL preserves formatting, repeats, failures and truncated outputs. Treat predictions as untrusted text. Do not execute them against live databases.

## Storage and matching

The record key is the tuple `(dataset, split, question_id, arm)`. Use the files from a single release. All references resolve offline within the same benchmark and question. No API calls, accounts, external dictionaries or model weights are needed.

- `predictions.jsonl` contains 2,437 SQL strings stored directly, 1,768 references to identical predictions already in the release and 4,602 SQL templates that reuse literal values from existing public predictions. The latter two forms avoid repeating benchmark literals, including contact-like conditions. Expanded files contain those benchmark values.
- A prediction reference is a source stem and a one-based line number in `../data/<stem>.jsonl`. Each `{{literal}}` slot in a template takes a reference in sequence, with the source stem, line, zero-based quoted-token index and a Boolean indicating whether to trim surrounding percent signs. Quoted tokens follow the repository's SQL scanner. The verifier checks the canonical SHA-256 digest of all reconstructed records against the frozen release.
- The ordered columns come from the matching retrieval, dose or additional record. A model in a source file identifies a shared input. Its prediction is reused only for an explicit reference. The export also includes the database ID, visible tables, scores and audit status.
- `read_events.jsonl` stores the 2,122 available SQLite compilation traces and standalone table declarations for 283 inputs, with some overlap. Traces include the resolved reads, table-only callbacks, unresolved references and compilation status. An absent trace means the prediction was outside the audit cohort. The six A calibration runs use EX alone. The B panels audit each prediction that passed at least one applicable EX comparator.

## Optional database check

To compare each archived trace against a new SQLite compilation, use trusted, unmodified database snapshots obtained under the upstream terms. Arrange them as `ROOT/BIRD/<db_id>/<db_id>.sqlite` and `ROOT/Spider/<db_id>/<db_id>.sqlite`.

    python3 -I visible-schema-pairs/qwen14/verify_predictions.py --db-root ROOT

This opens the snapshots read-only and uses EXPLAIN on the 2,122 audited predictions across 31 databases. SQLite version and schema differences may change callbacks. Ordinary EX labels remain frozen in this check. Independent answer scoring additionally requires the original references, database snapshots and benchmark evaluators. Use `python3 -I visible-schema-pairs/qwen14/reproduce.py` to aggregate the numerical paper tables.
