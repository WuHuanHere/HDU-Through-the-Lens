"""Compare the red slips at No. 7 in displayed RGB, with no colour fitting.

0134_1634 is a small oblique aerial detail. NoSeven is a perpendicular
inspection. The reference neutral is the adjacent pale corner panel. The
inspection neutral is the interior of the white name disc. This explicitly
limits the interpretation to relative screen values. Compare texture spread
after averaging the render into cells the size of a distant pixel based on
the visible disc diameter. Exclude writing, lintels, glossy glazing and sky.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def measure(file, tile, control, diameter, scale):
    with Image.open(file) as img:
        a = np.asarray(img)[..., :3].astype(np.float32) / 255

    def section(rect):
        x0, y0, x1, y1 = np.rint(np.array(rect) * scale).astype(int)
        assert 0 <= x0 < x1 <= a.shape[1] and 0 <= y0 < y1 <= a.shape[0]
        return a[y0:y1, x0:x1]

    white = section(control).reshape(-1, 3)
    neutral = np.median(white, axis=0)
    p = section(tile) / neutral

    def summary(q):
        return np.round(q.astype(np.float64), 5).tolist()

    pitch = max(1, round(diameter * scale / 32))
    y, x = (n // pitch for n in p.shape[:2])
    grid = p[: y * pitch, : x * pitch].reshape(y, pitch, x, pitch, 3).mean(axis=(1, 3))
    return dict(
        size_wh=list(a.shape[1::-1]),
        tile_rect_xyxy=tile,
        control_rect_xyxy=control,
        rect_scale=scale,
        relative_rgb=summary(p.mean(axis=(0, 1))),
        control_rgb=summary(neutral),
        native_std=summary(p.std(axis=(0, 1))),
        sample_width=pitch,
        samples=x * y,
        matched_std=summary(grid.std(axis=(0, 1))),
    )


def compare(scene, folder):
    ref = ROOT / "references/survey/study/0134_1634.jpg"
    path = ROOT / "renders" / scene / folder / "NoSeven.png"
    with Image.open(path) as img:
        scale = img.width / 1536
        assert img.width * 9 == img.height * 16
    real = measure(ref, (2510, 803, 2576, 852), (2721, 798, 2767, 850), 32, 1)
    model = measure(path, (126, 83, 485, 756), (703, 304, 807, 333), 452, scale)
    delta = np.subtract(model["relative_rgb"], real["relative_rgb"])
    return dict(
        scene=scene,
        folder=folder,
        view="NoSeven",
        reference="0134_1634",
        model=model,
        reference_sample=real,
        relative_rgb_difference=delta.round(5).tolist(),
        interpretation="Ratios to adjacent light areas in encoded RGB. Different white surfaces and views. Scale via disc diameter. Excludes optical and codec effects. Neither albedo nor an independent validation.",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("scene")
    p.add_argument("--folder", default="test")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    doc = compare(args.scene, args.folder)
    data = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    if args.write:
        (ROOT / "data/metadata" / (args.scene + "-facing.json")).write_text(data)
    print(data, end="")
