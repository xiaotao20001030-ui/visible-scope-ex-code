# Evidence-Constrained Schema Repair

Open [the offline demonstration](demo.html) in a browser. Select one of four BIRD cases and choose a budget from 224, 256, 288, and 320 schema tokens. The demo shows the initial SQL, SQLite evidence, proposed column additions and evictions, and archived scores for first pass, feedback retry, ranked expansion, and targeted repair.

The accompanying English graduation thesis draft is in `method_chapter.tex` and `output/pdf/Graduation_Thesis_Method_Evidence_Constrained_Schema_Repair.pdf`. It connects the controlled measurements to the planner, defines the decisions and evaluation protocol, and describes the four demonstrable cases.

## Demonstration sequence

1. Choose BIRD 464 and leave the budget at 320 tokens. The planner adds `set_translations.translation` and retains the identical first SQL. The ranked expansion in the archive earns ordinary EX while visible-column EX remains zero.
2. Reduce the budget to 256 tokens. The planner retains the required read and evicts eligible lower-ranked original fields. The field list updates in the proposal panel.
3. Choose BIRD 826. A unique missing-column name leads to a single proposed generation request. The browser shows the request and the archived outcomes as distinct records.
4. Choose BIRD 668 and then 367 at 320 tokens. The original query is retained in both. The two historical cases illustrate the benefit and cost of retaining SQL, including a successful lexical rescue that this policy would forgo.

The planner runs read-only SQLite compilation and a budget check. The demonstration runs offline with precomputed prototype decisions and recorded benchmark scores. The retry operation is exposed as a request and awaits a generation adapter. The four traces are selected for illustration. A benchmark estimate for the new controller remains an evaluation task.

## Rebuild the bundled demonstration

From this directory, use Python 3.11 or later with the `tokenizers` package and the matching local BIRD SQLite snapshots. Supply the `tokenizer.json` file from the GRAST-SQL-0.6B-BIRD-Reranker runtime. The script checks the tokenizer and database hashes against the preserved experiment artifacts.

```sh
python3 build_demo.py --database-root /path/to/dev_databases \
  --tokenizer /path/to/grast/tokenizer.json
```

The single generated HTML file includes the templates and case data. The rebuild also uses the neighboring package's frozen GRAST rankings and schemas, SQLite catalog helpers, and Experiment 07 unified recheck scores.

Compile the thesis chapter with `tectonic -X compile method_chapter.tex`.
