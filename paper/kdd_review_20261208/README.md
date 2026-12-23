# English KDD review draft

Compile `paper-kdd-en.tex` from this directory with Tectonic or XeLaTeX and
BibTeX. The draft uses the ACM review class in anonymous double-column mode.
The supplementary figures use the adjacent December 6 source directory.

The latest main figure uses all three generators.

```sh
python3 ../../scripts/rebuild_exact_dose.py \
  --scores ../../derived/exact_dose_20261206/paired_scores.csv \
  --include-llama --output-dir "$FIGURE_OUTPUT"
```

Compare `$FIGURE_OUTPUT/exact_dose_main_figure.png` with `figure-main.png`.
[The SQL-access reanalysis](../../experiments/09_Visible_Scope_Appendix/README.md)
documents the scorer, holdout prompt and cache checks.
[The reading note](WRITING_REFERENCES.md) points to two KDD papers and their
relevant sections. The graduation method and its offline demonstration are
recorded in [the thesis prototype](../../thesis_method_20261208/README.md).
