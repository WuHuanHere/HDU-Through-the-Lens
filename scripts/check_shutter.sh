#!/usr/bin/env bash
# Compare the timeline cut with the same camera held throughout the first exposure.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?revision}
[[ "$v" =~ ^xiasha([0-9]+)$ ]] && ((10#${BASH_REMATCH[1]}>=72)) || exit 2
PY=${PY:-.geo/bin/python}
mkdir -p scratch
root=$(mktemp -d "scratch/$v-shutter-XXXXXX")
echo "$(date -Iseconds) Opening shutter and contact check"
if [[ ! -s "data/metadata/$v-race.json" ]]; then blender -b --factory-startup -t 5 "scenes/$v.blend" --python-exit-code 1 -P scripts/check_race.py; fi
for method in timeline isolated;do
    before=()
    if [[ "$method" == isolated ]]; then
        before=(--python-expr 'import bpy; s=bpy.context.scene; [s.timeline_markers.remove(m) for m in list(s.timeline_markers)]; s.camera=s.objects["D17 Sprint"]')
    fi
    blender -b --factory-startup -t 6 "scenes/$v.blend" --python-exit-code 1 "${before[@]}" -P scripts/render.py -- --locked "$v" --width 1360 --samples 18 --device "${HDU_DEVICE:-OPTIX}" --frames 57585 57585 --out "$root/$method"
done
"$PY" - "$v" "$root" <<'PY'
import hashlib,json,sys
from pathlib import Path
from PIL import Image
import numpy as np
v,root=sys.argv[1],Path(sys.argv[2])
a,b=[np.asarray(Image.open(root/x/"57585.png")) for x in ("timeline","isolated")]
assert a.shape==b.shape==(765,1360,3)
diff=np.abs(a.astype("i2")-b)
r=dict(revision=v,frame=57585,spp=18,mode="RGB8",mean_abs=float(diff.mean()),maximum=int(diff.max()),p999=np.percentile(diff,99.9).item(),identical=bool(np.array_equal(a,b)),pixels_sha256=[hashlib.sha256(x.tobytes()).hexdigest() for x in (a,b)])
print(r)
assert r["mean_abs"] < 0.08 and r["p999"]<=2
Path(f"data/metadata/{v}-opening-shutter.json").write_text(json.dumps(r,indent=2)+"\n")
PY
echo "$(date -Iseconds) CONTACT AND CUT OK"
