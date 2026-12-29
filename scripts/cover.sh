#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && (( 10#${BASH_REMATCH[1]} >= 65 ));then
  exec "${PY:-.geo/bin/python}" scripts/poster.py "$v"
fi
mkdir -p output
blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$v/cover-4k" --width 3840 --samples 64 --weather after --cameras CoverLow
ffmpeg -v error -n -i "renders/$v/cover-4k/CoverLow.png" -vf "ass=docs/cover.ass" -frames:v 1 -update 1 "output/HDU Through the Lens - $v - cover.png"
