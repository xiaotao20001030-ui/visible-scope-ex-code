# BIRD exact-dose follow-up

All three generators use the same 761 questions from BIRD dev split B, covering
11 databases. The actual interventions add five random non-reference columns,
add five high-ranked GRAST non-reference columns, or remove one reference column.

## Rebuild the paper evidence

Use Python 3.10 or later with NumPy and Matplotlib.

```sh
python3 scripts/export_exact_dose_scores.py derived/exact_dose_20261206/paired_scores.csv
python3 scripts/rebuild_exact_dose.py \
  --scores derived/exact_dose_20261206/paired_scores.csv \
  --output-dir derived/exact_dose_20261206
```

The script regenerates the exact-dose figure for both Qwen models, the three-model
contrast table, and the Qwen prompt-length sensitivity table. All paired intervals
resample whole databases 10,000 times with seed 20261206. The Qwen scores are
checked against the archived core and hard-distractor evaluations during export.

## Re-execute the cases

Supply the directory that contains the eleven BIRD development database folders.

```sh
python3 experiments/02_Hard_Distractor/replay_paired_sql_cases.py \
  --database-root /path/to/dev_databases \
  --output /tmp/paired_sql_cases.json
```

The four cases were selected after observing the scores for illustration. Each
generator shows one flip in each direction, with a token count difference of at
most one. The output records the SQL, result previews, physical column reads and
whether those reads were in the supplied schema. Both conditions are replayed
with a read-only SQLite connection.

## Reproduce Llama hard +5

Materialize the historical runtime with its saved controls by following
[FULL_REPRODUCTION.md](FULL_REPRODUCTION.md). Create a separate output directory.
Run the new driver in the vLLM 0.10.2 environment.

```sh
python3 experiments/05_Multiseed_and_Llama_Replication/llama_hard_add5.py \
  --source-base /path/to/runtime/BIRD_MINIDEV_VALIDATION_20261025 \
  --database-root /path/to/dev_databases \
  --output /path/to/llama_followup
```

To re-evaluate the archived SQL without a GPU, add
`--reuse-hard-predictions experiments/05_Multiseed_and_Llama_Replication/results/llama_hard_add5_20261206/hardadd5.jsonl`
and use the same scorer environment. The driver checks the presence and hashes
of the SQLite files and requires the two freshly evaluated controls to match
their archived labels before writing the summary. The original server recipe
referenced an ephemeral SQLite directory. The verified scores use the
persistent database copy and the original read-only scorer.
