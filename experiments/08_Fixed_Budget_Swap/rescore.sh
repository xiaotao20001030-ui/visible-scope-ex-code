#!/usr/bin/env bash
set -euo pipefail

work_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_base="$(cd "$1" && pwd)"
predictions="$(cd "$2" && pwd)"
output="$3"
python_cmd="${PYTHON_EXECUTABLE:-python3}"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$output"
output="$(cd "$output" && pwd)"
db_copy="$(mktemp -d "${BIRD_SQLITE_STAGING_ROOT:-/dev/shm}/bird-fixed-budget.XXXXXX")"
database_root="$(cd "$source_base/../MINIDEV/dev_databases" && pwd)"

"$python_cmd" -u - "$predictions" "$database_root" "$db_copy" "$output" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

predictions, databases, stage, output = [Path(arg) for arg in sys.argv[1:]]
protocol = json.loads((predictions / "protocol.json").read_text(encoding="utf-8"))
for name, expected in protocol["databases_sha256"].items():
    filename = Path(name) / f"{name}.sqlite"
    dest = stage / filename
    dest.parent.mkdir(parents=True)
    shutil.copyfile(databases / filename, dest)
    fingerprint = sha256()
    with dest.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            fingerprint.update(block)
    assert fingerprint.hexdigest() == expected, filename
for pattern in ("protocol.json", "variants_*.json", "predictions_*.jsonl"):
    for path in predictions.glob(pattern):
        dest = output / path.name
        if dest.exists():
            assert dest.resolve() == path
        else:
            dest.symlink_to(path)
print(f"SQLite snapshots verified for {len(protocol['databases_sha256'])} databases", flush=True)
PY

driver=("$python_cmd" -u "$work_dir/run.py" --source-base "$source_base" --database-root "$db_copy" --output "$output")
"${driver[@]}" score qwen3_0_6b
"${driver[@]}" score qwen2_5_coder_1_5b
"${driver[@]}" summarize
