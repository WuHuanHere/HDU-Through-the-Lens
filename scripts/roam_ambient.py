"""Sample diffuse sky access and solar visibility at actual low surfaces.

Embree is a build-time dependency only. Use one consistent, static extraction
of the daylight scene. Each grid is sampled in world space regardless of the
current view, indoors or out. Receivers carry a height for rejecting samples
that belong to a different surface.
"""

import argparse
import base64
import ctypes as C
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import time
import zlib
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from layout_view import View
from numpy.ctypeslib import ndpointer
from produce_sky import ROOT, digest, save
from roam_floor import check_batch
from roam_model import chips, expand
from roam_source import INPUT_FILES, recipe
from walk_edition import BASE, INSTANCES, MESHES, MODEL, NAME, SCENE

# [westmost x, southern y, width m, height m, samples per metre,
#  cosine-weighted directions]. A quarter as many rays integrate the sun disk.
REGIONS = {
    "school": [-480, -108, 1024, 1120, 2, 48],
    "east": [1940, -108, 320, 1120, 2, 48],
    "garden": [-80, 760, 96, 36, 16, 96],
}
PILOTS = {
    "column": [-57, 775, 12, 9, 16, 96],
    "island": [-20, 420, 48, 48, 2, 48],
}
FOLDER = BASE / "skylight-1"
FLIGHT = Path("data/metadata", NAME + "-flight.json")
HELPERS = [
    "scripts/layout_view.cpp",
    "scripts/roam_ambient.cpp",
    "scripts/roam_ambient.py",
]
SOURCES = [
    *INPUT_FILES,
    *HELPERS,
    "scripts/roam_model.py",
    "scripts/roam_floor.py",
    "scripts/surface_classes.py",
]
RGB = ndpointer(dtype="u1", ndim=3, flags=("C_CONTIGUOUS", "ALIGNED", "WRITEABLE"))


class Contact(View):
    def __init__(self, path, threads):
        super().__init__(path, threads)
        self.lib.ready_contact.argtypes = [C.c_void_p]
        self.lib.ground_contact.argtypes = [
            C.c_void_p,
            ndpointer(dtype="u1", ndim=1, flags="C_CONTIGUOUS"),
            C.c_uint,
            ndpointer(dtype="f4", shape=(3,), flags="C_CONTIGUOUS"),
            C.c_float,
            C.c_float,
            C.c_float,
            C.c_float,
            C.c_int,
            C.c_int,
            C.c_int,
            C.c_int,
            RGB,
        ]
        self.version = None

    def ready(self):
        self.version = self.lib.ready_contact(self.p)
        if not 40_000 <= self.version < 50_000:
            raise RuntimeError("Expected an Embree 4 acceleration structure")

    def block(self, codes, ray, angle, region, offset, rows):
        x, y, w, h, res, n = region
        codes = np.asarray(codes)
        ray = np.asarray(ray)
        if (
            not self.p
            or not self.version
            or codes.ndim != 1
            or codes.dtype != np.uint8
            or not 1 <= len(codes) <= 65535
            or not all(type(i) is int for i in (w, h, res, n, rows, offset))
            or not (0 <= offset < offset + rows <= h * res <= 4096)
            or not 1 <= w * res <= 4096
            or ray.shape != (3,)
            or not 1 <= res <= 64
            or not (8 <= n <= 512 and n % 4 == 0)
            or not np.isfinite([*ray, angle, x, y]).all()
            or not 0 < angle < 0.25
            or not 0.015 < ray[2] <= 1
            or abs(math.hypot(*ray) - 1) > 0.00001
        ):
            raise ValueError("Expected valid world-space samples")
        out = np.empty((rows, w * res, 3), "u1")
        status = self.lib.ground_contact(
            self.p,
            np.ascontiguousarray(codes, "u1"),
            len(codes),
            np.ascontiguousarray(ray, "f"),
            angle,
            x,
            y,
            res,
            w * res,
            rows,
            n,
            offset,
            out,
        )
        if status:
            raise RuntimeError(f"Embree contact lighting failed ({status})")
        return out


@contextmanager
def compiled(threads=4):
    with tempfile.TemporaryDirectory() as temp:
        lib = Path(temp) / "illumination.so"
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
                "scripts/roam_ambient.cpp",
                "-lembree4",
                "-o",
                lib,
            ],
            check=True,
        )
        with Contact(lib, threads) as field:
            yield field


def upload(model, field):
    """Recreate every evaluated instance with the same material-slot indices."""
    with np.load(model, allow_pickle=False) as z:
        spec = json.loads(z["manifest"].tobytes())
        shots = json.loads(FLIGHT.read_text())
        assert (
            spec["revision"] == shots["revision"] == NAME
            and spec["frame"] == 57464
            and spec["sha256"] == shots["scene_sha256"] == digest(SCENE)
        )
        materials = spec["materials"]
        codes = np.asarray(chips(materials)[3::4], "u1")
        leaf = codes == 4
        assert len(codes) == len(materials)
        transforms = z["instances"]
        assert transforms.shape == (spec["instances"], 13)
        assert (
            np.isfinite(transforms).all()
            and transforms[:, 0].min() >= 0
            and transforms[:, 0].max() < len(spec["geometry"])
            and np.all(transforms[:, 0] % 1 == 0)
        )
        for i, g in enumerate(spec["geometry"]):
            v, t, m = (z[k + str(i)] for k in "vtm")
            assert (len(v), len(t)) == (g["vertices"], g["triangles"])
            pose = transforms[transforms[:, 0] == i, 1:].reshape(-1, 3, 4)
            check_batch(v, t, m, pose, leaf, len(leaf))
            mesh_id = field.mesh(*expand(v, t, m), False)
            assert mesh_id == i
            matrix = np.eye(4, dtype="f")
            for p in pose:
                matrix[:3] = p
                field.put(i, matrix)
            if i % 500 == 0:
                print("ASSEMBLY", i, field.instances, flush=True)
    field.ready()
    assert (field.count, field.instances) == (MESHES, INSTANCES)
    return codes, {
        "scene_sha256": spec["sha256"],
        "meshes": field.count,
        "instances": field.instances,
        "source_triangles": sum(field.triangles),
        "effective_triangles": field.faces,
        "ray": spec["sun"],
        "sun_diameter": shots["swatches"]["dapple"][2],
        "weather_sha256": digest(FLIGHT),
        "embree": field.version,
    }


def soft(raw):
    """Smooth only like heights. Never fill a missing path or cross a riser."""
    # Test each neighbour. The mean of two different tread heights may
    # coincide exactly with the centre sample, even on a steep staircase.
    z = raw[..., 2].astype(np.int16)
    out = raw.copy()
    for i, (sigma, r) in enumerate(((0.86, 2), (0.44, 1))):
        plane = raw[..., i].astype("f")
        numerator = plane.copy()
        weight = np.ones_like(plane)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if not (dx or dy) or abs(dx) >= z.shape[1] or abs(dy) >= z.shape[0]:
                    continue
                cell = (
                    slice(max(0, -dy), z.shape[0] - max(0, dy)),
                    slice(max(0, -dx), z.shape[1] - max(0, dx)),
                )
                src = (
                    slice(max(0, dy), z.shape[0] - max(0, -dy)),
                    slice(max(0, dx), z.shape[1] - max(0, -dx)),
                )
                near = (z[src] > 0) & (np.abs(z[src] - z[cell]) <= 2)
                kernel = np.float32(math.exp(-(dx * dx + dy * dy) / (2 * sigma**2)))
                amount = near * kernel
                numerator[cell] += plane[src] * amount
                weight[cell] += amount
        out[..., i] = np.rint(numerator / (weight * 4)).clip(0, 63).astype("u1") * 4
    out[z == 0] = 0
    return out


def pack(raw):
    assert raw.dtype == np.uint8 and raw.ndim == 3 and raw.shape[2] == 3
    result = np.empty_like(raw)
    for i in range(0, len(raw), 128):
        a, b = max(0, i - 6), min(i + 134, len(raw))
        result[i : i + 128] = soft(raw[a:b])[i - a : i + 128 - a]
    live = result[..., 2] > 0
    assert live.any()
    planes = np.ascontiguousarray(result.transpose(2, 0, 1))
    payload = zlib.compress(planes.data, 7)
    return base64.b64encode(payload), {
        "sha256": hashlib.sha256(planes.data).hexdigest(),
        "bytes": len(payload),
        "covered": int(live.sum()),
        "mean_sky_blocked": round(float(np.mean(result[..., 0][live])) / 255, 6),
        "mean_sun_blocked": round(float(np.mean(result[..., 1][live])) / 255, 6),
    }


def checked(packet, region, report):
    _, _, w, h, res, _ = region
    size = 3 * w * h * res**2
    assert 0 < size <= 3 * 4096**2
    blob = base64.b64decode(packet, validate=True)
    assert len(blob) == report["bytes"]
    reader = zlib.decompressobj()
    body = reader.decompress(blob, size + 1)
    assert reader.eof and not reader.unused_data and len(body) == size
    assert hashlib.sha256(body).hexdigest() == report["sha256"]
    array = np.frombuffer(body, "u1").reshape(3, h * res, w * res)
    live = array[2] > 0
    assert np.count_nonzero(live) == report["covered"] > 0
    for i, name in enumerate(("mean_sky_blocked", "mean_sun_blocked")):
        assert not np.any(array[i][~live]) and not (array[i] & 3).any()
        assert round(float(array[i][live].mean()) / 255, 6) == report[name]
    return array


def integrate(field, codes, params, region):
    start = time.monotonic()
    _, _, w, h, res, _ = region
    dst = np.empty((h * res, w * res, 3), "u1")
    for j in range(0, len(dst), 64):
        strip = field.block(
            codes,
            params["ray"],
            params["sun_diameter"],
            region,
            j,
            min(64, len(dst) - j),
        )
        dst[j : j + len(strip)] = strip
        if j % 256 == 0 or j + len(strip) == len(dst):
            print(
                "ILLUMINATION",
                j + len(strip),
                len(dst),
                round(time.monotonic() - start, 1),
                flush=True,
            )
    return dst


def bake(destination, threads, pilot=False):
    # One receipt per completed tile. A restarted job never accepts an
    # unverified byte stream or silently changes the grid or the source.
    regions = PILOTS if pilot else REGIONS
    destination.mkdir(parents=True, exist_ok=True)
    settings = {
        "schema": 2,
        "regions": regions,
        "revision": NAME,
        "frame": 57464,
        **recipe(inputs=SOURCES),
    }
    src = destination / "input.json"
    if src.exists():
        assert settings == json.loads(src.read_text()), (
            "Use a fresh illumination folder"
        )
    else:
        save(src, settings)
    with compiled(threads) as field:
        codes, params = upload(MODEL, field)
        info = destination / "campus.json"
        if info.exists():
            assert json.loads(info.read_text()) == params
        else:
            save(info, params)
        for name, region in regions.items():
            report = destination / (name + ".json")
            data = destination / (name + ".txt")
            if report.exists():
                checked(data.read_bytes(), region, json.loads(report.read_text()))
                print("RESUME", name, flush=True)
                continue
            print("GRID", name, region, flush=True)
            raw = integrate(field, codes, params, region)
            packet, row = pack(raw)
            if pilot:
                np.save(destination / (name + ".npy"), raw, allow_pickle=False)
            del raw
            checked(packet, region, row)
            tmp = data.with_suffix(".tmp")
            tmp.write_bytes(packet)
            tmp.replace(data)
            save(report, row)
            print("TILE", name, row, flush=True)
    assert settings["source"] == {p: digest(p) for p in SOURCES}


def audit(info, capture, regions=REGIONS):
    assert info["revision"] == NAME and info["frame"] == 57464 and info["schema"] == 2
    assert info["capture"] == capture and info["source"] == {
        p: digest(p) for p in SOURCES
    }
    assert list(info["regions"].items()) == list(regions.items())
    assert list(info["layers"]) == list(regions)
    campus = info["campus"]
    assert campus["scene_sha256"] == digest(SCENE) and campus[
        "weather_sha256"
    ] == digest(FLIGHT)
    assert (campus["meshes"], campus["instances"]) == (MESHES, INSTANCES)
    assert 40_000 <= campus["embree"] < 50_000
    assert math.isclose(math.hypot(*campus["ray"]), 1, abs_tol=1e-5)
    assert (
        campus["sun_diameter"]
        == json.loads(FLIGHT.read_text())["swatches"]["dapple"][2]
    )
    for name, (_, _, w, h, r, _) in regions.items():
        tile = info["layers"][name]
        assert re.fullmatch("[0-9a-f]{64}", tile["sha256"])
        assert 0 < tile["covered"] <= w * h * r * r and 0 < tile["mean_sky_blocked"] < 1
        assert 0 < tile["mean_sun_blocked"] <= 1 and tile["bytes"] > 0


def layers(folder, capture, pilot=False):
    def read(key):
        return json.loads((folder / (key + ".json")).read_text())

    spec = read("input")
    regions = PILOTS if pilot else REGIONS
    info = {**spec, "campus": read("campus"), "layers": {k: read(k) for k in regions}}
    audit(info, capture, regions)
    packets = []
    for name, region in regions.items():
        text = (folder / (name + ".txt")).read_text()
        checked(text, region, info["layers"][name])
        packets.append(text)
    return info, packets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--folder", help=f"new or matching folder in {BASE}")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not __debug__ or not 1 <= args.threads <= 16 or Path.cwd() != ROOT:
        raise SystemExit(
            "Run at the project root with checks enabled and 1–16 threads."
        )
    name = args.folder or ("light-pilot" if args.pilot else FOLDER.name)
    folder = BASE / name
    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,29}", name) or folder.is_symlink():
        raise ValueError("Expected a local working folder")
    if not args.verify:
        bake(folder, args.threads, args.pilot)
    info, _ = layers(folder, recipe()["capture"], args.pilot)
    print("CHECKED LIGHTING", info["campus"], info["layers"])


if __name__ == "__main__":
    main()
