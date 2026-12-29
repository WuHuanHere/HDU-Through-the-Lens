"""Read the retained 65 lake frame and the finished 76 stills at 1080p.

This is a texture comparison, not a geometric registration. Differences in
time, composition, water coverage and grading are all present. No still from
the previous film enters the current film or the portable work package.
"""

import argparse
import json
from pathlib import Path

import cv2 as cv
import lake_cut
import native_compare
import numpy as np
import rooms_detail
from axis_uhd import doc
from produce_sky import ROOT, digest
from temporal import luma
from verify_detail import image

REF = Path("renders/xiasha65-feature-3840-s32")
REF_SHA = "2052d8c481855066d565742b89a2963b230a855417b22d8b6262fb3bd52f10ce"
PRINT = Path("data/metadata/xiasha76-detail-print.json")
OUTPUT = PRINT.with_name("xiasha76-lake-reference.json")
WINDOWS = native_compare.WINDOWS[18]
STEM = "57825-57968.json"


def texture(roi):
    """Orientation from the structure tensor of the fine luminance band."""
    f = np.float32(roi)
    v = cv.GaussianBlur(f, (0, 0), 0.65) - cv.GaussianBlur(f, (0, 0), 1.4)
    dx, dy = (cv.Scharr(v, cv.CV_32F, i, 1 - i, scale=1 / 32) for i in (1, 0))

    def mean(x):
        return np.mean(x, dtype="f8")

    a, b, c = mean(dx * dx), mean(dy * dy), mean(dx * dy)
    coherence = np.hypot(a - b, 2 * c) / max(a + b, 1e-8)
    return {
        "vertical_over_horizontal": round(float(np.sqrt(b / max(a, 1e-8))), 4),
        "orientation_coherence": round(float(coherence), 4),
    }


def analyse():
    cv.setNumThreads(1)
    y, x = np.indices((192, 1536), dtype="f")
    noise = np.random.default_rng(75).standard_normal(y.shape).astype("f")
    assert texture(noise)["orientation_coherence"] < 0.03
    assert texture(np.sin(0.4 * x + 1.2 * y))["orientation_coherence"] > 0.98
    assert texture(np.sin(0.4 * x + 1.2 * y))["vertical_over_horizontal"] > 2.5
    assert doc(REF / "frames.json")["49265"] == REF_SHA
    metrics, keys = {}, {}

    def add(label, path, sha):
        assert not path.is_symlink() and path.resolve(strict=True) == ROOT / path
        frame = image(path, sha)
        keys[str(path)] = sha
        if frame.shape == (2160, 3840, 3):
            frame = rooms_detail.reduce_frame(frame, "quarter")
        assert frame.shape == (1080, 1920, 3)
        values = native_compare.bands(frame, 18)
        x0, y0, x1, y1 = WINDOWS["water"]
        values["water"].update(texture(luma(frame)[y0:y1, x0:x1]))
        metrics[label] = values

    add("65 49265", REF / "49265.png", REF_SHA)
    row = doc(PRINT)["shots"]["18"]
    graded = Path(row["post"])
    assert graded == Path("renders/xiasha76-resolve-1920/d18-quarter/post")
    assert digest(graded / STEM) == row["png"]["checks"]["post/" + STEM]
    assert digest(lake_cut.POST / STEM) == doc(lake_cut.REPORT)["post_sha256"]
    original = doc(Path("data/metadata/film-xiasha76-1920.json"))["post"][17]
    assert digest(rooms_detail.HD / STEM) == original["receipt_sha256"]
    for frame in (57911, 57849):
        for label, folder in (
            ("HD", rooms_detail.HD),
            ("HD from 4K", graded),
            ("native-post", lake_cut.POST),
        ):
            rec = doc(folder / STEM)["frames"][frame - lake_cut.FIRST]
            assert rec["frame"] == frame
            add(f"{label} {frame}", folder / f"{frame}.png", rec["sha256"])
    return {
        "method": "Same pixel windows on 1920x1080 views. Reduce original 4K by quarter. Fine RMS DoG sigma 0.65/1.4, broad 1.4/4.0, Scharr on fine. These views are not registered.",
        "versions": {"numpy": np.__version__, "opencv": cv.__version__},
        "scripts": {
            key: digest(f"scripts/{key}.py")
            for key in (
                "lake_reference",
                "native_compare",
                "rooms_detail",
                "temporal",
                "verify_detail",
            )
        },
        "sha256": keys,
        "metrics": metrics,
        "windows": {k: list(v) for k, v in WINDOWS.items()},
    }


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run checked Python at the rendering project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    report = analyse()
    if args.save:
        with OUTPUT.open("x") as dst:
            json.dump(report, dst, indent=1, allow_nan=False)
            dst.write("\n")
    assert doc(OUTPUT) == report
    for title, windows in report["metrics"].items():
        print(
            title,
            windows["water"]["fine"],
            windows["sky"]["fine"],
            windows["water"]["orientation_coherence"],
        )
