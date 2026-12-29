#!/usr/bin/env bash
# Camera calibration is performed on a reopened scene by check_registration.py.
# The named stills retain the matching sensor framing and original study dimensions.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?revision}
[[ "$v" =~ ^xiasha([0-9]+)$ ]] || exit 2
e=$((10#${BASH_REMATCH[1]}))
PY=${PY:-.geo/bin/python}
mapfile -t views < <(PYTHONPATH=scripts "$PY" -c "from studies import models;[print(k) for st in models($e).values() for k in st['cameras']]")
(( ${#views[@]} > 0 ))
for ((i=0; i<${#views[@]}; i+=30));do
    blender -b --factory-startup -t 6 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$v/registration" --samples 24 --cameras "${views[@]:i:30}"
done
echo "CALIBRATED STILLS $v ${#views[@]}"
