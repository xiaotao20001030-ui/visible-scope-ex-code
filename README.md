# Visible-Scope Execution Accuracy

This repository contains the source code accompanying *Omission Is Not Cheap: Hidden-Schema Leakage Masks Asymmetric Error Costs in Budgeted Schema Selection*. It contains a read-only SQLite auditor, a synthetic demonstration, unit tests, and scripts that analyze paired execution outcomes.

## Run the demonstration

Use Python 3.13 and run from the repository root. Use a new demo directory each time.

~~~sh
python3 audit/toy.py demo
python3 audit/visible_scope.py demo/toy.sqlite demo/cases.jsonl
(cd audit && python3 -m unittest -v test_visible_scope)
~~~

The synthetic explicit-join prediction passes both metrics. The hidden-filter prediction agrees with the reference result under ordinary execution and fails the visibility check. The wrong-answer prediction fails ordinary execution and receives no visibility credit.

## Reproduce the paper tables with the companion archive

The frozen benchmark-derived outcomes and expected table fragments are distributed separately from this source-only checkout. With the complete companion artifact, run its bundled bash reproduce.sh. It creates an isolated environment with NumPy 2.5.5 and checks its generated tables against the manuscript fragments. This repository alone can run the SQLite example and tests. It does not contain the data needed to generate the paper tables.

The analysis uses BIRD dev and Spider 1.0 dev. This checkout includes neither benchmark databases nor model weights. It does not contain the authors' draft or the experiment archives. Source code is visible here. A separate license grant has not been specified.
