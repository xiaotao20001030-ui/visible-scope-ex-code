# Qwen3-14B supplement for VisibleSchema Pairs

From the repository root, run this command with Python 3.10+ and sqlite3.

    python3 -I visible-schema-pairs/qwen14/reproduce.py

This entry point verifies its own small checksum file, invokes the [base evaluation](../README.md) and extends Tables 18 and 23. It writes 150 rows in 23 numerical tables under visible-schema-pairs/results/. The base command by itself produces the previous 146 rows. To replay the separate 88 Coder-7B disagreements on read-only snapshots, add --db-root /path/to/dev_databases. The script reads frozen labels and never executes the 14B predictions.

The [8,807 score records](qwen14_scores.csv) are derived from AI-generated predictions. They contain no raw SQL or prompts. Join by dataset, split, question_id and arm to the existing schema variants in retrieval_records.jsonl, dose_B_records.jsonl and additional_records.jsonl. These files supply the database and displayed fields. SQL already present there belongs to other generators. The 14B predictions and compilation traces remain in the local archive.

- On A, six cutoffs on the same 767 BIRD questions yield 4,602 ordinary EX labels. Break ties toward smaller K. On disjoint B, only K=24 was run. Of 344 ordinary successes, 327 pass scope and 17 read hidden columns. The interval uses the existing database resampling code with seed 20261206. No VS-selected cutoff was tested for 14B.
- On controlled inputs, 761 BIRD pairs use GRAST hard additions. The 958 Spider pairs use BM25 hard additions. Hosted models used random Spider additions. The two Spider comparators use the same predictions. Missing fields indicate inapplicable scores. Five A predictions and one Spider prediction reached the length limit. They remain in the denominator.
- The ex and set_ex columns hold ordinary scores. The archived_vs columns preserve the earlier audit. The strict audit requires an ordinary match and status ok. Unresolved and unsupported statuses do not prove a hidden read. Two unresolved ROWID reads change the Spider set-comparison deletion total from 44 to 42, leaving the original Spider metric unchanged.

The [download revision and hashes](model.json) refer to [Qwen3-14B](https://huggingface.co/Qwen/Qwen3-14B). The eight weight digests were measured after inference. The server configuration and tokenizer hashes match run metadata. See [rights and attribution](../RIGHTS.md) for the Apache-2.0 code license, CC BY-SA 4.0 terms on our data contributions and upstream attribution. No weights or databases are included.
