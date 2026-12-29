#!/usr/bin/env bash
# Separate Cycles review of the main edit. Never copied into the feature.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?revision}
[[ "$v" =~ ^xiasha([0-9]+)$ ]] && (( 10#${BASH_REMATCH[1]} >= 70 )) || exit 2
e=$((10#${BASH_REMATCH[1]}))
root=renders/$v/sky-watch
PY=${PY:-.geo/bin/python}
render_review() {
    local folder=$1
    shift
    blender -b --factory-startup -t 6 "scenes/$v.blend" --python-exit-code 1 -P scripts/render.py -- --out "$root/$folder" "$@"
}
# The street and campus share the same calendar. Flat stills do not overwrite timeline markers in the file.
render_review snow --width 1440 --samples 20 --calendar-frame 57338 --cameras SnowBranch WinterAvenue SnowWake WinterLibrary WinterGarden
if (( e >= 71 ));then
    render_review rooms --width 1440 --samples 26 --weather sun --cameras SecondLights SecondSashes
    render_review dusk --width 1280 --samples 24 --weather blue --cameras BellLight Ripples Afterglow LightAcross SouthLights SecondLights
fi
mapfile -t frames < <(PYTHONPATH=scripts "$PY" - <<'PY'
from campus_edit import edit
from collections import defaultdict
groups = defaultdict(set)
extra = (56747,56782,56791,56905,56916,56969,57178,57206,57262,57276,57287,57292,
         57299,57306,57314,57321,57338,57436,57489,57685,57693,57698,57708,57718,57727,57734,57746,57777)
for s in edit():
    a,b = s["first"],s["last"]
    groups[s["weather"]].update([a,(a+b)//2,b,*(j for j in extra if a<=j<=b)])
for frames in groups.values():
    for j in sorted(frames):
        print(j)
PY
)
(( ${#frames[@]} >= 63 ))
render_review edit --width 1104 --samples 15 --indices "${frames[@]}"
render_review details --width 1392 --samples 19 --weather sun --cameras StudySeat GardenReaders VineGate VineRows EastNumber EastFlight EastGate EastGateBack EastSchool StartBlock TrackBend
echo "REVIEW $v ${#frames[@]} movie samples + independent views"
