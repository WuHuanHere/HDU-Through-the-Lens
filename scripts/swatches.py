"""Optional colour comparisons, all private source files remain in references.

Only compare medians in the same orientation or calculate relative displayed
contrasts. No claimed albedo or white balance recovery from compressed images.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

FACES = {
    "Wenyi4S": (
        "0203_0014",
        {
            "tile": (238, 166, 757, 181),
            "top_white": (834, 203, 850, 218),
            "return_yellow": (843, 256, 861, 268),
            "window_rows": (216, 251, 742, 344),
        },
    ),
    "Wenyi2": ("0203_0449", {"window_rows": (221, 298, 660, 420)}),
}


def sample(path, rect):
    with Image.open(path) as im:
        assert im.width in (992, 1024)
        a = np.asarray(im.convert("RGB").crop(rect), float).reshape(-1, 3)
    return np.median(a, axis=0), round(float(np.mean((a[:, 0] - a[:, 2]) > 29)), 3)


def compare(version, folder):
    outputs = {}
    for cam, (clip, swatches) in FACES.items():
        slots = {}
        for k, path in (
            ("photograph", Path("references/survey/study") / (clip + "-detail.jpg")),
            ("cycles", Path("renders") / version / folder / (cam + ".png")),
        ):
            patches = {key: sample(path, box) for key, box in swatches.items()}
            row = {
                "median_rgb": {j: v[0].tolist() for j, v in patches.items()},
                "warm_pixels_fraction_in_window_rows": patches["window_rows"][1],
            }
            if "tile" in patches:
                white = patches["top_white"][0]
                row["tile_over_white"] = (patches["tile"][0] / white).round(3).tolist()
                row["yellow_over_white"] = (patches["return_yellow"][0] / white).round(3).tolist()
            slots[k] = row
        outputs[cam] = slots
    return dict(
        version=version,
        folder=folder,
        origin="0203, frames 14 and 449, same rectangles as wenyi_fit.py.",
        limitations="Medians in displayed RGB. Lighting, white balance, shadows, radial distortion, vegetation and compression differ. Warm pixels (R-B > 29) include other objects. An indicative check only. Not reflectance.",
        comparisons=outputs,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("--folder", default="registration")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    rec = json.dumps(compare(args.version, args.folder), indent=2) + "\n"
    if args.write:
        (Path("data/metadata") / (args.version + "-colour.json")).write_text(rec)
    print(rec)
