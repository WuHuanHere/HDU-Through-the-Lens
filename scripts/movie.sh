#!/usr/bin/env bash
# Render part or all of the editable cut. Each quality setting owns a separate cache.
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
width="${WIDTH:-1920}"
samples="${SAMPLES:-12}"
frames=$(PYTHONPATH=scripts "${PY:-.geo/bin/python}" -c 'from reel import total;print(total)')
folder="renders/${v}-${width}-s${samples}"
mkdir -p "$folder"
sha256sum "scenes/$v.blend" > "$folder/check.tmp"
if [[ -f "$folder/source.sha256" ]]; then
  cmp "$folder/source.sha256" "$folder/check.tmp" || { echo 'Different project, choose a new revision'; exit 1; }
fi
mv "$folder/check.tmp" "$folder/source.sha256"
blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/render.py -- --samples "$samples" --width "$width" --out "$folder" --frames "${2:-1}" "${3:-$frames}"
