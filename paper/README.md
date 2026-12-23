# Manuscript snapshot

This folder contains the Chinese manuscript snapshot that was current when the artifact was assembled, its rendered PDF, and the Python builder used to generate the document.

Rebuild the editable manuscript from the package root with:

```bash
python3 -m pip install -r paper/requirements.txt
python3 paper/build_schema_analysis_paper_ccfb_zh.py
```

The builder now resolves every result figure relative to the package and writes generated assets under `paper/generated/`; no author-machine path is required. `build_schema_analysis_paper.py` is the helper snapshot imported by the main builder.

The manuscript is included for internal traceability. Before double-blind release, remove author metadata and verify that every reported number still matches `docs/PAPER_TO_ARTIFACT_MAP.md` and the regenerated `derived/key_results.csv`.

## November 30 manuscript with targeted repair

After installing the requirements above, run from the package root:

```bash
python3 paper/build_repair_manuscript_20261130.py --output /tmp/bird-paper-20261130.docx
```

The builder uses the November 11 DOCX in this folder and the frozen results under `experiments/07_Targeted_Repair_Followup/results/unified_recheck/` and `experiments/07_Targeted_Repair_Followup/fresh_holdout_20261124/unified_recheck/`. The two directories contain the per-question scores, summaries, and trigger analyses for Tables 18–19. Rebuilding the document requires no inference or database execution.

