#!/usr/bin/env bash
# Library and eastern grove edition. Explicit, finite stages. Never reuse a 72/73 frame.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MALLOC_ARENA_MAX=3
stage=${1:?choose a stage}
shift
PY=${PY:-.geo/bin/python}
POST=${POST:-scratch/recon/bin/python}
v=xiasha74
raw=renders/$v-sky-1920
frames=renders/$v-post-1920
review=scratch/$v-validation
movie="output/$v-sky/HDU Through the Lens - $v - 1920.mp4"
recipe=(
    "$v" --width 1920 --samples 48 --out "$raw"
    --denoise-device GPU --tile-size 4096 --oidn-300 --host-composite
    --shot-samples 8=52 10=56 11=64 12=56 15=56 17=56 18=56 20=56 21=56
)
if [[ "$stage" != post && $# -gt 0 ]]; then
    echo "Only post takes optional shot numbers." >&2
    exit 2
fi
case "$stage" in
    covers)
        mkdir -p "$PWD/scratch/$v-cover-tiles"
        TMPDIR="$PWD/scratch/$v-cover-tiles" "$PY" scripts/worker_memory.py \
            bash scripts/cover_sky.sh "$v" --cpu-oidn-300
        ;;
    render|small-batch|first)
        "$PY" scripts/verify_stage.py --study "$v"
        "$PY" scripts/oidn_budget.py --check
        "$PY" scripts/library_book.py --check
        batch=32; extra=()
        if [[ "$stage" == small-batch ]]; then batch=8; fi
        if [[ "$stage" == first ]]; then batch=12; extra=(--first-batch); fi
        "$PY" scripts/worker_memory.py "$PY" -u scripts/produce_sky.py "${recipe[@]}" \
            --threads 4 --batch "$batch" --ram 10500M --swap 7400M "${extra[@]}"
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
assert scene["revision"]=="xiasha74" and scene["width"]==1920
assert scene["compositor"]=="CPU FULL" and scene["height"]==1080
assert digest(scene["scene"])==scene["sha256"]
assert all(digest("scripts/"+k+".py")==h for k,h in scene["scripts"].items())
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
        "$POST" -u scripts/compare_light.py "$raw" "$frames" "$review/matched" --threads 2 "${subset[@]}" "${mode[@]}"
        "$POST" -u scripts/verify_detail.py "$raw" "$frames" "$review/detail" "${subset[@]}" "${mode[@]}"
        ;;
    encode|decode)
        flags=()
        if [[ "$stage" == decode ]]; then flags=(--verify); fi
        "$PY" -u scripts/conform_sky.py "$raw" "$frames" "${flags[@]}"
        ;;
    signal)
        "$PY" -u scripts/check_signal.py "$v" 1920
        "$POST" -u scripts/temporal.py "$movie" "data/metadata/$v-stability.json" --edit sky --width 640
        ;;
    pixels)
        "$PY" -u scripts/pixel_desk.py "$raw" --post "$frames" --preset campus
        ;;
    compare)
        "$PY" -u scripts/compare_sky.py "$v"
        ;;
    timeline)
        for method in movie frames; do
            suffix=
            if [[ "$method" == frames ]]; then suffix=-frames; fi
            file="scenes/$v-cut$suffix.blend"
            flags=("$v" --method "$method" --width 1920)
            if [[ ! -e $file ]]; then
                blender -b --factory-startup -t 5 --python-exit-code 1 -P scripts/cutting_room.py -- "${flags[@]}"
            fi
            blender -b --factory-startup -t 5 "$file" --python-exit-code 1 \
                -P scripts/cutting_room.py -- "${flags[@]}" --verify --gallery "$review/vse-$method"
        done
        "$PY" scripts/inspect_edit.py "$v" "$review/vse-movie" "$review/vse-frames" --width 1920
        ;;
    book|inspect)
        flags=()
        if [[ "$stage" == inspect ]]; then flags=(--inspect); fi
        "$PY" -u scripts/sky_book.py "$v" --width 1920 "${flags[@]}"
        "$PY" scripts/verify_stage.py "$v"
        ;;
    *)
        echo 'usage: scripts/sky74.sh {covers|first|render|small-batch|status|verify|post [shots...]|encode|decode|signal|pixels|compare|timeline|book|inspect}' >&2
        exit 2;;
esac
