#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The archived working copies each carry only their own explorer.
edition=${1:-xiasha76}
if (( $# == 0 )); then
    for candidate in xiasha76 xiasha74 xiasha73 xiasha72; do
        if [[ -s scenes/$candidate-explore.blend ]]; then
            edition=$candidate
            break
        fi
    done
fi
if [[ ! $edition =~ ^[[:alnum:]_-]+$ || ! -s scenes/$edition-explore.blend ]]; then
    printf 'Missing campus explorer: %s\n' "$edition" >&2
    exit 1
fi
panels=(--python scripts/navigate.py)
if [[ "$edition" == xiasha76 && -r data/metadata/buildings-xiasha76.csv ]]; then
    panels+=(--python scripts/building_select76.py)
fi
exec blender "scenes/$edition-explore.blend" "${panels[@]}"
