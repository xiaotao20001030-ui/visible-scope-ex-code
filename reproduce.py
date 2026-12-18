"""Recompute released paper tables from packaged per-question outcomes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
TABLE_NAMES = {
    "setup.tex": "Table 1: Panels and sample sizes",
    "counts.tex": "Table 2: Ordinary EX, scope EX, and leakage",
    "effects.tex": "Table 3: Paired contrasts and uncertainty",
    "controls.tex": "Table 4: Repair controls",
    "threats.tex": "Table 5: Threats to validity",
    "app-pairs.tex": "Table 6: BIRD transitions",
    "app-dose.tex": "Table 7: Nonsaturated dose grid",
    "app-spider.tex": "Table 8: Spider scorer comparison",
}
JOBS = [
    ("audit", ["-m", "unittest", "-q", "test_visible_scope"], (), None),
    ("audit/swap", ["reproduce.py", "--out", "summary.json"], ("summary.json",), None),
    ("dose", ["analyze.py"], ("means.csv", "contrasts.csv", "scope.csv", "leakage.csv", "crossings.csv", "saturation.csv"), None),
    ("scale", ["analyze.py"], ("means.csv", "contrasts.csv", "scope.csv", "leakage.csv", "between_models.csv"), None),
    ("spider", ["aggregate.py"], ("summary.csv", "summary.json"), None),
    ("leaks", ["aggregate.py"], ("summary.json",), None),
    ("spider/extra", ["aggregate.py", "--other", "../../leaks/exclusions.csv"], ("summary.json",), None),
    ("retrieval", ["summary.py"], ("curves.csv", "budget.csv"), None),
    ("controls", ["reproduce.py"], ("summary.json",), "summary.json"),
]

def verify_release():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected_hash in manifest["files"].items():
        with (ROOT / relative).open("rb") as stream:
            actual_hash = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual_hash != expected_hash:
            raise SystemExit(f"Release checksum mismatch: {relative}")

def run_job(work, folder, arguments, filenames, stdout_file):
    target = work / folder
    for name in filenames:
        (target / name).unlink(missing_ok=True)
    options = {"cwd": target, "check": True}
    command = [sys.executable, "-B", *arguments]
    if stdout_file:
        with (target / stdout_file).open("w", encoding="utf-8") as stream:
            subprocess.run(command, stdout=stream, **options)
    else:
        subprocess.run(command, **options)
    for name in filenames:
        if not (target / name).is_file():
            raise SystemExit(f"Reanalysis did not create {folder}/{name}")

def validate_outcomes(work):
    tables = work / "tables"
    tables.mkdir()
    subprocess.run(
        [sys.executable, "-B", str(work / "scripts/build_tables.py"), str(work)],
        cwd=tables, check=True,
    )
    for name, title in TABLE_NAMES.items():
        expected = (ROOT / "expected/tables" / name).read_bytes()
        if expected != (tables / name).read_bytes():
            raise SystemExit(f"Paper table differs from the archived version: {title}")
        print(f"PASS {title}", flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path.cwd() / "reproduced")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f"Output already exists. Use a new --out directory: {out}")
    verify_release()
    with tempfile.TemporaryDirectory(prefix="vs-ex-work-") as temporary:
        work = Path(temporary) / "artifact"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns("reproduced", "__pycache__", ".git"))
        for folder, cmd, filenames, stdout_file in JOBS:
            run_job(work, folder, cmd, filenames, stdout_file)
        validate_outcomes(work)
        out.mkdir(parents=True)
        shutil.copytree(work / "tables", out / "tables")
        for folder, _, files, _ in JOBS:
            for name in files:
                dest = out / "statistics" / folder / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(work / folder / name, dest)
        print(f"Reproduced {len(TABLE_NAMES)} paper tables in {out}")

if __name__ == "__main__":
    main()
