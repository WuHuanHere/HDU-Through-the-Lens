#!/usr/bin/env bash
# Complete short-cut, reverse, walk and weather coverage for an iteration.
# Full chapters and the reprojection book are rebuilt separately by gallery.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?version}
scripts/proofs.sh "$v"
scripts/reverse.sh "$v"
blender -b --factory-startup -t 6 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$v/weather" --width 960 --samples 8 --indices 1001 1002 1003 1004 1005 1006 1007 1008
blender -b --factory-startup -t 6 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$v/explore" --width 960 --samples 8 --indices 26001 36300 39800 46410 47716
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && ((10#${BASH_REMATCH[1]}>=63)); then scripts/preview.sh "$v";fi
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && ((10#${BASH_REMATCH[1]}>=70)); then scripts/screen_sky.sh "$v";fi
