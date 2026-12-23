"""Cross-check full Spider dev predictions with the original Spider evaluator.

The evaluator copy changes only SQLite connection safety and TEXT decoding.
Its SQL parser and execution-result comparison are unchanged.
"""
import contextlib
import hashlib
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
SPIDER = STUDY.parents[2] / "spider"
DEV = json.loads((SPIDER / "dev.json").read_text(encoding="utf-8"))
FAMILIES = ("oracle", "add5", "add10", "add20", "add50", "drop1", "drop2", "drop4")
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def patched_evaluator():
    original = (HERE / "evaluation.py").read_text(encoding="utf-8")
    needle = "    conn = sqlite3.connect(db)\n    cursor = conn.cursor()\n    try:\n        cursor.execute(p_str)"
    replacement = (
        "    conn = sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True)\n"
        "    conn.text_factory = bytes\n"
        "    conn.execute('PRAGMA query_only=ON')\n"
        "    cursor = conn.cursor()\n"
        "    try:\n"
        "        cursor.execute(p_str)"
    )
    if original.count(needle) != 1:
        raise ValueError("Official evaluator source has changed")
    future = "from __future__ import print_function\n"
    if original.count(future) != 1:
        raise ValueError("Official evaluator future import has changed")
    patched = original.replace(future, future + "from pathlib import Path\n", 1).replace(needle, replacement, 1)
    path = HERE / "evaluation_readonly.py"
    path.write_text(patched, encoding="utf-8")
    sys.path.insert(0, str(HERE))
    importlib.invalidate_caches()
    module = importlib.import_module("evaluation_readonly")
    return module, hashlib.sha256(original.encode()).hexdigest(), hashlib.sha256(patched.encode()).hexdigest()


def prediction_file(model, family):
    by_id = {r["variant_id"]: r for r in jsonl(STUDY / "predictions" / f"{model}.jsonl")}
    assert len(by_id) == 1034 * len(FAMILIES)
    path = HERE / "inputs" / f"{model}_{family}.txt"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        for index, row in enumerate(DEV):
            variant = by_id[f"q{index:04d}__{family}"]
            assert row["db_id"] == variant["db_id"]
            sql = (variant["predicted_sql"] or "BAD_SQL").replace("\n", " ").replace("\r", " ").replace("\t", " ")
            stream.write(f"{sql}\t{row['db_id']}\n")
    return path


def run_one(evaluator, model, family, gold_file):
    path = HERE / "scores" / f"{model}_{family}.json"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        rows = json.loads(path.read_text())
        assert len(rows) == len(DEV)
        return
    pred_file = gold_file if model == "gold" else prediction_file(model, family)
    captured = []
    original = evaluator.eval_exec_match

    def capture(*args):
        try:
            value = bool(original(*args))
        except Exception:
            value = False
        captured.append(int(value))
        return value

    evaluator.eval_exec_match = capture
    log = HERE / "scores" / f"{model}_{family}.log"
    try:
        with log.open("w") as stream, contextlib.redirect_stdout(stream):
            evaluator.evaluate(str(gold_file), str(pred_file), str(SPIDER / "database"), "exec",
                               evaluator.build_foreign_key_map_from_json(str(SPIDER / "tables.json")))
    finally:
        evaluator.eval_exec_match = original
    assert len(captured) == len(DEV), (model, family, len(captured), len(DEV))
    path.write_text(json.dumps(captured) + "\n")
    print(f"{model}/{family}: {sum(captured)}/{len(captured)}", flush=True)


def summarize(source_sha, patched_sha):
    report = {"source_commit": "b7b5b8c890cd30e35427348bb9eb8c6d1350ca7c",
              "source_sha256": source_sha, "readonly_patch_sha256": patched_sha,
              "gold_self": json.loads((HERE / "scores/gold_oracle.json").read_text()),
              "models": {}}
    assert len(report["gold_self"]) == 1034
    for model in MODELS:
        report["models"][model] = {}
        base = json.loads((HERE / "scores" / f"{model}_oracle.json").read_text())
        for family in FAMILIES:
            arm = json.loads((HERE / "scores" / f"{model}_{family}.json").read_text())
            report["models"][model][family] = {
                "n": 1034, "correct": sum(arm),
                "ex_pct": 100 * sum(arm) / 1034,
                "delta_pp": 100 * (sum(arm) - sum(base)) / 1034,
                "wins": sum(a > b for a, b in zip(arm, base)),
                "losses": sum(a < b for a, b in zip(arm, base)),
            }
    (HERE / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("official Spider implementation summary written", flush=True)


def main():
    evaluator, source_sha, patched_sha = patched_evaluator()
    gold_file = SPIDER / "dev_gold.sql"
    run_one(evaluator, "gold", "oracle", gold_file)
    for model in MODELS:
        for family in FAMILIES:
            run_one(evaluator, model, family, gold_file)
    summarize(source_sha, patched_sha)


if __name__ == "__main__":
    main()
