#!/usr/bin/env bash
# Isolated Linux diagnostic. Requires gamescope, the NVIDIA Vulkan ICD
# and an OptiX-capable device with Blender's preview DLSS support.
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
[[ "$v" =~ ^xiasha([0-9]+)$ ]]
(( 10#${BASH_REMATCH[1]}>=63 ))
test -f "scenes/$v-explore.blend"
mkdir -p "$PWD/scratch" "renders/$v"
dst="$PWD/renders/$v/viewport"
mkdir "$dst"
dir=$(mktemp -d "$PWD/scratch/dlss-window-XXXXXX")
trap 'rmdir "$dir" 2>/dev/null || :' EXIT
export XDG_RUNTIME_DIR="$dir" BLENDER_USER_CONFIG="$dir/config"
unset WAYLAND_DISPLAY DISPLAY
ulimit -c 0
host=()
if [[ -n "${HDU_DISPLAY_GPU:-}" ]]; then host=(--prefer-vk-device "$HDU_DISPLAY_GPU");fi
icd=${HDU_NVIDIA_ICD:-/usr/share/vulkan/icd.d/nvidia_icd.json}
test -f "$icd"
timeout 280s gamescope --backend headless "${host[@]}" --expose-wayland -w 1280 -h 768 -W 1280 -H 768 -- \
 env VK_DRIVER_FILES="$icd" blender --factory-startup --gpu-backend vulkan --no-window-focus --window-geometry 0 0 1280 768 \
 -t 4 --gpu-device 0 --gpu-device-no-fallback --debug-cycles "scenes/$v-explore.blend" --python-exit-code 1 \
 -P scripts/navigate.py -P scripts/viewport_probe.py -- "$dst" > "scratch/$v-viewport.log" 2>&1
grep -q 'Type: DLSS' "scratch/$v-viewport.log"
grep -q '^RR-DONE' "scratch/$v-viewport.log"
test "$(find "$dst" -type f -name '*.png' | wc -l)" = 3
