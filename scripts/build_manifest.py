#!/usr/bin/env python3
"""Create or verify the package-level SHA-256 manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "ARTIFACT_MANIFEST.json"
SUMS = ROOT / "SHA256SUMS.txt"
EXCLUDED = {"ARTIFACT_MANIFEST.json", "SHA256SUMS.txt", ".DS_Store"}
IGNORED_PARTS = {".git", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache", ".ipynb_checkpoints"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def records() -> list[dict]:
    output = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or (path.parent == ROOT and path.name in EXCLUDED) or path.is_relative_to(ROOT / "visible-schema-pairs/results") or path.is_relative_to(ROOT / "visible-schema-pairs/toy") or any(part in IGNORED_PARTS for part in path.parts):
            continue
        relative = path.relative_to(ROOT).as_posix()
        output.append({"path": relative, "size_bytes": path.stat().st_size, "sha256": sha256(path)})
    return output


def verify() -> int:
    if not MANIFEST.is_file():
        print("ARTIFACT_MANIFEST.json is missing", file=sys.stderr)
        return 1
    old = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    new = records()
    if old != new:
        old_by_path = {x["path"]: x for x in old}
        new_by_path = {x["path"]: x for x in new}
        print(json.dumps({
            "status": "FAIL",
            "missing": sorted(set(old_by_path) - set(new_by_path)),
            "added": sorted(set(new_by_path) - set(old_by_path)),
            "changed": sorted(p for p in set(old_by_path) & set(new_by_path) if old_by_path[p] != new_by_path[p]),
        }, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"status": "PASS", "files": len(new)}, indent=2))
    return 0


def build() -> int:
    items = records()
    manifest = {
        "artifact": "VisibleSchema Pairs and historical experiment archive",
        "manifest_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "file_count": len(items),
        "total_size_bytes": sum(item["size_bytes"] for item in items),
        "files": items,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SUMS.write_text("".join(f"{item['sha256']}  {item['path']}\n" for item in items), encoding="utf-8")
    print(json.dumps({"status": "BUILT", "files": len(items), "total_size_bytes": manifest["total_size_bytes"]}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    return verify() if args.verify else build()


if __name__ == "__main__":
    sys.exit(main())

