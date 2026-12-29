#!/usr/bin/env bash
# One complete 4 s shot. This revision never writes to a full-film frame tree.
# No installed timer. Repeat a stage to resume the verified batches.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 1 ]]
PY=${PY:-.geo/bin/python}
POST=${POST:-scratch/recon/bin/python}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MALLOC_ARENA_MAX=3
v=xiasha73
raw=scratch/$v-arbor-3840-s96-host
post=renders/$v-arbor-post-3840
study=scratch/$v-arbor-study
# The previous 4K take reached 10,002 MiB of memory and 5,751 MiB of
# swap in separate batches. Leave headroom while bounding each worker.
opt=(--threads 4 --batch 12 --ram 10500M --swap 6750M
     --device OPTIX --denoise-device GPU --tile-size 4096 --oidn-300)
settings=("$v" --width 3840 --samples 96 --out "$raw" "${opt[@]}" --trial 57417:57512
          --host-composite --threads 3 --batch 6 --retries 1)
case $1 in
  sample)
     for n in 34 96; do
        "$PY" scripts/worker_memory.py "$PY" -u scripts/produce_sky.py "$v" \
          --width 1920 --samples "$n" --out "$study/s$n" "${opt[@]}" \
          --trial 57417:57417 57447:57451 57464:57464 57512:57512
     done
     "$POST" -u scripts/vine_sampling.py
     ;;
  check-grade)
     "$PY" scripts/worker_memory.py "$PY" -u scripts/produce_sky.py "$v" \
          --width 1920 --samples 96 --out "$study/host" "${opt[@]}" \
          --host-composite --threads 3 --retries 0 --trial 57417:57417 57449:57449
     ;;
  pilot|render)
     "$PY" scripts/verify_stage.py --study "$v"
     "$PY" scripts/vine_movie.py --check-track
     if [[ $1 == pilot ]];then
        settings+=(--batch 1 --first-batch --retries 0)
     fi
     "$PY" scripts/worker_memory.py "$PY" -u scripts/produce_sky.py "${settings[@]}"
     ;;
  verify)
     "$PY" -u scripts/produce_sky.py "${settings[@]}" --verify
     ;;
  post)
     "$PY" -u scripts/produce_sky.py "${settings[@]}" --verify
     "$POST" -u scripts/stabilize_light.py "$raw" "$post" --threads 3 --shots 15
     "$POST" -u scripts/compare_light.py "$raw" "$post" "$study/matched" --threads 2 --pilot
     "$POST" -u scripts/verify_detail.py "$raw" "$post" "$study/detail" --shots 15
     ;;
  encode)
     "$PY" -u scripts/vine_movie.py
     ;;
  readback)
     "$PY" -u scripts/vine_movie.py --verify
     ;;
  *) echo 'Use sample, check-grade, pilot, render, verify, post, encode or readback' >&2; exit 2 ;;
esac
