#!/usr/bin/env bash
# First, middle and final frame of each shot. This directory is never an input to movie.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?revision}
[[ "$v" =~ ^xiasha([0-9]+)$ ]] && (( 10#${BASH_REMATCH[1]} >= 63 )) || exit 2
PY=${PY:-.geo/bin/python}
read -r -a frames <<<"$("$PY" scripts/feature.py --samples)"
(( ${#frames[@]}==63 ))
blender -b --factory-startup -t 6 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$v/story" --width 1152 --samples 14 --indices "${frames[@]}"
