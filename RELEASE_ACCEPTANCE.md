# Release-candidate acceptance (2026-12-22)

This is the **pre-release** acceptance for the release candidate. Public release itself is still an author action.

## Master package checks

- `python3 scripts/verify_artifact.py`: PASS, 166 checks, 0 failures
- `python3 scripts/build_manifest.py`: BUILT, 1,858 files, 513,389,948 bytes
- `python3 scripts/build_manifest.py --verify`: PASS, 1,858 files
- `python3 scripts/rebuild_key_results.py`: wrote 16 rows under `derived/`

## New overlay

- 2026-12-22 report and new per-question results included under `experiments/10_Revision_20261222/`
- 19 4090 outputs, Flash predictions, P10-3 evidence predictions, full-BIRD A/O/R+5 outputs, and new BM25-128 missing cohort files included
- code license: Apache-2.0; per-question predictions/tables: CC BY-SA 4.0 (author selection)
- upstream BIRD/Spider/model terms are summarized in `UPSTREAM_NOTICES.md`; SQLite databases and model weights are not bundled

## Still required before public release

- Replace `UPSTREAM_NOTICES.md` with the exact upstream license texts for the versions used, and confirm institutional/legal requirements.
- Publish the repository at a stable URL and record the URL in the paper's data/code availability statement.
- After publication, run `scripts/verify_artifact.py`, `scripts/build_manifest.py --verify`, and a final post-release download/checksum acceptance.
