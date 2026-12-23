# Release-candidate acceptance (2026-12-22)

This is the acceptance record for the public release candidate at tag `v0.1.0-rc7`. The repository is public; a Zenodo DOI and the manuscript access-statement update remain author actions.

## Master package checks

- `python3 scripts/verify_artifact.py`: PASS, 166 checks, 0 failures
- `python3 scripts/build_manifest.py`: BUILT, 1,833 files, 509,614,280 bytes
- `python3 scripts/build_manifest.py --verify`: PASS, 1,833 files
- `python3 scripts/rebuild_key_results.py`: wrote 16 rows under `derived/`

## New overlay

- 2026-12-22 report and new per-question results included under `experiments/10_Revision_20261222/`
- 19 4090 outputs, Flash predictions, P10-3 evidence predictions, full-BIRD A/O/R+5 outputs, and new BM25-128 missing cohort files included
- code license: Apache-2.0; per-question predictions/tables: CC BY-SA 4.0 (author selection)
- upstream BIRD/Spider/model terms are summarized in `UPSTREAM_NOTICES.md`; SQLite databases and model weights are not bundled

## Still required before the camera-ready submission

- Replace `UPSTREAM_NOTICES.md` with the exact upstream license texts for the versions used, and confirm institutional/legal requirements.
- Publish the repository at a stable URL and record the URL in the paper's data/code availability statement.
- After publication, run `scripts/verify_artifact.py`, `scripts/build_manifest.py --verify`, and a final post-release download/checksum acceptance.

## Post-release clean-clone check

- Fresh clone of tag `v0.1.0-rc7`, new virtual environment, CPU only.
- `verify_artifact.py`: PASS, 166 checks.
- `build_manifest.py --verify`: PASS, 1,833 files, before and after rebuilding the main table.
- `rebuild_key_results.py`: 16 rows; no repository diff remained.
- Logs: `acceptance_logs/2026-12-23_rc7/`.
