"""Read two actual stair meshes and their surroundings for the 74 and 76 walkthroughs.

The ordinary campus map uses one byte per centimetre and cannot represent
the top landing. Derive a second layer by ray queries on the same Blender
extraction as the browser geometry. Send only tread indices and measured
heights. This is a model-space guide and has no surveying use.
"""

import base64
import ctypes as c
import hashlib
import json
import os
import subprocess
import tempfile
import zlib
from pathlib import Path

import numpy as np
from numpy.ctypeslib import ndpointer
from produce_sky import ROOT, digest, save
from roam_ambient import SOURCES, Contact, upload
from roam_source import extraction
from scipy.ndimage import binary_propagation, maximum_filter
from walk_edition import BASE, EDITION, MODEL, NAME, SCENE

FRONT = (3.0, 521.55, 1.709, 0, 9.3, 24)
X, Y, RES = -21, 521, 30
W, H = 48 * RES, 17 * RES
FOLDER = BASE / "porch"
CODES = [*SOURCES, "scripts/roam_steps.cpp", "scripts/roam_steps.py"]
PROOF = Path("data/metadata", NAME+"-porch.json")


def query():
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp, "steps.so")
        subprocess.run(
            [
                os.getenv("CXX", "g++"),
                "-std=c++17",
                "-O3",
                "-fopenmp",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-shared",
                "-fPIC",
                "scripts/roam_steps.cpp",
                "-lembree4",
                "-o",
                lib,
            ],
            check=True,
        )
        with Contact(lib, 4) as view:
            upload(MODEL, view)
            fn = view.lib.hall_grid
            fn.argtypes = [
                c.c_void_p,
                c.c_float,
                c.c_float,
                c.c_int,
                c.c_int,
                c.c_int,
                ndpointer(
                    dtype="f4", shape=(H, W, 3), flags=("WRITEABLE", "C_CONTIGUOUS")
                ),
            ]
            out = np.empty((H, W, 3), "f4")
            if fn(view.p, X, Y, RES, W, H, out) != 0 or not np.isfinite(out).all():
                raise RuntimeError("Cannot cast the south approach")
    return out


def quantize(field):
    with np.load(MODEL, allow_pickle=False) as z:
        meshes = json.loads(z["manifest"].tobytes())["geometry"]
    index, z, clearance = field.transpose(2, 0, 1)
    allowed = (np.abs(z - 0.099) < 0.009) & (index >= 0)
    layers = []
    for name in ("南廊 · 外弧扇阶", "南廊 · 廊内直阶"):
        (key,) = [i for i, g in enumerate(meshes) if name in g["name"]]
        mask = index == key
        assert np.count_nonzero(mask) > 10000, name
        allowed |= mask
        layers.append([name, int(mask.sum())])
    # Infer groups from the observed gap between heights. The two riser
    # counts are a cross-check, not a source of additional surfaces.
    mm = np.rint(1000 * z).astype("i4")
    observed = np.unique(mm[allowed])
    groups = np.split(observed, 1 + np.flatnonzero(np.diff(observed) > 52))
    assert len(groups) == 27, groups
    codes = np.searchsorted([g[-1] for g in groups], mm)
    levels = [int(np.median(mm[(codes == i) & allowed])) for i in range(len(groups))]
    assert all(max(abs(g - h)) <= 9 for g, h in zip(groups, levels, strict=True))
    assert all(not 2530 <= h <= 2550 for h in levels)
    assert all(143 < gap < 187 for gap in np.diff(levels))
    # Keep the stop before the glass. There is only shallow backdrop
    # geometry behind the threshold. Never invent an interior route.
    y = Y + (np.arange(H)[:, None] + 0.5) / RES
    allowed &= y < 537.36
    iy, ix = np.mgrid[-5:6, -5:6]
    near = maximum_filter(~allowed, footprint=ix**2 + iy**2 <= 25, mode="nearest")
    clear = (~near) & (clearance >= 0.20)
    # A ray starting below the top of a tall pier can see a tread inside
    # the pier. Do not allow a flyer to switch to walking inside a solid.
    # Keep only the four-connected floor reachable from the forecourt.
    seed = np.zeros_like(clear)
    seed[int((FRONT[1] - Y) * RES), int((FRONT[0] - X) * RES)] = True
    assert np.all(clear[seed])
    connected = binary_propagation(seed, mask=clear)
    codes = np.where(connected, codes, 255).astype("u1")
    return codes, levels, layers


def tests(codes):
    original = json.loads(PROOF.read_text())
    assert original["scene_sha256"] == digest(SCENE) and not original["issues"]
    assert codes.shape == (H, W) and codes.dtype == np.uint8
    assert set(np.unique(codes)) == set(range(27)) | {255}
    lanes = []
    for x in [FRONT[0], *(q[0] for q in original["risers_and_range_m"])]:
        path = codes[:, int((x - X) * RES)]
        start = int(((FRONT[1] if x == FRONT[0] else 523.05) - Y) * RES)
        # Two of the offset lines meet the vertical separators between
        # the three doors. Check the entire approach up to the first
        # obstruction AND the inaccessible space behind it.
        stop = start + int(np.flatnonzero(path[start:] == 255)[0])
        divider = abs(abs(x - 3.0) - 3.65) < 0.001
        limit = (536.62, 536.76) if divider else (537.1, 537.26)
        assert limit[0] < Y + (stop + 0.5) / RES < limit[1], (x, stop)
        assert np.all(path[stop:] == 255)
        steps = path[start:stop]
        staircase = steps[np.r_[True, steps[:-1] != steps[1:]]].tolist()
        assert staircase == list(range(27)), (x, staircase)
        lanes.append([x, len(steps), len(staircase) - 1])
    for x in (-3.91, 9.91):
        for y in (529.69, 531.5):
            assert codes[int((y - Y) * RES), int((x - X) * RES)] == 255
    return {
        "sample_lines": lanes,
        "walkable": int((codes != 255).sum()),
        "start": list(FRONT),
    }


def build():
    assert EDITION in (74, 76) and Path.cwd() == ROOT and not FOLDER.exists()
    source = extraction()
    codes, levels, layers = quantize(query())
    data = codes.tobytes()
    payload = zlib.compress(data, 9)
    info = {
        "revision": NAME,
        "scene_sha256": digest(SCENE),
        "proof": digest(PROOF),
        "capture": source,
        "input": {k: digest(k) for k in CODES},
        "x": X,
        "y": Y,
        "w": W,
        "h": H,
        "res": RES,
        "levels_mm": levels,
        "meshes": layers,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(payload),
        "checks": tests(codes),
    }
    assert source == extraction()
    with tempfile.TemporaryDirectory(dir=BASE) as stage:
        d = Path(stage, "grid")
        d.mkdir()
        (d / "index.bin").write_bytes(payload)
        save(d / "receipt.json", info)
        d.rename(FOLDER)
    return info


def verify(info, capture):
    assert EDITION in (74, 76) and info["revision"] == NAME
    assert info["capture"] == capture and info["scene_sha256"] == digest(SCENE)
    assert info["input"] == {k: digest(k) for k in CODES} and info["proof"] == digest(
        PROOF
    )
    assert [info[k] for k in ("x", "y", "w", "h", "res")] == [X, Y, W, H, RES]
    assert len(info["levels_mm"]) == 27 and len(info["checks"]["sample_lines"]) == 11
    assert all(row[2] == 26 for row in info["checks"]["sample_lines"])
    assert info["checks"]["start"] == list(FRONT)


def read(capture):
    info = json.loads((FOLDER / "receipt.json").read_text())
    verify(info, capture)
    data = (FOLDER / "index.bin").read_bytes()
    assert len(data) == info["bytes"]
    raw = zlib.decompress(data)
    assert hashlib.sha256(raw).hexdigest() == info["sha256"]
    assert info["checks"] == tests(np.frombuffer(raw, "u1").reshape(H, W))
    return info, base64.b64encode(data).decode()


if __name__ == "__main__":
    if not __debug__ or EDITION not in (74, 76) or Path.cwd() != ROOT:
        raise SystemExit("Use HDU_WALK_EDITION=74 or 76 from the project root")
    if not FOLDER.exists():
        build()
    info, _ = read(extraction())
    print("CHECKED STAIRS", info["checks"], info["levels_mm"], info["sha256"])
