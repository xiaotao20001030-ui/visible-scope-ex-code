# Frozen protocol (2026-11-18, before second-pass generation)

## Research question

Can a small, evidence-gated schema adjustment rescue genuine GRAST retrieval failures
without turning more initially correct SQL predictions into incorrect ones?

## Frozen data and split

- Dataset: the same 1,534-question public BIRD development set used by E1--E11.
- Initial schema: the already frozen `grast256` variant.
- Development/report split: the already frozen, stratified A/B split in
  `experiments/01_BIRD_Core_Dose_GRAST/split_and_labels.json`.
- Controlled pilot population: questions for which at least one physical gold column is
  absent from GRAST@256. This produces 118 A questions and 125 B questions.
- Split A may be used once to select the gate threshold. Split B must not be inspected for
  threshold or prompt changes.

The population definition uses gold physical reads only for offline experimental
conditioning. It is never available to the repair controller or the language model.

## Frozen models and decoding

- Qwen3-0.6B;
- Qwen2.5-Coder-1.5B-Instruct;
- temperature 0, seed 20261019, maximum 1,024 generated tokens;
- the historical first-pass `grast256` prediction is reused exactly;
- no API model and no 7B model.

## Controller inputs and leakage barrier

Allowed at inference time:

- question and supplied evidence;
- visible GRAST@256 schema and full GRAST ranking;
- first-pass generated SQL;
- SQLite catalog metadata;
- read-only SQLite compile/execution feedback.

Forbidden at inference time:

- gold SQL, gold columns, gold result rows, official correctness, EX labels;
- any rule that equates successful execution with a correct answer;
- any threshold derived from the earlier random add/drop mean effects.

The controller treats execution success only as “no database error.” It may still patch a
successfully executed SQL when question/SQL/schema evidence indicates a missing column.

## Frozen schema operation

- Common second-pass maximum schema budget: 320 tokens, measured with the same local
  GRAST-SQL-0.6B-BIRD-Reranker tokenizer used to construct GRAST@256.
- Patch width: at most four non-visible columns.
- `expand`: next non-visible columns in the frozen GRAST ranking.
- `always_patch`: prioritize (1) physical hidden-column reads made by the first SQL,
  (2) a column resolved from a SQLite missing-column error, and (3) lexical evidence from
  the question, evidence and first SQL; fill unused slots by frozen GRAST rank.
- If additions exceed 320 tokens, remove the lowest-ranked unprotected visible columns.
  First-SQL physical reads, primary keys and newly added columns are protected. At least one
  visible column per table is retained.
- `retry` retains the original schema unchanged.

## Frozen gate and selection rule

Structural evidence (a physical hidden-column read or a resolved missing-column error)
always opens the gate. Otherwise the maximum lexical candidate score is compared with this
preregistered grid:

`0.25, 0.40, 0.55, 0.70, 0.85, 1.01`

The lexical candidate score is fixed before generation as
`0.70 * question/evidence overlap + 0.20 * first-SQL overlap + 0.10 * rank prior`,
where the rank prior is `1 / (1 + zero_based_GRAST_rank / 10)`. This prevents a column name
merely copied into the first SQL from opening the gate by itself.

A single model-shared threshold is selected on pooled split-A model-question pairs by:

1. highest official EX of the gated output;
2. then fewer correct-to-wrong flips relative to the first pass;
3. then lower patch rate;
4. then the larger threshold.

For each pair, the gated output is the `always_patch` second-pass prediction if the gate
opens, otherwise the `retry` second-pass prediction. Split B is reported only after the
threshold file is written.

## Frozen outcomes

Primary on split B:

- ordinary EX change from the historical first pass;
- wrong-to-right rescues and right-to-wrong harms;
- net flips (rescues minus harms);
- database-cluster bootstrap 95% confidence interval;
- visible-schema-faithful EX, defined as ordinary correctness with no physical hidden
  column read recorded by SQLite's authorizer.

Secondary:

- patch rate, added/removed columns and actual schema tokens;
- compile/execution feedback categories;
- results by model and pooled across models.

No claim of general improvement is made unless split B shows a stable positive net effect.

## Pre-generation validation note

The first label-free input validation found that an earlier draft used the concatenated
question and first SQL for a max-overlap score, causing 466/486 model-question scores to
equal 1.0. Both model processes were stopped while still loading and before any prediction
row was written. The weighted formula above was then frozen. No split-B correctness result
or generated second-pass SQL was inspected during this correction.

