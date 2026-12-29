#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
base=$PWD
mkdir -p scratch
PY=$(realpath --no-symlinks "${PY:-.geo/bin/python}")
folder=$(mktemp -d "$base/scratch/components-XXXXXX")
unzip -qq output/Courtyard-03.zip -d "$folder"
cd "$folder"
sha256sum --check --quiet SHA256SUMS
mv assets/library/Courtyard-03.blend original.blend
"$PY" scripts/components.py
blender -b --factory-startup --python-exit-code 1 -P scripts/library.py
blender -b --factory-startup assets/library/Courtyard-03.blend --python-exit-code 1 --python-expr "import bpy;assert sum(bool(o.asset_data) for o in bpy.data.objects)==22 and sum(bool(m.asset_data) for m in bpy.data.materials)==45;assert all(i.packed_file for i in bpy.data.images if i.source=='FILE');assert all(p.filepath.startswith('//../cache/') for i in bpy.data.images for p in i.packed_files);assert not any('osm' in o for o in bpy.data.objects)"
OPENBLAS_NUM_THREADS=1 "$PY" scripts/score.py --out scratch/check-audio
cmp scratch/check-audio/premix.wav audio/through-01/premix.wav
echo "STANDALONE KIT OK"
