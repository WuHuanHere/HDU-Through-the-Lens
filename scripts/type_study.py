"""Check the hand-drawn Xinda letterforms against local print-sized samples."""

import json
from pathlib import Path

import numpy as np
import shapely as sg
from letterpress import profile
from PIL import Image
from placards import cut


def compare():
    data = json.loads(Path("data/metadata/xinda-study.json").read_text())["lettering"]
    thumb = np.array(Image.open("references/guide21/28.jpg")).mean(2)
    result = {}
    for c, row in data.items():
        x, y, a, b = row["bounds_px"]
        crop = thumb[y:b, x:a]
        xx, yy = np.meshgrid(
            (np.arange(a - x) + 0.5) / (a - x) - 0.5, 0.5 - (np.arange(b - y) + 0.5) / (b - y)
        )
        result[c] = {}
        for name, path in [("Noto Sans CJK SC Bold", profile(c)), ("redrawn", cut(c))]:
            mask = sg.contains_xy(path, xx, yy)

            def iou(ref):
                return round(float(np.sum(mask & ref) / np.sum(mask | ref)), 4)

            result[c][name] = [iou(crop < level) for level in [125, 135, 145]]
    return dict(
        reference="HDU guide 2021 image 28",
        metrics="In-sample intersection / union using the same tight bounding boxes. Thresholds at mean RGB 125 / 135 / 145. No optical distortion compensation. Not an independent validation or typeface identification.",
        scores=result,
    )


if __name__ == "__main__":
    r = compare()
    Path("data/metadata/placard-study.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=2) + "\n"
    )
    print(r["scores"])
