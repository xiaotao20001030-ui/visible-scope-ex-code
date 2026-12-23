# E3 / pruning practical-equivalence protocol · 2026-11-10

This analysis reuses completed paired experiments; it does not rerun generation.
The equivalence margin is determined only from the earlier frozen column-order
noise experiment, without consulting the E3 or pruning estimates.

For each model, let the noise-resolution margin be the larger absolute endpoint
of the earlier order-shuffle paired-bootstrap 95% interval, rounded upward to
0.01 percentage point. This gives 1.50 pp for Qwen3-0.6B and 2.22 pp for
Qwen2.5-Coder-1.5B. A result is described as practically indistinguishable at
that pre-specified resolution only when its complete paired-bootstrap 95%
interval lies inside `[-margin, +margin]`.

This is a conservative 95%-interval containment rule, not a post-hoc null-
hypothesis test and not a claim that every effect inside the bound is
scientifically irrelevant. Reports include the largest improvement and harm
still compatible with each 95% interval.

