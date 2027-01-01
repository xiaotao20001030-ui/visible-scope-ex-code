# CPU verification and manuscript numbering

An independent Linux host downloaded the supplement at commit `331caf0aacb6d73910bba835f0b72ff02d23fca5` anonymously. It matched both outputs byte for byte and checked 2,264 compilation records on 20 Spider databases. The original run log calls these outputs Tables 2 and 5. The earlier Spider supplement calls them Tables 6 and 4. The 18-page manuscript cites them as Tables 2 and 10, respectively.

| Verified output | SHA-256 | Manuscript table |
|---|---|---|
| `fixed_cap_counts.csv` | `6e54398382453c944b75bffe562c28dfcfdb8c9d4d2889efcd2fb88b55ac4073` | 2 |
| `ranker_contrasts.csv` | `62c731a5dfa84d93651e2637ae7b0a566391a366a4327a7247b4ca6c4779aa42` | 10 |

This documentation revision preserves the inputs, released predictions, scores and verification scripts used for that run.

The [complete mapping](README.md#table-numbering) links v1.2 outputs 2–6 to Table 2, Figure 7, Table 3, Table 10 and Table 11, respectively. The two verified CSVs supplement the BIRD-only results. The original log and versioned archive retain their historical labels.
