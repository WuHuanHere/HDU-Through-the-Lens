#!/usr/bin/env bash
# Repeatable diagnostics. Never save the master files or reuse a render across revisions.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?revision such as xiasha19}
[[ "$v" =~ ^xiasha([0-9]+)$ ]]
e=$((10#${BASH_REMATCH[1]}))
PY=${PY:-.geo/bin/python}
mkdir -p scratch
failed="scratch/$v-check-failures.txt"
: > "$failed"
run_blender_check() {
 local file="$1" script="$2"
 shift 2
 if ! blender -b --factory-startup -t 4 "scenes/$file.blend" --python-exit-code 1 -P "scripts/$script.py" "$@";then
   echo "$file $script $*" >>"$failed"
 fi
}
(
 run_blender_check "$v" fingerprint
 run_blender_check "$v-explore" fingerprint
 if (( e==76 )); then
   run_blender_check "$v" check_axis
   run_blender_check "$v-explore" check_axis
 fi
 if (( e>=74 )); then
   run_blender_check "$v" check_porch
   run_blender_check "$v-explore" check_porch
 fi
 if (( e>=73 )); then
   run_blender_check "$v" check_vine
   run_blender_check "$v-explore" check_vine
 fi
 if ((e>=69));then
   run_blender_check "$v" check_stone
   run_blender_check "$v-explore" check_stone
 fi
 if ((e>=67));then
   run_blender_check "$v" check_flight
   run_blender_check "$v-explore" check_flight
 fi
 if ((e>=71));then
   run_blender_check "$v" check_classroom
   run_blender_check "$v" check_race
   run_blender_check "$v" check_year
   run_blender_check "$v-explore" check_year
 fi
 if ((e>=43));then
   run_blender_check "$v" check_finishes
   run_blender_check "$v-explore" check_finishes
 fi
 if ((e>=47));then
   run_blender_check "$v" check_leaves
   run_blender_check "$v-explore" check_leaves
 fi
 if ((e>=63));then run_blender_check "$v-explore" check_feature;run_blender_check "$v-explore" check_green;fi
 if ((e>=62));then run_blender_check "$v-explore" check_athletics;fi
 if ((e>=61));then run_blender_check "$v-explore" check_east;fi
 if ((e>=58));then run_blender_check "$v-explore" check_xincheng;fi
 if ((e>=57));then run_blender_check "$v-explore" check_xinzhi -- --flowering;fi
 if ((e>=55));then run_blender_check "$v-explore" check_xinzhi;fi
 if ((e>=52));then run_blender_check "$v-explore" check_xinli;fi
 if ((e>=50));then run_blender_check "$v-explore" check_xinyi;fi
 if ((e>=48));then run_blender_check "$v-explore" check_garden;fi
 run_blender_check "$v-explore" check_registration
 run_blender_check "$v-explore" clearance
 if ((e>=17));then
   if ((e==17));then "$PY" scripts/orchid.py;fi
   run_blender_check "$v-explore" check_hill
 fi
 if ((e>=18));then run_blender_check "$v-explore" check_commute;fi
 if ((e>=21));then
   "$PY" scripts/plaza.py
   run_blender_check "$v-explore" check_forum
 fi
 if (( e>=24 ));then run_blender_check "$v-explore" check_rooms;fi
 if (( e>=27 ));then run_blender_check "$v-explore" check_xuelin;fi
 if (( e>=28 ));then run_blender_check "$v-explore" check_skyline;fi
 if (( e>=29 ));then run_blender_check "$v-explore" check_district;fi
 if (( e>=30 ));then
    run_blender_check "$v-explore" check_xinyuan
    "$PY" scripts/outer_clearance.py "$v"
 fi
 if ((e>=32));then run_blender_check "$v-explore" check_dining;fi
 if ((e>=33));then run_blender_check "$v-explore" check_markings;fi
 if ((e>=34));then run_blender_check "$v-explore" check_xinda;fi
 if ((e>=36));then run_blender_check "$v-explore" check_student;fi
 if ((e>=40));then run_blender_check "$v-explore" check_jinsha;fi
 if ((e>=44));then run_blender_check "$v-explore" check_xinren;fi
 if ((e>=39));then run_blender_check "$v-explore" check_xinbo;fi
 if ((e>=38));then run_blender_check "$v-explore" check_fleet;fi
 # Position export verifies the reopened explore-file digest against its
 # flight audit. Run it after that audit, never before the first full pass.
 if (( e==76 )) && [[ ! -e "data/metadata/$v-positions.json" ]]; then
   run_blender_check "$v-explore" navigate -P scripts/check_navigation.py -- --export-positions
 else
   run_blender_check "$v-explore" navigate -P scripts/check_navigation.py
 fi
) >"scratch/$v-assets.log" 2>&1
run_blender_check "$v-explore" audit >"scratch/$v-east.log" 2>&1
run_blender_check "$v-explore" audit -- --west >"scratch/$v-west.log" 2>&1
if (( e>=72 )); then
  scripts/check_shutter.sh "$v" >"scratch/$v-shutter.log" 2>&1
fi
if [[ "${HDU_QA:-gallery}" == study ]] || (( e>=72 ));then
  scripts/study.sh "$v" >"scratch/$v-gallery.log" 2>&1
  opts=(--study)
  if (( e>=72 )) && [[ "${HDU_QA:-study}" == gallery ]]; then
    scripts/reference_sky.sh "$v" >>"scratch/$v-gallery.log" 2>&1
    "$PY" scripts/sky_book.py "$v" --draft
  fi
else
  scripts/gallery.sh "$v" >"scratch/$v-gallery.log" 2>&1
  opts=()
fi

if [[ -s "$failed" ]];then
  echo "Failed Blender checks (see individual logs)" >&2
  cat "$failed" >&2
  exit 1
fi
"$PY" scripts/verify_stage.py "${opts[@]}" "$v"
