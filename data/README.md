# Data included and excluded

Included:

- frozen intervention JSONL files inside `experiments/`;
- BIRD/Spider public question and schema metadata used by the archived runs;
- the frozen GRAST ranking, schema graph, and historical E3 variant input in `frozen_inputs/`;
- input hashes recorded by each experiment.

Not included:

- BIRD SQLite database files;
- Spider SQLite database files;
- model weights.

These large or separately licensed assets must be obtained from their official upstream sources. Their local locations belong in `private_paths.env`, which is ignored by Git.

