#!/usr/bin/env bash
# One explicit production stage per invocation. No timer and no background jobs.
# Frozen 72 recipe for the verified local Blender / OIDN / CUDA combination.
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$1
shift
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MALLOC_ARENA_MAX=3
PY=${PY:-.geo/bin/python}
POST=${POST:-scratch/recon/bin/python}
v=xiasha72
raw=renders/$v-sky-3840
frames=renders/$v-post-3840
review=scratch/film70
movie="output/$v-sky/HDU Through the Lens - $v - 3840.mp4"
recipe=(
    "$v" --width 3840 --samples 32 --out "$raw"
    --denoise-device GPU --tile-size 4096 --oidn-300
    --shot-samples 10=34 15=34 17=34 18=36 20=36 21=36
)
if [[ "$stage" != post && $# -gt 0 ]]; then
    echo "Only post takes optional shot numbers." >&2
    exit 2
fi
case "$stage" in
    render)
        "$PY" scripts/oidn_budget.py --check
        "$PY" -u scripts/produce_sky.py "${recipe[@]}" --batch 48
        ;;
    render-compact)
        "$PY" scripts/oidn_budget.py --check
        "$PY" scripts/worker_memory.py "$PY" -u scripts/produce_sky.py "${recipe[@]}" \
            --threads 4 --batch 12 --ram 9900M --swap 5000M
        ;;
    status)
        "$PY" scripts/production_report.py "$raw"
        ;;
    verify)
        "$PY" -u scripts/produce_sky.py "${recipe[@]}" --verify
        "$PY" scripts/production_report.py "$raw" --archive
        ;;
    post)
        subset=()
        mode=(--archive)
        if (( $# )); then
            subset=(--shots "$@")
            mode=()
        fi
        PYTHONPATH=scripts "$PY" - "$raw" "$@" <<'CHECK'
import json,sys
from pathlib import Path
from campus_edit import edit
from produce_sky import digest,clean_times
raw=Path(sys.argv[1])
scene=json.loads((raw/"source.json").read_text())
assert scene["revision"]=="xiasha72" and scene["width"]==3840
assert digest(scene["scene"])==scene["sha256"]
records=json.loads((raw/"frames.json").read_text())
shots=list(edit())
indices=list(map(int,sys.argv[2:])) or list(range(1,len(shots)+1))
assert len(indices)==len(set(indices))
logs={}
for i in indices:
    assert 1<=i<=len(shots)
    shot=shots[i-1]
    for f in range(shot["first"],shot["last"]+1):
        row=records[str(f)]
        batch=row["batch"]
        if batch not in logs:
            logs[batch]=clean_times(raw/"batches"/batch,scene)
        assert logs[batch][str(f)]==row["seconds"] and digest(raw/f"{f}.png")==row["sha256"]
print("COMPLETE SHOTS",indices)
CHECK
        "$POST" -u scripts/stabilize_light.py "$raw" "$frames" --threads 3 "${subset[@]}"
        "$POST" -u scripts/compare_light.py "$raw" "$frames" "$review/matched72" --threads 2 "${subset[@]}" "${mode[@]}"
        "$POST" -u scripts/verify_detail.py "$raw" "$frames" "$review/detail72" "${subset[@]}" "${mode[@]}"
        ;;
    encode)
        "$PY" -u scripts/conform_sky.py "$raw" "$frames"
        ;;
    signal)
        "$PY" -u scripts/check_signal.py "$v" 3840
        "$POST" -u scripts/temporal.py "$movie" "data/metadata/$v-stability.json" --edit sky --width 640
        ;;
    timeline)
        for method in movie frames; do
            suffix=
            if [[ "$method" == frames ]]; then suffix=-frames; fi
            file="scenes/$v-cut$suffix.blend"
            flags=("$v" --method "$method" --width 3840)
            if [[ ! -e $file ]]; then
                blender -b --factory-startup -t 5 --python-exit-code 1 -P scripts/cutting_room.py -- "${flags[@]}"
            fi
            blender -b --factory-startup -t 5 "$file" --python-exit-code 1 \
                -P scripts/cutting_room.py -- "${flags[@]}" --verify --gallery "$review/vse-${method}72-native"
        done
        "$PY" scripts/inspect_edit.py "$v" "$review/vse-movie72-native" "$review/vse-frames72-native" --width 3840
        ;;
    sphere-test)
        # Never run a second Cycles task alongside the film.
        "$PY" -u scripts/sky_spheres.py --trial --oidn-300 --batch 1 --threads 3 --only \
            OneShade OneHall EastGate StudySeat TakeYourMarks-Set TakeYourMarks-Go \
            VineGate Ripples-Blue WinterAvenue-Winter WinterLibrary-Snow
        "$PY" -u scripts/sky_tour.py --trial
        ;;
    spheres)
        # Release the entire dependency graph before changing weather.
        "$PY" -u scripts/sky_spheres.py --oidn-300 --batch 1 --threads 3
        "$PY" -u scripts/sky_spheres.py --oidn-300 --verify
        "$PY" -u scripts/sky_tour.py
        ;;
    book)
        "$PY" -u scripts/sky_book.py "$v" --width 3840
        "$PY" scripts/verify_stage.py "$v"
        ;;
    inspect)
        # Original private reference workspace only.
        "$PY" -u scripts/sky_book.py "$v" --width 3840 --inspect
        "$PY" scripts/verify_stage.py "$v"
        "$PY" scripts/compare_sky.py
        ;;
    *)
        echo 'usage: scripts/sky72.sh {render|render-compact|status|verify|post [shots...]|encode|signal|timeline|sphere-test|spheres|book|inspect}' >&2
        exit 2
        ;;
esac
