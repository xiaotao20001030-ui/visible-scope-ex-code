# Evaluation edge cases found in the 2026-11-13 audit

This note separates database integrity from evaluator-specific execution behavior. It should be retained with the artifact and summarized in the paper's evaluation limitations.

## Database integrity

- All 11 BIRD databases used by the 1,534-question development set passed SQLite `PRAGMA quick_check`.
- All 20 Spider databases used by the 1,034-question development set passed SQLite `PRAGMA quick_check`.
- SHA-256, byte size, schema-object count, and SQLite user version for every database are recorded in `audit_20261112/server_database_audit_results.json`.

No database corruption was found.

## BIRD gold-query timeouts

With the same 30-second limit used by the archived BIRD scoring adapter, three gold queries do not complete:

| question_id | database | 30 s | extended diagnosis |
|---:|---|---|---|
| 518 | `card_games` | timeout | completed in 138.78 s; 546 rows |
| 701 | `codebase_community` | timeout | still timed out at 180 s |
| 1131 | `european_football_2` | timeout | still timed out at 180 s |

The official-style evaluator executes the prediction and gold SQL within one timed call and assigns zero on timeout. Consequently, these questions are zero in every archived key condition inspected: 69 model-condition records, with zero nonzero archived scores. Their inclusion therefore does not create paired treatment flips or change paired deltas, although it lowers absolute full-dev EX. Three of 1,534 questions correspond to at most 0.196 percentage points of the denominator.

Policy: keep the reported official-protocol scores unchanged, disclose the three timeout IDs, and do not silently drop them or substitute a longer timeout in headline tables.

## Spider legacy text encoding

Spider questions 455 and 456 on `wta_1` encounter a non-UTF-8 value when SQLite's default Python text decoder is used. Both execute successfully in approximately 0.025 seconds and return 20,662 rows when `sqlite3.Connection.text_factory = bytes` is set.

This is not an experimental discrepancy: both the archived uniform Spider scorer and the read-only official Spider adapter explicitly use byte-valued text. The initial generic database audit did not, which explains its two apparent failures. The reusable audit script has been corrected to match the frozen Spider evaluation protocol.

## Evidence

- First-pass integrity and gold execution audit: `audit_20261112/server_database_audit_results.json`
- Targeted extended-timeout/encoding diagnosis: `audit_20261112/server_failure_diagnosis_results.json`
- Reusable scripts: `audit_20261112/server_database_audit.py` and `audit_20261112/server_failure_diagnosis.py`

## Independent prediction re-execution

The broad audit independently re-executed 25,086 unique SQL strings covering 40,811 archived model-condition comparisons after excluding the 69 expansions of the three known gold-timeout questions. A first, deliberately strict row digest flagged 33 comparisons:

- 11 were integer/float representation differences that Python's official set equality correctly treats as equal;
- 22 were q402/q415 `card_games` comparisons that crossed 30 seconds only under the concurrent diagnostic load.

All 33 were then re-executed serially in one read-only connection per comparison, prediction first and gold second, using the evaluator's exact `set(fetchall())` equality and 30-second progress timeout. The result was 33/33 matches and zero remaining discrepancies. The consolidated result is `audit_20261112/server_execution_rescore_consolidated.json`; the raw broad pass and both concurrent/serial rechecks are retained rather than hidden.

