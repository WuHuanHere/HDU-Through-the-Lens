"""Resumable edition 66 preview and conform helper.

The manifest includes scene, camera, render and edit hashes. A changed source
always requires a fresh output directory, preventing old and new cameras from
sharing a frame cache.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from feature66 import FIRST, LAST, TOTAL, samples


def digest(path):
    return hashlib.file_digest(path.open("rb"), "sha256").hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--width", type=int, default=1152)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--out", type=Path, default=Path("renders/xiasha66-feature-1152-s24"))
    p.add_argument("--full", action="store_true")
    a = p.parse_args()
    scene = ROOT / "scenes/xiasha66-explore.blend"
    if not scene.exists():
        raise FileNotFoundError(scene)
    a.out.mkdir(parents=True, exist_ok=True)
    source = [scene, ROOT / "scripts/feature66.py", ROOT / "scripts/cinema66.py", ROOT / "scripts/render66.py"]
    manifest = {str(x): digest(x) for x in source}
    manifest.update(width=a.width, samples=a.samples, first=FIRST, last=LAST, total=TOTAL)
    record = a.out / "source.json"
    if record.exists() and json.loads(record.read_text()) != manifest:
        raise RuntimeError("render source changed. Select a new output directory instead of mixing frame caches.")
    if not record.exists():
        record.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    ids = list(range(FIRST, LAST + 1)) if a.full else list(samples())
    cmd = ["blender", "-b", "--factory-startup", "-t", "6", str(scene), "--python-exit-code", "1", "-P", "scripts/render66.py", "--", "--out", str(a.out), "--width", str(a.width), "--samples", str(a.samples), "--indices", *map(str, ids)]
    subprocess.run(cmd, cwd=ROOT, check=True)
    print("FEATURE_MASTER66", a.out, len(ids), flush=True)

if __name__ == "__main__":
    main()
