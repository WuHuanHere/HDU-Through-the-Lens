#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?revision}
[[ "$v" =~ ^xiasha([0-9]+)$ ]]
folder="renders/$v/surface"
mkdir -p "$folder"
guard="$folder/inputs.sha256"
if test -e "$guard"; then sha256sum -c "$guard"; else sha256sum "scenes/$v-explore.blend" scripts/{lookdev.py,render.py,weather.py,daylight.py,radiance.py} > "$guard";fi
for phase in sun after;do
  cams=(AsphaltChip AsphaltEdge RoadLight RoadHead)
  if [[ "$phase" == sun ]];then cams+=(GroveSouth GroveHigh GroveBank LakeCover LakeCoverLow);fi
  blender -b --factory-startup -t 5 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/lookdev.py -P scripts/render.py -- --out "$folder/$phase" --width 1520 --samples 26 --weather "$phase" --cameras "${cams[@]}"
done
