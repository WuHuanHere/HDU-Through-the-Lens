"""Validate a portable Courtyard release and exercise its offline build in isolation."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = Path("assets/library/Courtyard-03.blend")
SOUND = Path("audio/through-01")
TEST = """
import bpy, pathlib
objects=[o for o in bpy.data.objects if o.asset_data]
materials=[m for m in bpy.data.materials if m.asset_data]
assert len(objects)==22 and len(materials)==45
assert bpy.context.scene.unit_settings.system=="METRIC"
assert not bpy.data.libraries
assert all(o.type=="MESH" and len(o.data.polygons)>0 for o in objects)
assert all(m.use_nodes for m in materials)
assert all(i.packed_file for i in bpy.data.images if i.source=="FILE")
assert all(p.filepath.startswith("//../cache/") for i in bpy.data.images for p in i.packed_files)
assert not any("osm" in o for o in bpy.data.objects)
assert not any(t.use_module for t in bpy.data.texts)
total=sum(len(o.data.vertices)for o in objects)
print("Courtyard",len(objects),"mesh assets",len(materials),"materials",total,"vertices")
"""


def audit(location):
    root = location.resolve()
    manifest = (root / "SHA256SUMS").read_text()
    verified = 0
    for line in manifest.splitlines():
        checksum, name = line.split("  ", 1)
        p = (root / name).resolve()
        if not p.is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest() != checksum:
            raise ValueError(name)
        verified += 1
    for record in json.loads((root / "data/metadata/surfaces.json").read_text()).values():
        for entry in record.values():
            p = root / "assets/cache" / Path(entry["url"]).name
            if hashlib.md5(p.read_bytes()).hexdigest() != entry["md5"]:
                raise ValueError(p)
    print("Verified", verified, "files", flush=True)


def rebuild(root):
    import numpy as np
    from scipy.io.wavfile import read

    with tempfile.TemporaryDirectory(prefix="courtyard-") as dest:
        new = Path(dest)
        for part in ("scripts", "assets/cache", "data/metadata"):
            shutil.copytree(root / part, new / part, ignore=shutil.ignore_patterns("__pycache__"))
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1")

        def run(*args):
            subprocess.run(list(args), check=True, cwd=new, env=env)

        exe = os.getenv("BLENDER", "blender")
        run(sys.executable, "scripts/components.py")
        run(exe, "-b", "--factory-startup", "--python-exit-code", "1", "-P", "scripts/library.py")
        for p in (root / LIB, new / LIB):
            run(
                exe, "-b", "--factory-startup", str(p), "--python-exit-code", "1", "--python-expr", TEST
            )
        cats = LIB.with_name("blender_assets.cats.txt")
        assert (new / cats).read_bytes() == (root / cats).read_bytes()
        run(sys.executable, "scripts/score.py")
        for key in ("music", "ambience", "premix"):
            a, x = read(root / SOUND / (key + ".wav"))
            b, y = read(new / SOUND / (key + ".wav"))
            assert a == b == 48000 and x.shape == y.shape == (1536000, 2)
            assert np.isfinite(y).all() and np.max(np.abs(y)) < 1
            assert np.allclose(x, y, rtol=0, atol=1e-6)
        print("Offline rebuild passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    audit(ROOT)
    if args.rebuild:
        rebuild(ROOT)
