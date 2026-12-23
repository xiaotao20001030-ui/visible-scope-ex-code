# Planned extension: schema-faithful execution accuracy

**Status: planned, not completed.** No result in this document may be cited as existing evidence.

The proposed extension asks whether official execution accuracy overestimates answerability after a column is hidden. A complete version should include:

1. a frozen population (all relevant pairs, not only officially correct cases);
2. two independent human annotations for the selected 194 model-question pairs or an explicitly justified larger population;
3. a written annotation guide and Cohen's kappa before adjudication;
4. a schema-faithful EX metric that marks a candidate as non-faithful if SQLite authorizer events show a read from any hidden column;
5. an official-EX versus schema-faithful-EX comparison by model and hidden-column role;
6. a constrained execution or decoding condition that denies hidden-column reads, with explicit handling of aliases, views, `SELECT *`, correlated subqueries, and virtual `rowid` columns;
7. prevalence with a clearly defined denominator and paired/database-cluster uncertainty intervals;
8. separate reporting of direct hidden-column leakage, verified alternative SQL, unresolved structural alternatives, and ordinary generation failure.

The current `experiments/03_Missing_Column_Audit/` supplies useful seed cases and a limited constructive search, but it does not satisfy items 1–7 above.

