# Third-party snapshots

This directory stores the exact helper snapshots needed to audit the original run:

- `bird_evaluator/evaluation.py`: BIRD execution-evaluation source used to build the read-only adapter;
- `generation/generate_predictions.py`: exact server snapshot of the base generator imported by the prompt helper (SHA-256 `3d15b8a7cd96aea6fbe4a239b06ffdc69b06f1b03b2b1b2f5733d7f933ea21b1`);
- `generation/p3_generate_predictions.py`: prompt construction and SQL extraction helper used by the local generators.

The nested Spider directory under `experiments/01_BIRD_Core_Dose_GRAST/` contains the Spider evaluator snapshot actually used. These files remain subject to their upstream licenses and should not be relicensed as original project code.

