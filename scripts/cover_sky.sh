#!/usr/bin/env bash
# Independent still cameras in the saved master. No external images or typography.
set -euo pipefail
cd "$(dirname "$0")/.."
v=$1
[[ "$v" =~ ^xiasha[0-9]+$ ]] && (( 10#${v:6} >= 72 )) || exit 2
out="renders/$v/cover"
PY=${PY:-.geo/bin/python}
mode=${2:-CPU}
if (( 10#${v:6} >= 74 )); then
    exec "$PY" -u scripts/cover_plates.py "$v" --mode="$mode"
fi
launcher=()
case "$mode" in
    --oidn-300)
        "$PY" scripts/oidn_budget.py --check
        launcher=(env "LD_LIBRARY_PATH=$PWD/scratch/oidn-2.5.1-rt300/lib")
        device=GPU ;;
    GPU|CPU) device=$mode ;;
    *) echo 'use CPU, GPU or --oidn-300' >&2; exit 2 ;;
esac
mkdir -p "$out"
"$PY" - "$v" "$out" "$device" "$mode" <<'PY'
import json,hashlib,sys
from pathlib import Path
v,folder=sys.argv[1],Path(sys.argv[2])
with Path("scenes",v+".blend").open("rb") as f:
    sig=hashlib.file_digest(f,"sha256").hexdigest()
assert sig==json.loads(Path(f"data/metadata/{v}-flight.json").read_text())["scene_sha256"]
stamp=folder/"source.json"
spec=dict(revision=v,scene_sha256=sig,width=3840,samples=128,denoise_device=sys.argv[3],tile_size=4096,
          render_sha256=hashlib.sha256(Path("scripts/render.py").read_bytes()).hexdigest(),
          blue=["Ripples","BellLight"],
          winter=["WinterGarden","WinterLibrary"],winter_frame=57338)
if sys.argv[4] == "--oidn-300":
    sys.path.insert(0,"scripts")
    from oidn_budget import checked
    spec["oidn_budget"]=checked()
if stamp.exists():
    assert spec==json.loads(stamp.read_text())
else:
    assert not list(folder.iterdir())
    stamp.write_text(json.dumps(spec,indent=2)+"\n")
PY
still() {
    local scene=$1
    shift
    local work
    if [[ -s $out/${@: -2:1}.png && -s $out/${@: -1}.png ]]; then
        echo "Already present $scene"
        return
    fi
    work=$(mktemp -d "scratch/$v-cover-$scene-XXXXXX")
    echo "$(date -Iseconds) $*"
    "${launcher[@]}" blender -b --factory-startup -t 6 "scenes/$v.blend" --python-exit-code 1 -P scripts/render.py -- \
        --width 3840 --samples 128 --device OPTIX --denoise-device "$device" --tile-size 4096 --out "$work" "$@" 2>&1 | tee "$work/blender.log"
    grep -qx "DENOISE $device" "$work/blender.log"
    grep -qx "TILE 4096" "$work/blender.log"
    grep -q "^DEVICE OPTIX " "$work/blender.log"
    if [[ $mode == --oidn-300 ]]; then
        test "$(grep -cx 'HDU OIDN RT 300 MB' "$work/blender.log")" -ge 3
    fi
    "$PY" - "$work" "$out" "$scene" <<'PY'
from pathlib import Path
import json,sys
from PIL import Image
work,out,scene = Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,"scripts")
from produce_sky import render_errors
bad=render_errors((work/"blender.log").read_text(errors="replace").splitlines())
if bad:
    raise RuntimeError((str(work),bad))
names=json.loads((out/"source.json").read_text())[scene]
for cam in names:
    with Image.open(work/(cam+".png")) as im:
        assert im.size==(3840,2160) and im.mode=="RGB"
        im.load()
        assert all(y-x>60 for x,y in im.getextrema())
for cam in names:
    dest=out/(cam+".png")
    src=work/dest.name
    if dest.exists():
        assert dest.read_bytes()==src.read_bytes(),dest
    else:
        src.replace(dest)
PY
}
still blue --weather blue --cameras Ripples BellLight
still winter --calendar-frame 57338 --cameras WinterGarden WinterLibrary
"$PY" - "$out" <<'PY'
import json,hashlib,sys
from pathlib import Path
from PIL import Image
out=Path(sys.argv[1])
spec=json.loads((out/"source.json").read_text())
for cam in spec["blue"]+spec["winter"]:
    path=out/(cam+".png")
    with Image.open(path) as im:
        assert im.size==(3840,2160) and im.mode=="RGB"
        im.load()
        assert all(y-x>60 for x,y in im.getextrema())
    print(path,hashlib.sha256(path.read_bytes()).hexdigest())
print("STILLS OK")
PY
