"""Audit whether the one-column omission also removes the table from the prompt."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main():
    variants = defaultdict(dict)
    for row in jsonl(ROOT / "dose.jsonl"):
        variants[row["question_id"]][row["perturbation"]["family"]] = row
    results = json.loads((ROOT / "results/dose_per_question.json").read_text())
    labels = {r["question_id"]: r for r in json.loads((ROOT / "split_and_labels.json").read_text())}
    report = {"n": len(variants), "models": {}}
    for model, arms in results.items():
        eligible = []
        for qid, conditions in variants.items():
            before = {name.split(".", 1)[0].lower() for name in conditions["oracle"]["schema_columns"]}
            after = {name.split(".", 1)[0].lower() for name in conditions["drop1"]["schema_columns"]}
            exact_add5 = conditions["add5"]["actual"] == 5
            eligible.append((qid, bool(before - after), exact_add5))
        groups = {
            "all": [qid for qid, _, _ in eligible],
            "no_table_removed": [qid for qid, removed, _ in eligible if not removed],
            "table_removed": [qid for qid, removed, _ in eligible if removed],
            "no_table_removed_and_exact_add5": [
                qid for qid, removed, exact in eligible if not removed and exact],
        }
        model_report = {}
        for name, qids in groups.items():
            if not qids:
                continue
            oracle = np.asarray([arms["oracle"][q] for q in qids])
            add = np.asarray([arms["add5"][q] for q in qids])
            drop = np.asarray([arms["drop1"][q] for q in qids])
            rng = np.random.default_rng(20261106)
            direct = add - drop
            boot = rng.choice(direct, size=(4000, len(direct))).mean(axis=1)
            model_report[name] = {
                "n": len(qids),
                "add5_delta_pp": 100 * float((add - oracle).mean()),
                "drop1_delta_pp": 100 * float((drop - oracle).mean()),
                "add5_minus_drop1_pp": 100 * float(direct.mean()),
                "add5_minus_drop1_ci95_pp": (100 * np.quantile(boot, [.025, .975])).tolist(),
            }
        qids = groups["no_table_removed_and_exact_add5"]
        by_db = defaultdict(list)
        for qid in qids:
            by_db[labels[qid]["db_id"]].append(arms["add5"][qid] - arms["drop1"][qid])
        model_report["by_database"] = {db: {
            "n": len(vals), "add5_minus_drop1_pp": 100 * sum(vals) / len(vals)}
            for db, vals in sorted(by_db.items())}
        report["models"][model] = model_report
    out = ROOT / "results/dose_validity_audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(out.read_text())


if __name__ == "__main__":
    main()
