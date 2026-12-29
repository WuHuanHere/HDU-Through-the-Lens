#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
render_view() {
  blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/render.py -- --width 960 --samples 8 "$@"
}
render_view --out "renders/$v/weather" --indices 1001 1002 1003 1004 1005 1006 1007 1008
render_view --out "renders/$v/walk" --indices 1101 1770 2950 4350 5460 6980 8220 9820 10500 11400 13000 14800 16300 17200 19000 20000 21800 23200 24653
render_view --weather rain --out "renders/$v/rain" --cameras Gateway Vines CoverLow
render_view --weather after --out "renders/$v/after" --cameras CoverLow Cover Vines Lake
