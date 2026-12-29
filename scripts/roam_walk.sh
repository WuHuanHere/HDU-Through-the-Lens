#!/usr/bin/env bash
# Finite operations on one edition. Each capture uses its own name and folder.
set -euo pipefail
cd "$(dirname "$0")/.."
export HDU_WALK_EDITION=${1:?use 73, 74 or 76, then the stages to run}
[[ $HDU_WALK_EDITION == 73 || $HDU_WALK_EDITION == 74 || $HDU_WALK_EDITION == 76 ]] && (( $# > 1 )) || exit 2
shift
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MALLOC_ARENA_MAX=3
PY=${PY:-.geo/bin/python}
v=xiasha$HDU_WALK_EDITION
base=scratch/web$HDU_WALK_EDITION
[[ ! -L $base ]]
save_profile() {
    [[ $HDU_WALK_EDITION == 76 ]] || return 0
    "$PY" - "$base/leaves.json" "data/metadata/$v-web.json" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

source, report = map(Path, sys.argv[1:])
if not __debug__ or source.is_symlink() or report.is_symlink():
    raise SystemExit("Use checked Python and the original reports")
payload = source.read_bytes()
profile, web = json.loads(payload), json.loads(report.read_bytes())
assert profile["revision"] == web["edition"] + "-explore"
assert all(profile[k] == web[k] for k in ("frame", "scene_sha256", "capture"))
assert len(profile["meshes"]) == 10 and len(profile["azimuth_elevation_degrees"]) == 6
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h
           for p, h in profile["source"].items())
target = report.with_stem(report.stem + "-leaves")
assert not target.is_symlink()
if target.exists():
    assert target.read_bytes() == payload, "Different leaf profile already archived"
else:
    with target.open("xb") as out:
        out.write(payload)
print("LEAVES VERIFIED", target, web["capture"]["arrays_sha256"])
PY
}
for stage in "$@"; do
    printf '%s %s %s\n' "$v" "$stage" "$(date -u -Iseconds)"
    case "$stage" in
        capture)
            blender -b --factory-startup -t 4 "scenes/$v-explore.blend" \
                --python-exit-code 1 -P scripts/roam_capture.py ;;
        navigation)
            blender -b --factory-startup -t 4 "scenes/$v-explore.blend" \
                --python-exit-code 1 -P scripts/navigate.py -P scripts/check_navigation.py ;;
        profile)
            "$PY" -u scripts/roam_profile.py --save "$base/leaves.json" ;;
        pilot)
            "$PY" -u scripts/roam_ambient.py --pilot ;;
        light)
            "$PY" -u scripts/roam_ambient.py
            "$PY" -u scripts/roam_ambient.py --verify ;;
        stairs)
            [[ $HDU_WALK_EDITION == 74 || $HDU_WALK_EDITION == 76 ]]
            "$PY" -u scripts/roam_steps.py ;;
        build)
            "$PY" -u scripts/roam.py build ;;
        preview)
            "$PY" -u scripts/roam.py preview
            node --max-old-space-size=384 scripts/audit_roam.cjs \
                "$base/day/walk.html" "$base/day/check.json" ;;
        replay)
            [[ $HDU_WALK_EDITION == 73 ]]
            "$PY" -u scripts/roam.py replay ;;
        export)
            "$PY" -u scripts/roam.py export
            cmp "$base/day/walk.html" "output/HDU-walk-$v.html"
            cmp "$base/day/check.json" "data/metadata/$v-web.json"
            save_profile ;;
        save-profile)
            [[ $HDU_WALK_EDITION == 76 ]]
            save_profile ;;
        verify)
            "$PY" -u scripts/roam.py verify
            node --max-old-space-size=384 scripts/audit_roam.cjs ;;
        *) echo "choose capture, navigation, profile, pilot, light, stairs, build, preview, replay, export, save-profile or verify" >&2
            exit 2 ;;
    esac
done
