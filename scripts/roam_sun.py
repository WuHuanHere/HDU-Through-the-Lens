"""Bake one distant depth layer for two parts of the local 3-D preview.

Low objects are handled by its existing close shadow map. Neither layer is
used by the film or the saved scenes. The sun vector is evaluated in Blender.
"""

import base64
import ctypes as C
import hashlib
import json
import sys
import zlib
from pathlib import Path

import numpy as np
from numpy.ctypeslib import ndpointer
from roam_floor import U32, F, check_batch

HALF = ndpointer(dtype=np.uint16, flags=("C_CONTIGUOUS", "WRITEABLE"))
WIDTH, HEIGHT, X0, X1, Y0, RES, CUT = 4096, 3328, -600, 1900, -168, 2.5, 3072
LAYOUT = [WIDTH, HEIGHT, X0, X1, Y0, RES, CUT]


class Light:
    def __init__(self, ray, library):
        if (
            sys.byteorder != "little"
            or len(ray) != 3
            or not np.isfinite(ray).all()
            or not 0.015 < ray[2] <= 1.0
        ):
            raise ValueError(
                "Expected an above-horizon daylight vector and a little-endian host"
            )
        self.map = np.zeros((HEIGHT, WIDTH), "<u2")
        self.ray = list(ray)
        self.shifts = np.asarray(ray[:2], "f8") / ray[2]
        self.faces = 0
        self.lib = C.CDLL(str(Path(library).resolve(strict=True)))
        self.lib.daylight.restype = C.c_int
        self.lib.daylight.argtypes = [
            HALF,
            C.c_int,
            C.c_int,
            C.c_int,
            C.c_int,
            *([C.c_double] * 5),
            F,
            U32,
            C.c_int,
            C.c_int,
            F,
            C.c_int,
        ]

    def batch(self, v, t, m, trans, leaf):
        check_batch(v, t, m, trans, leaf, len(leaf))
        if not len(t):
            return
        if self.map.shape != (HEIGHT, WIDTH):
            raise ValueError("unexpected atlas dimensions")
        mx = v.max(axis=0).astype("f8")
        mn = v.min(axis=0).astype("f8")
        center = (mx + mn) * 0.5
        half = (mx - mn) * 0.5
        centres = trans[:, :, :3] @ center + trans[:, :, 3]
        radius = np.abs(trans[:, :, :3]) @ half
        proj = centres[:, :2] - centres[:, 2:3] * self.shifts
        span = radius[:, :2] + radius[:, 2:3] * abs(self.shifts)
        for origin, offset, width in ((X0, 0, CUT), (X1, CUT, WIDTH - CUT)):
            rect = np.array([origin, Y0])
            pick = (
                ((centres[:, 2] + radius[:, 2]) >= 0.34)
                & ((proj + span) >= rect).all(axis=1)
                & ((proj - span) <= rect + [width / RES, HEIGHT / RES]).all(axis=1)
            )
            if not np.any(pick):
                continue
            pose = np.ascontiguousarray(trans[pick], "<f4")
            status = self.lib.daylight(
                self.map,
                WIDTH,
                width,
                HEIGHT,
                offset,
                origin,
                Y0,
                RES,
                *self.shifts,
                np.ascontiguousarray(v, "f"),
                np.ascontiguousarray(t, "u4"),
                len(v),
                len(t),
                pose,
                len(pose),
            )
            if status:
                raise RuntimeError(f"daylight rasterizer failed ({status})")
            self.faces += int(len(t) * len(pose))

    def finish(self, folder):
        counts = [
            int(np.count_nonzero(a)) for a in (self.map[:, :CUT], self.map[:, CUT:])
        ]
        receipt = {
            "layout": LAYOUT,
            "ray": self.ray,
            "triangles": self.faces,
            "occupied": counts,
            "sha256": hashlib.sha256(self.map.data).hexdigest(),
        }
        compressed = zlib.compress(self.map.data, 6)
        (folder / "sun.txt").write_bytes(base64.b64encode(compressed))
        (folder / "sun.json").write_text(json.dumps(receipt))
        self.map = np.empty((0, 0), "<u2")
        print("SUN", counts, self.faces, len(compressed), flush=True)
        return receipt


def read_light(folder, ray):
    meta = json.loads((folder / "sun.json").read_text())
    assert meta["layout"] == LAYOUT and meta["ray"] == ray
    packet = (folder / "sun.txt").read_text().strip()
    obj = zlib.decompressobj()
    body = obj.decompress(
        base64.b64decode(packet, validate=True), WIDTH * HEIGHT * 2 + 1
    )
    assert len(body) == WIDTH * HEIGHT * 2 and obj.eof and not obj.unused_data
    assert hashlib.sha256(body).hexdigest() == meta["sha256"]
    layer = np.frombuffer(body, "<u2").reshape(HEIGHT, WIDTH)
    assert meta["occupied"] == [
        np.count_nonzero(a) for a in (layer[:, :CUT], layer[:, CUT:])
    ]
    assert min(meta["occupied"]) > 1000
    return meta, packet
