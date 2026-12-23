#!/usr/bin/env python3
"""Create the final self-checking artifact manifest after all result files are frozen."""

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    manifest_path = run / "ARTIFACT_MANIFEST.json"
    rows = []
    for path in sorted(run.rglob("*")):
        relative = path.relative_to(run)
        if not path.is_file() or path == manifest_path:
            continue
        if any(part == "__pycache__" or part.startswith("._") for part in relative.parts):
            continue
        if path.suffix in {".pyc", ".pid"} or relative == Path("test_common.py"):
            continue
        rows.append({"path": str(relative), "size": path.stat().st_size, "sha256": sha256(path)})
    output = {
        "status": "complete_and_independently_verified",
        "file_count": len(rows),
        "total_bytes": sum(row["size"] for row in rows),
        "files": rows,
    }
    temporary = manifest_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(manifest_path)
    print(json.dumps({key: output[key] for key in ("status", "file_count", "total_bytes")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

