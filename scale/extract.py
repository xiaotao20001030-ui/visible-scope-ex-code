#!/usr/bin/env python3
"""Join completed 7B labels to the 1.5B panel after checking all controlled inputs and score indices."""
import argparse
from pathlib import Path
import csv
import hashlib
import json

SMALL, LARGE = "qwen2_5_coder_1_5b", "qwen2_5_coder_7b"
ARMS = ("oracle", "add5", "hardadd5", "drop1")


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def records(p):
    with p.open(encoding="utf8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def write_csv(p, rows):
    with p.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--package-root", type=Path, required=True)
    args.add_argument("--run", type=Path, required=True)
    args.add_argument("--dose", type=Path, default=Path(__file__).resolve().parent.parent / "dose")
    args.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    a = args.parse_args()
    out, run = a.out, a.run
    out.mkdir(exist_ok=True, parents=True)
    core = a.package_root / "experiments/01_BIRD_Core_Dose_GRAST"
    hard = a.package_root / "experiments/02_Hard_Distractor"
    origin = load(a.dose / "sources.json")
    assert digest(a.dose / "items.csv") == origin["items_sha256"]
    with (a.dose / "items.csv").open(encoding="utf8") as f:
        small = [r for r in csv.DictReader(f) if r["model"] == SMALL and int(r["paired"])]
    ids = {r["question_id"]: r["db_id"] for r in small}
    runtime = load(run / "runtime.json")
    manifest = load(run / "manifest.json")
    assert len(ids) == len(small) == 761 and set(ids) == set(manifest["exact_question_ids"])
    assert runtime["variants_sha256"] == manifest["source_sha256"]["variants.jsonl"] == digest(run / "variants.jsonl")
    assert runtime["model_key"] == LARGE
    src = {}
    for p in (core / "dose.jsonl", hard / "hard.jsonl"):
        assert digest(p) == manifest["source_sha256"][p.name] == origin["archive_sha256"][str(p.relative_to(a.package_root))]
        for x in records(p):
            if x["question_id"] in ids and x["perturbation"]["family"] in ARMS:
                src[x["variant_id"]] = x
    frozen = list(records(run / "variants.jsonl"))
    assert len(frozen) == len(src) == 3044
    assert {x["variant_id"]:x for x in frozen} == src
    assert len({(x["question_id"],x["perturbation"]["family"]) for x in frozen}) == 3044
    for m, paths in ((SMALL,[core / "predictions/dose" / (SMALL+".jsonl"), hard / "predictions" / (SMALL+".jsonl")]),
                     (LARGE,[run / "predictions.jsonl"])):
        matched = {}
        for path in paths:
            if m == SMALL:
                assert digest(path) == origin["archive_sha256"][str(path.relative_to(a.package_root))]
            for r in records(path):
                if r["variant_id"] not in src:
                    assert m == SMALL
                    continue
                v = src[r["variant_id"]]
                assert r["model_key"] == m
                assert all(v[k] == r[k] for k in ("question_id", "db_id"))
                assert v["perturbation"]["family"] == r["family"]
                key = (r["question_id"],r["family"])
                assert key not in matched
                matched[key] = r
        assert len(matched) == 3044
    for script in (core / "generate.py", hard / "generate_hard.py", run / "generate_controlled.py"):
        t = script.read_text(encoding="utf8")
        for fragment in ("build_budget_prompt(", "enable_thinking=False", "SEED = 20261019",
                          'dtype="float16"', "temperature=0.0", "max_tokens=1024"):
            assert fragment in t
    results = {}
    summary = load(run / "summary_7b.json")
    for metric in ("ordinary","visible"):
        scores = load(run / (metric+".json"))
        assert scores["n"] == 761 and scores["model"] == LARGE
        results[metric] = scores["families"]
        for arm in ARMS:
            values = results[metric][arm]
            assert set(values) == set(ids) and set(values.values()) <= {0,1}
            assert sum(values.values()) == summary["families"][arm][metric+"_correct"]
    for arm in ARMS:
        path = run / "scores_official/official/controlled7b" / LARGE / arm
        dev = load(path / "dev.json")
        scores = load(path / "scores.json")
        submitted = load(path / "predict_dev.json")
        assert len(scores) == len(dev) == len(submitted) == 761
        assert set(str(line["question_id"]) for line in dev) == set(ids)
        for i,d in enumerate(dev):
            q = str(d["question_id"])
            assert ids[q] == d["db_id"]
            sql = (matched[q,arm]["predicted_sql"] or "").translate(str.maketrans("\n\t\r", "   "))
            assert submitted[str(i)] == sql + "\t----- bird -----\t" + ids[q]
            assert scores[i]["sql_idx"] == i and scores[i]["res"] == results["ordinary"][arm][q]
    hidden = []
    for e in load(run / "visible_exclusions.json"):
        assert not e["compile_error"] and (e["hidden_columns"] or e["hidden_tables"])
        assert ids[e["question_id"]] == e["db_id"]
        hidden.append(dict(model=LARGE, question_id=e["question_id"], db_id=e["db_id"], arm=e["family"],
                           compile_ok=1, hidden_columns=json.dumps(e["hidden_columns"]), hidden_tables=json.dumps(e["hidden_tables"])))
    exclusions = {(x["question_id"], x["arm"]) for x in hidden}
    assert len(exclusions) == len(hidden) == 278
    rows = []
    for ref in small:
        row = dict(ref)
        row.update(model=LARGE, random_input_tokens="", hard_input_tokens="")
        q = row["question_id"]
        for arm in ARMS:
            for metric in results:
                row[arm+"_"+metric] = results[metric][arm][q]
            assert row[arm+"_ordinary"] - row[arm+"_visible"] == int((q,arm) in exclusions)
        for arm in ("add10","add20","add50"):
            for metric in results:
                row[arm+"_"+metric] = ""
        rows.append(row)
    write_csv(out / "items.csv", rows)
    write_csv(out / "reference_1_5b.csv", small)
    write_csv(out / "hidden_reads.csv", hidden)
    runtime["model"] = Path(runtime["model"]).name
    meta = {"runtime":runtime, "matching_question_ids":761, "matching_variant_records":3044,
            "matching_submitted_sql_and_scores":3044, "source_sha256":manifest["source_sha256"],
            "score_inputs_sha256":{p.name:digest(p) for p in [run / k for k in
              ("predictions.jsonl","ordinary.json","visible.json","summary_7b.json","visible_exclusions.json","score_7b.py","generate_controlled.py")]},
            "output_sha256":{f:digest(out/f) for f in ("items.csv","reference_1_5b.csv","hidden_reads.csv")}}
    (out / "sources.json").write_text(json.dumps(meta, sort_keys=True, indent=2) + "\n", encoding="utf8")
    print("Verified 3,044 input records and 3,044 official score rows. Matched all 278 exclusions.")


if __name__ == "__main__":
    main()
