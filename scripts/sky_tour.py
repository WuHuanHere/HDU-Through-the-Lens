"""Assemble and check an offline, single-file, multi-time tour of the locked 72 scene."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from produce_sky import digest
from scipy.ndimage import map_coordinates
from sky_spheres import FINAL, VERSION, confirm, read
from sky_visit import check_tour
from sky_walk import PLATES, STATIONS
from tour import plan, write_tour

REFERENCE = {
    "WinterAvenue-Winter": "sky-watch/snow/WinterAvenue.png",
    "WinterLibrary-Snow": "cover/WinterLibrary.png",
    "Ripples-Blue": "cover/Ripples.png",
    "StudySeat": "sky-watch/details/StudySeat.png",
    "EastGate": "sky-watch/details/EastGate.png",
    "VineGate": "sky-watch/details/VineGate.png",
}


def preview_sphere(path, pose, w=480):
    """Recover the saved pinhole field of view from a native full sphere for testing."""
    h = w * 9 // 16
    step = pose["sensor_mm"] / pose["lens_mm"] / w
    x = (np.arange(w) + 0.5 - w / 2) * step
    y = (h / 2 - 0.5 - np.arange(h)) * step
    rays = (
        np.asarray(pose["forward"])
        + np.outer(x, pose["right"])[None, :, :]
        + np.outer(y, pose["up"])[:, None, :]
    )
    x, y, z = rays.transpose((2, 0, 1))
    longitudes = np.arctan2(x, y) / (2 * np.pi)
    latitudes = np.arctan2(z, np.hypot(x, y)) / np.pi
    with Image.open(path) as im:
        pano = np.asarray(im.convert("L"))
    height, width = pano.shape
    assert height * 2 == width == pose["width"]
    u = (0.5 + longitudes) * width - 0.5
    v = np.clip((0.5 - latitudes) * height - 0.5, 0, height - 1)
    return map_coordinates(pano, (v, u), order=1, mode="grid-wrap", output=np.float32)


def pinhole(folder, key):
    pose = read(folder / (key + ".json"))
    test = preview_sphere(folder / (key + ".png"), pose)
    src = Path("renders") / VERSION / REFERENCE[key]
    with Image.open(src) as im:
        assert im.width * 9 == im.height * 16
        grey = im.convert("L").resize(test.shape[::-1], Image.Resampling.LANCZOS)
        ref = np.asarray(grey, dtype="f")

    # Average over cells to avoid interpreting differences in the two
    # pixel footprints as changes in camera direction.
    def cells(a):
        h, w = a.shape
        return a.reshape(h // 5, 5, w // 5, 5).mean(axis=(1, 3)).ravel()

    a, b = cells(ref), cells(test)
    row = {
        "reference": str(src),
        "reference_sha256": digest(src),
        "luma_correlation": round(float(np.corrcoef(a, b)[0, 1]), 6),
        "mean_abs_luma": round(float(np.abs(a - b).mean()), 5),
        "same_light_profile": key not in ("EastGate", "VineGate"),
    }
    print(key, row["luma_correlation"], row["mean_abs_luma"], flush=True)
    return row


# Viewport framing only. Original lens bearing remains in the snapshot so
# comparisons with the parallel rectilinear cameras use the actual transforms.
FRAMING = {
    "ArrivalWalk": {"turn": 9, "portrait": 9, "lift": 5, "fov": 97},
    "StudySeat": {"fov": 74},
    # In the pilot the approaching athlete centres ~22° to the left of
    # this bearing at "Set", ~23° to the right at "Go". Keep a single
    # direction through all four phases, including on a tall phone.
    "TakeYourMarks": {"turn": 26, "fov": 91, "portraitFov": 110},
    "Ripples": {"fov": 77},
}


def station_specs(folder, plans):
    rows = []
    order = list(PLATES)
    for s in STATIONS:
        row = read(folder / (s["variants"][0]["plate"] + ".json"))
        x, y, z = row["xyz"]
        side = int(x > 1500)
        sx, sy, ww, hh = plans[side]["bounds"]
        assert sx < x < sx + ww and sy < -y < sy + hh, (s["key"], x, y)
        variants = [{**v, "image": order.index(v["plate"])} for v in s["variants"]]
        assert all(v["plate"] in PLATES for v in variants)
        rows.append(
            {
                **s,
                "x": round(x, 2),
                "y": round(-y, 2),
                "z": round(z, 2),
                "side": side,
                "variants": variants,
                "phase": variants[s["default"]]["label"],
                "yaw": round(row["yaw"], 4),
                "tilt": round(row["tilt"], 4),
                "start": FRAMING.get(s["key"], {}),
            }
        )
    assert [q["image"] for s in rows for q in s["variants"]] == list(range(len(order)))
    return rows


def main(folder, trial):
    spec = read(folder / "source.json")
    assert spec["revision"] == VERSION and spec["trial"] == trial
    assert spec["sha256"] == digest(spec["scene"]) and spec["stations"] == STATIONS
    assert all(
        digest("scripts/" + key + ".py") == sha for key, sha in spec["scripts"].items()
    )
    assert spec["projection"] == "EQUIRECTANGULAR"
    if not trial:
        assert (
            spec["width"] == 4096 and spec["height"] == 2048 and spec["samples"] == 64
        )
    index = read(folder / "plates.json")
    assert set(index) <= PLATES.keys()
    confirm(folder, spec, index)
    proof = {k: pinhole(folder, k) for k in REFERENCE if k in index}
    if trial and set(index) != PLATES.keys():
        print("Trial perspective comparisons", len(proof), flush=True)
        return
    assert set(index) == PLATES.keys()
    assert all(info["luma_correlation"] > 0.85 for info in proof.values())
    layers = plan(VERSION)
    context = {
        "version": VERSION,
        "width": spec["width"],
        "samples": spec["samples"],
        "plans": layers,
        "preview": trial,
        "views": station_specs(folder, layers),
    }
    dst = Path("scratch" if trial else "output") / ("HDU-360-" + VERSION + ".html")
    extra = {
        "reference_comparison": proof,
        "method": "Each comparison reduces a projected rectilinear field to 480 x 270 luma and averages 5 x 5 cells. EastGate and VineGate intentionally use the passage and dappled light settings. Correlation tests direction and framing only. The tour stores independent Cycles spheres as WebP.",
        "template_sha256": digest("docs/tour.html"),
        "webp_quality": 94,
    }
    write_tour(folder, dst, context, list(PLATES), quality=94, extra=extra)
    if not trial:
        check_tour(VERSION, spec["sha256"])
        print("Verified", len(STATIONS), "stations and", len(index), "embedded WebPs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trial", action="store_true")
    args = p.parse_args()
    if args.trial:
        from sky_spheres import TEST

        main(TEST, True)
    else:
        main(FINAL, False)
