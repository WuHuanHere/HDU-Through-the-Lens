"""Compare a new D14 sample against the signed HD master at the same pixels.

Run in the OpenCV environment. Restrict a pilot to the three interiors whose
neighbours were also rendered. Measure both motion directions and reproduce
the original grade before scoring any alternative. Never grade across a cut.
"""

import argparse
import fcntl
import math
from pathlib import Path
from statistics import median

import compare_light
import cv2 as cv
import numpy as np
import rooms_study as study
import stabilize_light
import temporal
import verify_detail
from axis_uhd import FEATURE, META, cpu_logs, doc
from produce_sky import ROOT, digest, save

HD = Path("renders/xiasha76-post-1920")
FROM, TO = study.FIRST, study.LAST
NATIVE = study.BASE
DEST = study.STUDY
REPORT = DEST / "test.json"
NAME = study.SHOT["name"]
FILTERS = ("area", "quarter", "tent", "lanczos")
POSITIVE_KERNELS = {
    # Interpolate between integrating a 2x2 square and the symmetric tent.
    # The quarter kernel is 1/4 square, 3/4 tent in each dimension.
    "quarter": (3, 13, 13, 3),
    "tent": (1, 3, 3, 1),
}
METHOD = (
    "D14 RGB PNGs at 1920x1080. Compare the delivered 48-sample HD frame to "
    "the same pose rendered at 3840x2160, 72 samples, CPU OIDN. Three "
    "non-overlapping consecutive triples. Apply the existing temporal filter "
    "only to the centre. Neighbours are pre-filter images in every comparison. "
    "LK uses the same tracked positions in each pair of versions, evaluated "
    "in both orders. DIS is a separate 640x360 test with independent flow. "
    "Strong/medium are Sobel RMS ratios on the original edge masks. "
    "Contrast is not a direct measure of architectural accuracy."
)


def reduce_frame(frame, method):
    """Grid centres are (2i + 0.5, 2j + 0.5) in the original image."""
    h, w, channels = frame.shape
    if w % 2 or h % 2 or channels != 3 or frame.dtype != np.uint8:
        raise ValueError("Expected an even-sized RGB8 frame")
    if method in POSITIVE_KERNELS:
        k = np.array(POSITIVE_KERNELS[method], np.float32)
        k /= k.sum()
        return cv.sepFilter2D(frame, -1, k, k, anchor=(1, 1))[::2, ::2].copy()
    if method not in ("area", "lanczos"):
        raise ValueError(method)
    return cv.resize(
        frame,
        (w // 2, h // 2),
        interpolation=cv.INTER_AREA if method == "area" else cv.INTER_LANCZOS4,
    )


def clean(triple):
    a, b, c = (stabilize_light.plane(x, 1280) for x in triple)
    result, info = stabilize_light.clean(
        *triple,
        temporal.pair(a, b),
        temporal.pair(b, c),
        temporal.grid(triple[1]),
        temporal.grid(b),
        0.59,
    )
    assert info["max_change"] <= 7
    return triple[0], result, triple[2]


def motion(images):
    a, b, c = (stabilize_light.plane(x, 640) for x in images)
    return temporal.compare(
        a, b, c, temporal.pair(a, b), temporal.pair(b, c), temporal.grid(b)
    )


def compare(old, new):
    a = tuple(map(temporal.luma, old))
    b = tuple(map(temporal.luma, new))
    points = compare_light.layout(a[1].shape)
    left = compare_light.triple(*zip(a, b, strict=True), points)
    right = compare_light.triple(*zip(b, a, strict=True), points)
    assert left["matched"] > 0 and right["matched"] > 0
    detail = verify_detail.measure(old[1], new[1])
    ratios = {
        k: round(math.sqrt(detail[k][2] / detail[k][1]), 6)
        for k in ("strong", "medium")
        if detail[k][1]
    }
    return {
        "original_track": left,
        "new_track": right,
        "contrast": ratios,
        "mean_absolute_difference": detail["mean_change"],
        "mean_bias": round(float(b[1].mean() - a[1].mean()), 6),
        "dis": motion(new),
    }


def sources(pilot):
    spec = study.recipe()
    with cpu_logs(study.core):
        native = study.validate(NATIVE, spec, pilot)
    movie = doc(META / "film-xiasha76-1920.json")
    assert movie["scene_sha256"] == spec["sha256"]
    assert digest(FEATURE / "frames.json") == movie["frames_sha256"]
    assert digest(FEATURE / "source.json") == movie["spec_sha256"]
    proof = HD / f"{FROM}-{TO}.json"
    assert digest(proof) == movie["post"][13]["receipt_sha256"]
    assert doc(proof)["input"]["shot"] == NAME
    assert doc(proof)["input"]["range"] == [FROM, TO]
    graded = {str(r["frame"]): r for r in doc(proof)["frames"]}
    raw = doc(FEATURE / "frames.json")
    indices = study.PILOT if pilot else range(FROM, TO + 1)
    return {
        f: {
            k: mapping[str(f)]["sha256"]
            for k, mapping in (("native", native), ("raw", raw), ("post", graded))
        }
        for f in indices
    }


def read_frames(folder, inputs, channel, start, stop):
    for i in range(start, stop + 1):
        p = folder / f"{i}.png"
        assert p.is_file() and not p.is_symlink()
        im = verify_detail.image(p, inputs[i][channel])
        assert im.shape == ((2160, 3840, 3) if channel == "native" else (1080, 1920, 3))
        yield im


def study_triple(centre, inputs):
    a, b = centre - 1, centre + 1
    before = clean(list(read_frames(FEATURE, inputs, "raw", a, b)))
    expected = next(read_frames(HD, inputs, "post", centre, centre))
    assert np.array_equal(before[1], expected), (
        "Cannot reproduce original HD processing"
    )
    results = {"centre": centre, "original": motion(before)}
    native = list(read_frames(NATIVE, inputs, "native", a, b))
    for method in FILTERS:
        trial = clean([reduce_frame(im, method) for im in native])
        results[method] = compare(before, trial)
        print(
            centre,
            method,
            results[method]["dis"],
            results[method]["contrast"],
            flush=True,
        )
    return results


def summarize(rows):
    out = {}
    for method in FILTERS:
        data = [r[method] for r in rows]

        def mid(seq):
            return round(median(seq), 6)

        out[method] = {
            "contrast": {
                key: mid(v["contrast"][key] for v in data)
                for key in ("strong", "medium")
            },
            "peak_absolute_bias": max(abs(v["mean_bias"]) for v in data),
            "original_track": {
                stage: mid(v["original_track"][label]["p95"] for v in data)
                for stage, label in (("old", "raw"), ("new", "post"))
            },
            "new_track": {
                stage: mid(v["new_track"][label]["p95"] for v in data)
                for stage, label in (("old", "post"), ("new", "raw"))
            },
            "dis": {
                "old": mid(r["original"]["p95"] for r in rows),
                "new": mid(v["dis"]["p95"] for v in data),
            },
        }
    return out


def pilot():
    inputs = sources(True)
    rows = [study_triple(f, inputs) for f in study.CENTRES]
    report = {
        "method": METHOD,
        "frames": {str(k): v for k, v in inputs.items()},
        "recipe_sha256": digest(NATIVE / "source.json"),
        "tools": {"opencv": cv.__version__, "numpy": np.__version__},
        "scripts": {
            n: digest(Path("scripts") / (n + ".py"))
            for n in (
                "rooms_detail",
                "rooms_study",
                "compare_light",
                "verify_detail",
                "stabilize_light",
                "temporal",
            )
        },
        "rows": rows,
        "summary": summarize(rows),
    }
    if REPORT.exists():
        assert doc(REPORT) == report
    else:
        save(REPORT, report)
    print("SAMPLING COMPARISON", report["summary"], flush=True)


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run checked Python from the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("try",))
    parser.parse_args()
    cv.setNumThreads(3)
    if DEST.resolve() != ROOT / DEST:
        raise ValueError("Expected a separate local work directory")
    DEST.mkdir(exist_ok=True, parents=True)
    with (DEST / ".lock").open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pilot()
