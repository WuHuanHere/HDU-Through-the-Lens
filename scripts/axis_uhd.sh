#!/usr/bin/env bash
# Independent UHD excerpt. Run one stage at a time, after the feature render.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MALLOC_ARENA_MAX=3
py=${PY:-.geo/bin/python}
post=${POST:-scratch/recon/bin/python}
worker=("$py" scripts/worker_memory.py "$py" -u scripts/axis_uhd.py)
case ${1:?stage required} in
    plan)
        "$py" scripts/axis_uhd.py --pilot --plan
        "$py" scripts/axis_uhd.py --plan ;;
    pilot)
        "${worker[@]}" --pilot
        "$py" scripts/axis_uhd.py --pilot --verify ;;
    first) "${worker[@]}" --first-batch ;;
    render) "${worker[@]}" ;;
    small-batch) "${worker[@]}" --batch 2 ;;
    status)
        "$py" scripts/production_report.py renders/xiasha76-axis-3840 ;;
    verify)
        "$py" scripts/axis_uhd.py --verify ;;
    post)
        "$py" scripts/axis_uhd.py --verify
        "$post" -u scripts/axis_uhd_finish.py post ;;
    encode|check)
        "$py" -u scripts/axis_uhd_finish.py "$1" ;;
    readback)
        "$py" -u scripts/axis_uhd_finish.py verify ;;
    *) echo "Use plan, pilot, first, render, small-batch, status, verify, post, encode, readback or check" >&2
       exit 2 ;;
esac
