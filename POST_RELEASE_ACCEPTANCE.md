# Clean-clone acceptance (2026-12-23)

Performed from freshly cloned tag `v0.1.0-rc7` into a new directory and a new Python virtual environment. Logs are under `acceptance_logs/2026-12-23_rc7/`.

```bash
git clone --branch v0.1.0-rc7 --depth 1 git@github.com:xiaotao20001030-ui/visible-scope-ex-code.git
python3 -m venv .venv && . .venv/bin/activate
python3 scripts/verify_artifact.py
python3 scripts/build_manifest.py --verify
python3 scripts/rebuild_key_results.py
python3 scripts/build_manifest.py --verify
```

Results:

- `verify_artifact.py`: PASS, 166 checks, 0 failures
- `build_manifest.py --verify` before and after the rebuild: PASS, 1,833 files
- `rebuild_key_results.py`: wrote 16 rows; `git diff` remained empty
- No model service or GPU was used; the clean-clone acceptance used CPU only.

The release tag is `v0.1.0-rc7`. A Zenodo DOI has not yet been attached; it requires the author to enable the GitHub-Zenodo integration and publish a GitHub release.
