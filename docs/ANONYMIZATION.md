# Double-blind release checklist

This directory is the internal master artifact, not the final anonymous upload.

Before a double-blind CCF submission:

- remove `paper/` or replace it with the anonymous submitted PDF;
- remove personal names and local/server usernames from logs, frozen path keys, document metadata, and comments;
- replace absolute paths with placeholders such as `${BIRD_ROOT}` and `${MODEL_ROOT}`;
- exclude raw logs unless they are needed for a claim;
- retain hashes, seeds, model identifiers, protocol dates, and per-question predictions;
- check DOCX/PDF author metadata if office documents are included;
- add the selected software license and upstream notices;
- run `python3 scripts/verify_artifact.py` and regenerate `ARTIFACT_MANIFEST.json` after sanitization.

Do not silently alter numerical outputs while anonymizing. If path-bearing JSON keys are rewritten, recompute only the package-level manifest; keep the original frozen input hashes recorded inside the experiment files.

