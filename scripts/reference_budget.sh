#!/usr/bin/env bash
# Bounded GPU denoising and full-precision host compositing for the 86
# calibrated views. All configuration is local to this invocation.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?edition}
shift
[[ "$v" =~ ^xiasha[0-9]+$ ]] && (( 10#${v:6} >= 74 )) || exit 2
PY=${PY:-.geo/bin/python}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MALLOC_ARENA_MAX=3
export HDU_BLENDER_NATIVE="$(command -v blender)"
export HDU_LIB="$PWD/scratch/oidn-2.5.1-rt300/lib"
"$PY" scripts/oidn_budget.py --check >&2
test -f "$HDU_LIB/libOpenImageDenoise.so.2"
dir=$(mktemp -d "$PWD/scratch/calibrated-XXXXXXXX")
trap 'rm -f -- "$dir/blender"; rmdir -- "$dir"' EXIT
cat > "$dir/blender" <<'WORKER'
#!/bin/bash
set -euo pipefail
args=()
while (( $# )); do
 if [[ "$1" == -P && ${2:-} == scripts/render.py ]]; then
  args+=(-P scripts/host_composite.py)
 fi
 args+=("$1")
 shift
done
export LD_LIBRARY_PATH="$HDU_LIB"
exec "$HDU_BLENDER_NATIVE" "${args[@]}"
WORKER
chmod 700 "$dir/blender"
export PATH="$dir:$PATH"

# First call uses the same isolated batch path as subsequent cameras. A
# failure leaves only a scratch directory, never a partly published PNG.
if (( $# == 0 )); then
    "$PY" scripts/worker_memory.py "$PY" - "$v" <<'PILOT'
import json,sys
from pathlib import Path
sys.path.insert(0,"scripts")
from resume_stills import digest,models,take
v=sys.argv[1]
out=Path("renders",v,"registration")
out.mkdir(exist_ok=True)
assert not out.is_symlink() and not any(out.iterdir())
scene=Path("scenes",v+"-explore.blend")
audit=json.loads(Path("data/metadata",scene.stem+"-flight.json").read_text())
assert not audit["issues"] and not scene.is_symlink()
assert digest(scene)==audit["scene_sha256"] and audit["revision"]==scene.stem
brief={"version":v,"scene":str(scene),"scene_sha256":audit["scene_sha256"]}
first="Gateway06"
size=models(int(v[6:]))["gateway"]["cameras"][first]["dimensions"]
take(out,{first:size},brief,[first],3,10500,7400)
PILOT
else
    "$PY" scripts/worker_memory.py "$PY" -u scripts/resume_stills.py "$v" "$@" \
        --batch "${HDU_REF_BATCH:-5}" --swap 7400
fi
