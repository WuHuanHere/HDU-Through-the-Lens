"""Verify silhouette loss from the saved daylight mesh to the offline viewer.

Measure six fixed projections per plant. The metric compares only fractional
coverage of triangles with leaf materials. It cannot measure transparency,
lighting, branch shading, physical scale in the real world or motion quality.
The baseline reproduces the earlier uncut, coarse, local hull approximation.
"""

import argparse
import ctypes as C
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from numpy.ctypeslib import ndpointer
from produce_sky import digest
from roam_model import (
    LEAVES,
    crown,
    index,
    mat_name,
    palette,
    short,
    split_litter,
    tree,
)
from roam_source import extraction
from walk_edition import BASE, MODEL, NAME, SCENE

SIDE = 128
SS = 4
VIEWS = [(0, 0), (36, 24), (72, -11), (108, 0), (144, 36), (180, 87)]
SUBJECTS = (
    "Tree 0",
    "Ginkgo 0",
    "Willow",
    "Camphor 0",
    "Upright · 0",
    "Maple 0",
    "Wisteria 0",
    "Creeper · 0",
    "Windward · 0",
    "Photinia",
)
SOURCES = (
    "scripts/roam_leaves.py",
    "scripts/roam_model.py",
    "scripts/roam_profile.cpp",
    "scripts/roam_profile.py",
)
LABELS = ("baseline", "near", "middle", "far")


def camera(azimuth, elevation):
    a, p = map(math.radians, (azimuth, elevation))
    return np.array(
        [
            [math.cos(a), -math.sin(a) * math.sin(p)],
            [math.sin(a), math.cos(a) * math.sin(p)],
            [0, -math.cos(p)],
        ],
        "f",
    )


class Silhouette:
    def __init__(self, library):
        self.lib = C.CDLL(str(Path(library).resolve(strict=True)))
        self.lib.leaf_mask.argtypes = [
            ndpointer("u1", ndim=2, flags=("C_CONTIGUOUS", "WRITEABLE")),
            C.c_int,
            ndpointer("f4", ndim=2, flags="C_CONTIGUOUS"),
            C.c_int,
            ndpointer("u4", ndim=2, flags="C_CONTIGUOUS"),
            C.c_int,
        ]
        self.lib.leaf_mask.restype = C.c_int

    def mask(self, xy, t, width):
        if not isinstance(width, int) or not 1 <= width <= 2048:
            raise ValueError("unexpected raster size")
        if (
            xy.ndim != 2
            or xy.shape[1] != 2
            or xy.dtype.kind != "f"
            or t.ndim != 2
            or t.shape[1] != 3
            or t.dtype.kind not in "iu"
            or not 0 < len(xy) <= 10_000_000
            or not 0 < len(t) <= 10_000_000
            or t.min() < 0
            or t.max() >= len(xy)
        ):
            raise ValueError("invalid projected mesh")
        out = np.zeros((width, width), dtype="u1")
        result = self.lib.leaf_mask(
            out,
            width,
            np.ascontiguousarray(xy, "f"),
            len(xy),
            np.ascontiguousarray(t, "u4"),
            len(t),
        )
        if result:
            raise ValueError(f"bad raster input ({result})")
        return out

    def project(self, v, t, center, scale):
        size = SIDE * SS
        masks = []
        for a, p in VIEWS:
            pts = (v - center) @ camera(a, p) * scale + size * 0.5
            out = self.mask(pts, t, size)
            # Store counts in [0,16]. The common averaging factor cancels.
            masks.append(out.reshape(SIDE, SS, SIDE, SS).sum(axis=(1, 3), dtype="i2"))
        return np.stack(masks)


def scores(ref, model):
    """Aggregate before the ratio, weighting each covered subpixel equally."""
    diff = model.astype("i4") - ref
    area = int(ref.sum())
    lost = int(np.maximum(0, -diff).sum())
    extra = int(np.maximum(0, diff).sum())
    if not area:
        raise ValueError("No triangles in reference")
    return {
        "iou_percent": round(100 * (area - lost) / (area + extra), 2),
        "lost_percent": round(100 * lost / area, 2),
        "added_percent": round(100 * extra / area, 2),
    }


def packed(v, t, m, leaves, low, tall):
    xyz, tri, start, step = index(v, t, m, (1 / 1024,) * 3)
    points = (np.array(short(start)) + xyz[:, :3] * step).astype("f")
    subset = tri[leaves[xyz[tri[:, 0], 3]]]
    if tall:
        subset = subset[~split_litter(points, subset, low)]
    return points, subset


def compare(mesh, name, leaf, blade, all_leaf, painter):
    v, t, m = mesh
    span = np.ptp(v, axis=0)
    tall = span[2] > 2.5
    low = float(v[:, 2].min())
    take = leaf[m]
    ref, ink = t[take], m[take]
    if tall:
        ok = ~split_litter(v, ref, low)
        ref, ink = ref[ok], ink[ok]
    used = v[np.unique(ref)]
    hi, lo = used.max(axis=0), used.min(axis=0)
    center = (hi + lo) * 0.5
    scale = SIDE * SS / (np.linalg.norm(hi - lo) * 1.01)
    target = painter.project(v, ref, center, scale)
    result = {"reference_triangles": len(ref), "sample_hits": int(target.sum())}
    div = 6.8 if tall else (2.48 if max(span) < 1.4 else 3.44)
    prior = crown(v, ref, ink, div)
    current = tree(v, t, m, leaf, name, blade)
    for label, tri in zip(LABELS, [prior, *current], strict=True):
        points, faces = packed(*tri, all_leaf, low, tall)
        model = painter.project(points, faces, center, scale)
        result[label] = {"triangles": len(faces), **scores(target, model)}
    return result


def audit(model, painter):
    with np.load(model, allow_pickle=False) as z:
        meta = json.loads(z["manifest"].tobytes())
        assert meta["revision"] == NAME and meta["frame"] == 57464
        assert meta["sha256"] == digest(SCENE)
        parts = meta["materials"]
        colors, blade = palette(parts)
        leaf = np.array(
            [mat_name(p) in LEAVES or p.get("leaf", False) for p in parts], bool
        )
        published = np.isin(colors[3::4], (4, 15))
        assert np.array_equal(published[: len(parts)], leaf)
        items = {}
        for j, part in enumerate(meta["geometry"]):
            name = part["name"]
            if name in SUBJECTS and name not in items:
                mesh = tuple(z[key + str(j)] for key in "vtm")
                result = compare(mesh, name, leaf, blade, published, painter)
                items[name] = result
                print(name, *(result[k]["iou_percent"] for k in LABELS), flush=True)
                del mesh
        assert set(items) == set(SUBJECTS)
        return {
            "revision": NAME,
            "frame": meta["frame"],
            "scene_sha256": meta["sha256"],
            "capture": extraction(model),
            "source": {p: digest(p) for p in SOURCES},
            "method": "Fractional area intersection over union for double-sided opaque leaf slots. No shader, branch-only material, wind interpolation or site measurements.",
            "baseline": "Earlier nearest level with local convex hulls. Same master, independent of viewpoint. All four levels indexed as in the browser geometry.",
            "side": SIDE,
            "supersampling_per_axis": SS,
            "azimuth_elevation_degrees": VIEWS,
            "meshes": items,
        }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", type=Path, help="new JSON report, never overwrites")
    opts = cli.parse_args()
    if (
        not __debug__
        or not MODEL.is_file()
        or (opts.save and opts.save.suffix != ".json")
    ):
        raise SystemExit("Expected a numeric capture and checked interpreter")
    with tempfile.TemporaryDirectory(dir=BASE) as temp:
        lib = Path(temp) / "mask.so"
        subprocess.run(
            [
                os.getenv("CXX", "g++"),
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                "scripts/roam_profile.cpp",
                "-o",
                lib,
            ],
            check=True,
        )
        data = audit(MODEL, Silhouette(lib))
    if opts.save:
        with opts.save.open("x") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
            f.write("\n")


if __name__ == "__main__":
    main()
