#!/usr/bin/env bash
# Optional clean extraction. Never replace a versioned snapshot in place.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.geo/bin/python}
mkdir -p data/processed scratch
"$PY" scripts/inputs.py >scratch/new-inputs.json
"$PY" scripts/extract.py
"$PY" scripts/distance.py
PYTHONPATH=scripts "$PY" -c 'from extract import process;process("xiasha",(120.33,30.31,120.346,30.325))'
