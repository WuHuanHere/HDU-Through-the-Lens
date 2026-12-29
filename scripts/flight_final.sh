#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
. .geo/bin/activate 2>/dev/null || true
. .geo/bin/python scripts/conform_flight.py
PYTHONPATH=scripts .geo/bin/python scripts/verify_flight.py renders/xiasha67-flight-1920-s24 --movie "output/HDU Through the Lens - xiasha67 - 1920.mp4" --out data/metadata/xiasha67-film.json
