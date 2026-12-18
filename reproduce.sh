#!/usr/bin/env bash
set -euo pipefail
artifact_dir="$(cd -- "$(dirname -- "$0")" && pwd -P)"
python_executable="${PYTHON:-python3}"
"$python_executable" -I -c 'import sys; assert sys.version_info[:2] == (3, 13), "Use Python 3.13 or set PYTHON to its executable."'
venv_dir="$(mktemp -d "${TMPDIR:-/tmp}/vs-ex-venv.XXXXXXXX")"
trap '"$python_executable" -I -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$venv_dir"' EXIT
"$python_executable" -I -m venv "$venv_dir"
if [[ -n "${WHEELHOUSE:-}" ]]; then
  "$venv_dir/bin/python" -I -m pip --isolated install --disable-pip-version-check --no-cache-dir --only-binary=:all: --no-index --find-links "$WHEELHOUSE" -r "$artifact_dir/requirements.txt"
else
  "$venv_dir/bin/python" -I -m pip --isolated install --disable-pip-version-check --no-cache-dir --only-binary=:all: --index-url https://pypi.org/simple -r "$artifact_dir/requirements.txt"
fi
"$venv_dir/bin/python" -I "$artifact_dir/reproduce.py" "$@"
