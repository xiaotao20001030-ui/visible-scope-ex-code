# KDD review draft sources

`paper-followup.tex` is the English anonymous review draft.
`paper-zh-followup.tex` is the Chinese reading copy in the same two-column layout.

Build with Tectonic:

```sh
tectonic -X compile paper-followup.tex
tectonic -X compile paper-zh-followup.tex
```

The Chinese copy currently uses the macOS Arial Unicode font through XeCJK.
On another system, set the XeCJK main and sans font paths to a locally available
Chinese OpenType or TrueType font before compiling that copy.

Figure 1 uses `figure-3.png`, which is regenerated exactly by the score-based
instructions in [the follow-up reproduction guide](../../docs/EXACT_DOSE_FOLLOWUP.md).
The companion tables are generated in `derived/exact_dose_20261206`.
