#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/reverse.py -P scripts/render.py -- --out "renders/$v/reverse" --width 896 --samples 7 --cameras GateBack GateSide LibraryBack LibrarySide DingNW DingEast GymBack GymSide Faculties East Wenyi Stands LakeEast Alley DormHigh Flat
