#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python scripts/score66.py --out audio/through-66
python scripts/feature_master66.py --full --width 3840 --samples "${SAMPLES:-64}" --out renders/xiasha66-feature-3840-s64
