#!/usr/bin/env bash
# Shared D13 and full-film recipe. A trial can never supply master frames.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MALLOC_ARENA_MAX=3
stage=${1:?stage required}
shift
PY=${PY:-.geo/bin/python}
POST=${POST:-scratch/recon/bin/python}
v=xiasha76
raw=renders/$v-sky-1920
frames=renders/$v-post-1920
review=scratch/$v-validation
movie="output/$v-sky/HDU Through the Lens - $v - 1920.mp4"
recipe=(
    "$v" --width 1920 --samples 48
    --denoise-device GPU --tile-size 4096 --oidn-300 --host-composite
    --shot-samples 8=52 10=56 11=64 12=56 13=72 15=56 17=56 18=56 20=56 21=56
)
if [[ "$stage" != post && $# -gt 0 ]]; then
    echo "Only post takes optional shot numbers." >&2
    exit 2
fi
case "$stage" in
    qa)
        HDU_QA=study "$PY" scripts/axis_workers.py bash scripts/qa.sh "$v"
        "$PY" scripts/study_record.py "$v" "scratch/$v-gallery.log" --study-only
        ;;
    views)
        # Each small group has its own exit status, denoiser log and checksums.
        # Keep every earlier pass for a verified resume after a worker failure.
        logdir="scratch/$v-view-logs"
        mkdir -p "$logdir"
        shopt -s nullglob
        logs=("$logdir"/pass-*.log)
        images=(renders/"$v"/registration/*.png)
        if ! (( ${#images[@]} )); then
            pilot=$(mktemp "$logdir/pass-$(date +%s%N)-XXXXXX.log")
            bash scripts/reference_budget.sh "$v" >"$pilot" 2>&1
            logs+=("$pilot")
        fi
        if (( ${#images[@]} < 86 )); then
            next=$(mktemp "$logdir/pass-$(date +%s%N)-XXXXXX.log")
            bash scripts/reference_budget.sh "$v" "${logs[@]}" >"$next" 2>&1
            logs+=("$next")
        fi
        "$PY" scripts/resume_stills.py "$v" "${logs[@]}" --inspect
        "$PY" scripts/study_record.py "$v" "scratch/$v-gallery.log" "${logs[@]}"
        "$PY" scripts/reference_receipt.py "$v" "${logs[@]}"
        "$PY" scripts/reference_receipt.py "$v" --check
        "$PY" scripts/verify_stage.py --study "$v"
        ;;
    pilot|pilot-verify)
        dir=scratch/$v-shutter-study
        flags=()
        if [[ "$stage" == pilot-verify ]]; then flags=(--verify); fi
        "$PY" scripts/worker_memory.py "$PY" -u scripts/axis_render.py "${recipe[@]}" --out "$dir" \
            --trial 57153:57153 57233:57241 57280:57280 57335:57337 --threads 4 --batch 9 \
            --ram 10500M --swap 7400M "${flags[@]}"
        if [[ "$stage" == pilot-verify ]]; then "$POST" scripts/axis_probe.py; fi
        ;;
    covers)
        mkdir -p "$PWD/scratch/$v-cover-tiles"
        TMPDIR="$PWD/scratch/$v-cover-tiles" "$PY" scripts/worker_memory.py \
            bash scripts/cover_sky.sh "$v" --cpu-oidn-300
        ;;
    render|small-batch|first)
        "$PY" scripts/verify_stage.py --study "$v"
        "$PY" scripts/oidn_budget.py --check
        batch=32; extra=()
        if [[ "$stage" == small-batch ]]; then batch=8; fi
        if [[ "$stage" == first ]]; then batch=12; extra=(--first-batch); fi
        "$PY" scripts/worker_memory.py "$PY" -u scripts/axis_render.py "${recipe[@]}" --out "$raw" \
            --threads 4 --batch "$batch" --ram 10500M --swap 7400M "${extra[@]}"
        ;;
    status)
        "$PY" scripts/production_report.py "$raw"
        ;;
    verify)
        "$PY" -u scripts/axis_render.py "${recipe[@]}" --out "$raw" --verify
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
from axis_edit import edit
from produce_sky import digest,clean_times
raw=Path(sys.argv[1])
scene=json.loads((raw/"source.json").read_text())
assert scene["revision"]=="xiasha76" and scene["width"]==1920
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
    *)
        echo 'usage: scripts/sky76.sh {qa|views|pilot|pilot-verify|covers|first|render|small-batch|status|verify|post [shots...]|encode|decode|signal|timeline}' >&2
        exit 2;;
esac
