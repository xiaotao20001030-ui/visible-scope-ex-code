# Known limitations

1. Model weights and SQLite databases are not bundled. A full generation/scoring rerun requires separately licensed upstream assets.
2. Original experiment scripts preserve the server directory layout. Frozen variants and outputs are portable, but full regeneration requires path adaptation.
3. BIRD dev is a public evaluation set. It must not be described as an unseen test set.
4. The two primary Qwen models are 0.6B and 1.5B; Llama-3.2-3B provides cross-family evidence but does not establish behavior for large or commercial models.
5. Random distractors are weaker than semantically hard distractors. Both are included and must be discussed separately.
6. The existing missing-column audit is conditioned on selected model-question pairs and cannot support a global prevalence estimate.
7. A full two-annotator schema-faithful EX study with Cohen's kappa and hidden-column denial has not yet been run.
8. E3 and deletion-only pruning show no stable benefit under the frozen settings; these are negative results rather than new methods.

