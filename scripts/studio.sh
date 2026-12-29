#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
PY=${PY:-.geo/bin/python}
"$PY" scripts/routes.py "$v"
if [[ "$v" == xiasha76 ]]; then
  "$PY" scripts/axis_audio.py
  exec blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/studio.py
fi
PYTHONPATH=scripts "$PY" -c 'from finish import master; from pathlib import Path; master(Path("audio/through-01"))'
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && (( 10#${BASH_REMATCH[1]}>=63 ));then
  "$PY" scripts/score_dawn.py --check-or-build
fi
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && (( 10#${BASH_REMATCH[1]}>=70 )); then
  "$PY" scripts/score_sky.py --check-or-build
elif [[ "$v" =~ ^xiasha([0-9]+)$ ]] && (( 10#${BASH_REMATCH[1]}>=68 )); then
  "$PY" scripts/score_rise.py --check-or-build
fi
blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/studio.py
