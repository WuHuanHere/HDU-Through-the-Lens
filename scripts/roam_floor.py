"""Low-level floor guidance for the private WebGL copy, not an access map."""

import base64
import json
import sys
import zlib
from ctypes import CDLL, c_double, c_int
from pathlib import Path

import numpy as np
from numpy.ctypeslib import ndpointer
from scipy.ndimage import maximum_filter
from walk_edition import BASE, V

U8 = ndpointer(dtype=np.uint8, flags="C_CONTIGUOUS")
U32 = ndpointer(dtype=np.uint32, flags="C_CONTIGUOUS")
F = ndpointer(dtype=np.float32, flags="C_CONTIGUOUS")
# Coordinates are bounds in the Blender model, not control points. Increase
# resolution in the area with short runs of risers and narrow table aisles.
SCHOOL = (-480, -108, 2740, 1112, 5)
ARBOUR = (-80, 760, 96, 36, 30)


def check_batch(v, t, m, trans, leaf, nmaterial):
    """Reject incompatible NPZ buffers before handing pointers to native code."""
    if (
        v.ndim != 2
        or v.shape[1] != 3
        or v.dtype.kind != "f"
        or t.ndim != 2
        or t.shape[1] != 3
        or t.dtype.kind not in "iu"
        or m.shape != (len(t),)
        or m.dtype.kind not in "iu"
        or trans.ndim != 3
        or trans.shape[1:] != (3, 4)
        or trans.dtype.kind != "f"
        or leaf.shape != (nmaterial,)
        or leaf.dtype != np.bool_
        or not 0 < len(trans) < 100_000_000
        or not 0 < len(v) < 500_000_000
        or len(t) >= 500_000_000
    ):
        raise ValueError("unexpected geometry dimensions or storage")
    if len(t) and (
        t.min() < 0 or t.max() >= len(v) or m.min() < 0 or m.max() >= nmaterial
    ):
        raise ValueError("invalid triangle or slot index")
    if (
        not np.isfinite(v).all()
        or not np.isfinite(trans).all()
        or np.abs(v).max() > 50000
        or np.abs(trans[:, :, 3]).max() > 50000
        or np.abs(trans[:, :, :3]).max() > 5000
    ):
        raise ValueError("invalid position or transform")


class Floor:
    def __init__(self, materials, extent, library):
        self.x, self.y, w, h, self.res = extent
        self.w = w * self.res
        self.h = h * self.res
        self.arrays = tuple(np.zeros((self.h, self.w), "u1") for _ in range(3))
        self.flags = np.array(
            [
                2 if p["name"] in {"lake", "pond", "water", "pool", "basinwater"} else 0
                for p in materials
            ],
            "u1",
        )
        self.lib = CDLL(str(Path(library).resolve(strict=True)))
        self.lib.survey.restype = c_int
        self.lib.survey.argtypes = [
            U8,
            U8,
            U8,
            c_int,
            c_int,
            c_double,
            c_double,
            c_double,
            F,
            U32,
            U8,
            c_int,
            c_int,
            F,
            c_int,
        ]
        self.count = 0

    def batch(self, v, t, m, group, key, trans, leaf):
        check_batch(v, t, m, trans, leaf, len(self.flags))
        if not len(t):
            return
        # Flag raised pavements independently of neighbouring furniture.
        # Only the modelled surface, up to 1.34 m, belongs to the floor.
        topside = group.startswith("04 ") or key.startswith(
            (
                "藤廊 · 分段铺地",
                "藤廊 · 南侧回廊",
                "文一苑 · 小砖人行道",
                "文一苑 · 减速带",
                "文一苑 · 旧白箭头",
            )
        )
        if group.startswith("52g "):
            topside = key.startswith(
                ("东口 · 木平台", "东口 · 花池与双跑石阶", "南侧 · 木步道", "藤廊东口")
            )
        # Check each instance, except those which are completely out of reach.
        center = (v.max(axis=0) + v.min(axis=0)) * 0.5
        delta = (v.max(axis=0) - v.min(axis=0)) * 0.5
        centres = trans[:, :, :3] @ center + trans[:, :, 3]
        bounds = np.abs(trans[:, :, :3]) @ delta
        low = centres - bounds
        high = centres + bounds
        pick = (
            (low[:, 2] <= 2.22)
            & (high[:, 2] >= -2.0)
            & (low[:, 0] <= self.x + self.w / self.res)
            & (high[:, 0] >= self.x)
            & (low[:, 1] <= self.y + self.h / self.res)
            & (high[:, 1] >= self.y)
        )
        if not pick.any():
            return
        trans = trans[pick]
        flags = self.flags[m]
        if topside:
            flags[flags == 0] = 1
        flags[leaf[m]] = 3
        if len(trans) > 4:
            ok = flags != 3
            if np.count_nonzero(ok) == 0:
                return
            t = t[ok]
            flags = flags[ok]
            # Tall plants share one mesh with many upper branches.
            if (
                np.max(np.abs(trans[:, 2, :2])) < 1.0e-5
                and np.min(trans[:, 2, 2]) > 0.02
            ):
                limit = float(np.max((2.23 - trans[:, 2, 3]) / trans[:, 2, 2]))
                ok = v[t, 2].min(axis=1) <= limit
                t = t[ok]
                flags = flags[ok]
                if not len(t):
                    return
        self.count += len(t) * len(trans)
        if len(self.arrays) != 3 or any(
            a.shape != (self.h, self.w) or not a.flags.writeable for a in self.arrays
        ):
            raise RuntimeError("invalid or finalized raster")
        status = self.lib.survey(
            *self.arrays,
            self.w,
            self.h,
            self.x,
            self.y,
            self.res,
            np.ascontiguousarray(v, "f"),
            np.ascontiguousarray(t, "u4"),
            np.ascontiguousarray(flags, "u1"),
            len(v),
            len(t),
            np.ascontiguousarray(trans, "f"),
            len(trans),
        )
        if status:
            raise ValueError(f"raster survey error {status}")

    def finish(self, folder, name="floor"):
        floor, barrier, water = self.arrays
        # Reserve the top three codes for void, lake and solid.
        # Tile in strips so a large survey stays easy on memory.
        mask = np.empty_like(floor)
        radius = max(1, round(0.175 * self.res))
        x, y = np.ogrid[-radius : radius + 1, -radius : radius + 1]
        disk = x * x + y * y <= radius * radius
        block = 256
        for j in range(0, self.h, block):
            after = min(j + block, self.h)
            a = max(0, j - radius)
            b = min(self.h, after + radius)
            lev = floor[a:b]
            waterline = water[a:b]
            air = barrier[a:b]
            bank = (waterline > 0) & (waterline >= lev)
            obstacle = (air > 0) & (air.astype("i2") > lev.astype("i2") + 3)
            # Walls already occupy every cell their edges cross. Pad by
            # a disc instead of a square so diagonal gaps are not lost.
            nearby = maximum_filter(obstacle, footprint=disk, mode="nearest")
            walk = np.where(lev > 0, np.maximum(lev, 1) - 1, 253)
            walk[bank] = 254
            walk[nearby] = 255
            mask[j:after] = walk[j - a : after - a]
        self.arrays = ()
        out = {
            "x": self.x,
            "y": self.y,
            "w": self.w,
            "h": self.h,
            "res": self.res,
            "margin_cells": radius,
            "triangles": self.count,
        }
        packed = zlib.compress(mask.tobytes(), 7)
        (folder / (name + ".txt")).write_text(base64.b64encode(packed).decode())
        print("FLOOR", out, "bytes", len(packed), flush=True)
        (folder / (name + ".json")).write_text(json.dumps(out))
        return out, mask


def read_layer(folder, name, extent):
    grid = json.loads((folder / (name + ".json")).read_text())
    x, y, w, h, res = extent
    assert [grid[k] for k in ("x", "y", "w", "h", "res")] == [
        x,
        y,
        w * res,
        h * res,
        res,
    ]
    assert grid["margin_cells"] == max(1, round(0.175 * res)) and grid["triangles"] > 0
    compressed = (folder / (name + ".txt")).read_text().strip()
    raw = base64.b64decode(compressed, validate=True)
    inflater = zlib.decompressobj()
    expected = grid["h"] * grid["w"]
    buf = inflater.decompress(raw, expected + 1)
    assert len(buf) == expected and inflater.eof and not inflater.unused_data
    return grid, compressed, np.frombuffer(buf, "u1").reshape(grid["h"], grid["w"])


def lookup(xy, floor, deck):
    """Use the fine tile inside a one-metre overlap, as in the browser."""
    result = np.empty(len(xy), "u1")
    for layer, local in ((floor, False), (deck, True)):
        grid, _, buf = layer
        xy0 = (xy - [grid["x"], grid["y"]]) * grid["res"]
        ij = np.floor(xy0).astype("i4")
        pad = grid["res"] if local else 0
        valid = ((ij >= pad) & (ij < [grid["w"] - pad, grid["h"] - pad])).all(axis=1)
        assert local or valid.all()
        at = ij[valid]
        result[valid] = buf[at[:, 1], at[:, 0]]
    return result


def check(floor, deck, source):
    d = json.loads(source.read_text())
    audit = {}
    paths = {
        k: np.cumsum(np.array(rows)[:, :2], axis=0) * 0.001
        for k, rows in d["walks"].items()
    }
    paths["vine"] = np.array([q[1:3] for q in d["flight"] if 57417 <= q[0] <= 57512])
    for key, xy in paths.items():
        z = lookup(xy, floor, deck)
        audit[key] = [
            len(z),
            int(z.min()),
            int(z.max()),
            int(np.count_nonzero(z >= 253)),
        ]
        print(key, audit[key], np.where(z >= 253)[0][:8])
        if key != "vine":
            # Also test guide motion interpolated in the browser, and any
            # sub-cell differences introduced by its 32-bit coordinate buffer.
            points = xy.astype("f")
            for t in (0, 0.25, 0.5, 0.75):
                probe = points[:-1] * (1 - t) + points[1:] * t
                samples = lookup(probe, floor, deck)
                assert (samples < 253).all() and np.abs(
                    np.diff(samples.astype("i2"))
                ).max() <= 32
    return audit


if __name__ == "__main__":
    base = BASE / sys.argv[1]
    check(
        read_layer(base, "floor", SCHOOL),
        read_layer(base, "deck", ARBOUR),
        Path("data/metadata", V + "-positions.json"),
    )
