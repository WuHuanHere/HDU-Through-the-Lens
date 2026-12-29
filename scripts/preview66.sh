#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
. .geo/bin/activate 2>/dev/null || true
python scripts/feature_master66.py --width "${WIDTH:-1152}" --samples "${SAMPLES:-24}" --out "${OUT:-renders/xiasha66-feature-1152-s24}"
python scripts/verify_movie66.py "${OUT:-renders/xiasha66-feature-1152-s24}" --width "${WIDTH:-1152}" --out data/metadata/xiasha66-preview.json
