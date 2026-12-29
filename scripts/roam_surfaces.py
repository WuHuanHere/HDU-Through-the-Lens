"""Small metric material table for WebGL 2.

Decode only the licensed maps used by the campus. Pack variation, tangent
normal XY and roughness into one layer per surface. The WebGL viewport keeps
the material tint and identity carried by the mesh. No reference photos.
"""

import base64
import hashlib
import json
import subprocess
import tempfile
import zlib
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
from finish_maps import CATALOG, validate
from finish_maps import ROOT as FINISHES
from produce_sky import ROOT, digest
from walk_edition import BASE, V

SIDE = 512
SOURCES = (
    "red_brick",
    "clean_asphalt",
    "asphalt_07",
    "grass_ground",
    "granite_tile_03",
    "brushed_concrete_03",
    "grey_plaster_02",
    "bark_platanus",
    "epdm",
)
CACHE = BASE / "relief-1"
TRACK = Path("assets/cache", V + "-epdm.png")
MATERIALS = Path("data/metadata", V + "-surfaces.json")
WIDTH = SIDE * SIDE * 4


def files():
    """Return fixed ordering and authors' original maps, retaining their receipts."""
    spec = json.loads(CATALOG.read_text())
    assert spec["license"] == "CC0-1.0" and spec["provider"] == "Poly Haven"
    ledger = {}
    for name in SOURCES[:-1]:
        row = spec["surfaces"][name]
        group = {}
        for channel in (
            "Diffuse",
            "Rough",
            "Displacement" if name == "bark_platanus" else "nor_gl",
        ):
            ref = row["maps"][channel]
            url = urlsplit(ref["url"])
            assert url.hostname == "dl.polyhaven.org" and url.scheme == "https"
            p = FINISHES / Path(url.path).name
            assert (
                p.suffix == ".jpg"
                and not p.is_symlink()
                and p.resolve().is_relative_to(ROOT / FINISHES)
            )
            assert validate(p.read_bytes(), ref), p
            group[channel] = {"file": str(p), "sha256": digest(p)}
        ledger[name] = group
    proof = json.loads(MATERIALS.read_text())["masks"]["epdm"]
    assert not TRACK.is_symlink() and proof["sha256"] == digest(TRACK)
    assert proof["span_m"] == 0.486 and proof["width"] == proof["height"] == 2048
    ledger["epdm"] = {"channels": {"file": str(TRACK), "sha256": proof["sha256"]}}
    return ledger


def raw_map(item, rgb=False):
    path = Path(item["file"])
    assert path.is_file() and not path.is_symlink() and digest(path) == item["sha256"]
    fmt = "rgb24" if rgb else "gray"
    # Match the bottom-up texture orientation in Blender. The nor_gl channels
    # are stored as data. No display transfer or extra colour look is applied.
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(path),
            "-filter_threads",
            "1",
            "-vf",
            f"scale={SIDE}:{SIDE}:flags=area:out_range=full,format={fmt},vflip",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            fmt,
            "-",
        ]
    )
    shape = (SIDE, SIDE, 3) if rgb else (SIDE, SIDE)
    return np.frombuffer(raw, dtype="u1").reshape(shape)


def slopes(height, span, gain):
    z = height.astype("f") * (gain * height.shape[0] / (510 * span))
    du, dv = (np.roll(z, 1, axis=a) - np.roll(z, -1, axis=a) for a in (1, 0))
    inv = 127.5 / np.sqrt(1 + du * du + dv * dv)
    return np.rint(np.stack((du * inv, dv * inv), axis=2) + 127.5).astype("u1")


def combine(y, normal, r):
    """R stores achromatic variation. A solid base remains unchanged at a distance."""
    assert y.shape == r.shape == normal.shape[:2] and normal.shape[-1] == 2
    signal = y.astype("f")
    signal -= signal.mean()
    gain = min(4.7, 30 / max(1, float(signal.std())))
    contrast = np.rint(np.clip(signal * gain + 128, 0, 255)).astype("u1")
    # The plaster scan has ~10/255 constant tilt in both tangent channels.
    # A periodic finish must converge to the mesh normal as its mip level
    # increases. Retain the texture's local deviations on each side.
    bias = np.rint(np.mean(normal, axis=(0, 1))).astype("i2") - 128
    assert np.abs(bias).max() <= 24
    directions = np.clip(normal.astype("i2") - bias, 0, 255).astype("u1")
    return np.dstack((contrast, directions, r))


def encode(name, inputs):
    if name == "epdm":
        raw = raw_map(inputs["channels"], True)
        return combine(raw[:, :, 0], slopes(raw[:, :, 1], 0.486, 0.00135), raw[:, :, 2])
    if name == "bark_platanus":
        normal = slopes(raw_map(inputs["Displacement"]), 1.5, 0.027)
    else:
        normal = raw_map(inputs["nor_gl"], True)[:, :, :2]
    return combine(raw_map(inputs["Diffuse"]), normal, raw_map(inputs["Rough"]))


def compress(layer):
    assert layer.dtype == np.uint8 and layer.shape == (SIDE, SIDE, 4)
    flat = layer.transpose(2, 0, 1).copy(order="C").tobytes()
    assert len(flat) == WIDTH
    return base64.b64encode(zlib.compress(flat, 7)).decode(), hashlib.sha256(
        flat
    ).hexdigest()


def check(packet, signed):
    raw = base64.b64decode(packet, validate=True)
    f = zlib.decompressobj()
    payload = f.decompress(raw, WIDTH + 1)
    assert f.eof and not f.unused_data and len(payload) == WIDTH
    assert hashlib.sha256(payload).hexdigest() == signed
    plane = np.frombuffer(payload, dtype="u1").reshape(4, SIDE, SIDE)
    return plane


def bake(dest=CACHE):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    sources = files()
    with tempfile.TemporaryDirectory(prefix="materials-", dir=dest.parent) as folder:
        d = Path(folder) / "layers"
        d.mkdir()
        receipts = []
        for key in SOURCES:
            layer = encode(key, sources[key])
            packet, signed = compress(layer)
            planes = check(packet, signed)
            assert np.array_equal(planes.transpose(1, 2, 0), layer)
            means = np.mean(planes, axis=(1, 2)).round(3).tolist()
            sd = np.std(planes, axis=(1, 2)).round(3).tolist()
            assert all(120 < b < 136 for b in means[:3]) and min(sd[:3]) > 0.15, (
                key,
                means,
                sd,
            )
            print("MATERIAL", key, means, sd, len(packet), flush=True)
            (d / (key + ".txt")).write_text(packet)
            receipts.append({"name": key, "sha256": signed, "mean": means, "std": sd})
        index = {
            "side": SIDE,
            "layers": receipts,
            "inputs": sources,
            "maps": "R local tone, GB tangent XY, A roughness. Base colour from geometry.",
            "packing": digest(Path(__file__)),
        }
        (d / "manifest.json").write_text(json.dumps(index))
        d.rename(dest)


def audit(index):
    assert index["side"] == SIDE and [r["name"] for r in index["layers"]] == list(
        SOURCES
    )
    assert index["packing"] == digest(Path(__file__))
    assert index["inputs"] == files()


def collect(folder=CACHE):
    if not folder.exists():
        bake(folder)
    assert not folder.is_symlink()
    index = json.loads((folder / "manifest.json").read_text())
    audit(index)
    packets = []
    for item in index["layers"]:
        payload = (folder / (item["name"] + ".txt")).read_text()
        check(payload, item["sha256"])
        packets.append(payload)
    return index, packets


if __name__ == "__main__":
    assert Path.cwd() == ROOT and __debug__
    CACHE.parent.mkdir(exist_ok=True, parents=True)
    spec, packets = collect()
    print("CHECKED", len(packets), sum(map(len, packets)), "encoded bytes")
