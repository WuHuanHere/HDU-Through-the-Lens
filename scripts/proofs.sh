#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
PY=${PY:-.geo/bin/python}
mapfile -t frames < <(PYTHONPATH=scripts "$PY" -c 'from reel import cuts;print(*[j for _,_,a,b,*_ in cuts() for j in (a,(a+b)//2,b)],sep="\n")')
blender -b --factory-startup scenes/"$v".blend --python-exit-code 1 -P scripts/render.py -- --samples 6 --width 800 --out "renders/$v" --indices "${frames[@]}" 1101 1770 2950 5460 9820 13000 20000
