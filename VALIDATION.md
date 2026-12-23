# Artifact validation record

Validation date: 2026-11-13 (Asia/Shanghai)

The assembled internal master artifact passed the following checks:

- deep parse of all indexed JSON and JSONL files;
- expected coverage for 29 core variant/prediction JSONL files (157,501 total records);
- no duplicate `variant_id` within each indexed JSONL file;
- frozen headline values for BIRD dose, selected K, Llama replication, and missing-column audit;
- Python syntax compilation for project experiment scripts;
- package-level SHA-256 verification for every manifested file;
- basic scan found no private keys or obvious access-token patterns.
- independent recomputation passed 827,089 assertions with zero errors/warnings;
- 127,833 raw prediction records across 27 files contain no duplicate IDs, empty SQL, or generation errors;
- 31/31 actually used BIRD/Spider SQLite databases passed `PRAGMA quick_check` and were SHA-256 inventoried;
- independent server execution covered 40,811 score comparisons with zero final discrepancies after exact-set rechecks;
- a generated historical-layout runtime passed syntax, path-rewrite, equivalence-script, and CLI smoke tests.

Commands:

```bash
python3 scripts/verify_artifact.py
python3 scripts/rebuild_key_results.py
python3 scripts/build_manifest.py --verify
python3 scripts/verify_artifact.py --checksums
python3 audit_20261112/independent_data_audit.py
python3 audit_20261112/consolidate_rescore.py
```

The validation establishes archive integrity, not scientific acceptance. External model weights and database assets remain necessary for a from-scratch generation and execution-scoring rerun. The internal master still requires licensing and anonymization before public release; see `audit_20261112/AUDIT_REPORT_CN.md`.

