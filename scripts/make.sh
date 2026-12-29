#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p scratch scenes renders
revision="${1:?provide a version name}"
if [[ -e scenes/$revision.blend ]]; then echo 'Choose a new revision';exit 1;fi
PY=${PY:-.geo/bin/python}
"$PY" scripts/build.py "$@"
"$PY" scripts/font.py "$revision"
blender -b --factory-startup --python-exit-code 1 -P scripts/assemble.py -- "$revision"
blender -b --factory-startup "scenes/$revision.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$revision" --check
