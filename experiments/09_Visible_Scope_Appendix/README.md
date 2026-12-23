# Visible-scope EX and held-out prompt audit

The 761-question BIRD B comparison preserves the archived ordinary execution
labels for the oracle, random +5, high-ranked +5, and drop-one conditions.
For each ordinary-correct prediction, compile the recorded SQL with the
existing read-only SQLite authorizer and compare its resolved physical reads
with the actual prompt's schema. Explicit table-only lines also count as shown.
This replay uses the original frozen database bytes, verified against the
Llama hard-distractor protocol. It does not execute model predictions or run a
generator. This metric records visible-schema compliance on saved SQL. It
does not estimate behavior under visibility-constrained decoding.

- [Summary and paired intervals](results/summary.json) gives counts for the three
  oracle conditions and the matched oracle baseline, the existing GRAST swap
  metrics, and the holdout prompt audit. Confidence intervals in the oracle
  comparison reuse the main analysis's database bootstrap, with 10,000 draws
  and seed 20261206.
- [Per-question labels](results/oracle_visible_scores.csv) keeps both ordinary
  and visible-scope EX for all three models on the same questions.
- [Excluded ordinary-correct predictions](results/ordinary_correct_exclusions.json)
  records the hidden columns and tables found by the audit.

The repair-prompt audit checks saved candidate and added-column fields against
the actual visible column sets, joins every generated prediction, and reads
the original compilation and execution labels. Ranked expansion and targeted
repair each added four columns for the same 96 distinct questions on both
models, corresponding to 192 of 240 model-question pairs per strategy. The
SQL actually compiled with a newly provided column in two ranked-expansion
pairs and one targeted-repair pair. All three were incorrect by ordinary EX.

The two generator logs record all 360 requests per model and zero archived
prediction reuse. Re-rendering the archived messages gives 305 unique exact
messages for Qwen3 and 304 for Coder. All identical-message groups have
identical stored raw outputs. vLLM prefix caching was enabled. The logs
do not provide per-request cache hit rates. Ordinary EX and visible-column EX
are both 43/240 (17.92%) in each of the three directly generated holdout arms.

Run the rebuild using Python with the NumPy and Matplotlib versions required by
the package's exact-dose figure script. Use a fresh output directory.

```sh
python3 experiments/09_Visible_Scope_Appendix/rebuild.py \
  --db-root /path/to/BIRD/dev_databases --output /path/to/rebuilt
```
