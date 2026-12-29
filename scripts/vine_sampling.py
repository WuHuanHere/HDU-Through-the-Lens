"""Short, controlled D15 sampling study. Run under the OpenCV post environment.

Two RGB sequences are rendered before stabilization, without any grading.
Both questions are deliberately kept separate. Do stationary, low-gradient
regions get quieter at 96 samples? Do excursions on tracked objects change?
The samples overlap in the renderer. The longer run is not ground truth.
"""

from pathlib import Path
from statistics import median

import cv2 as cv
import numpy as np
from compare_light import digest, doc, layout, save, summary, triple
from produce_sky import ROOT, load_records

BASE = Path("scratch/xiasha73-arbor-study")
META = Path("data/metadata/xiasha73-sampling.json")
TRACK = range(57447, 57452)
ALL = [57417, *TRACK, 57464, 57512]
METHOD = (
    "Eight PNG pairs with identical scene, device, build, lights, camera, seed, "
    "shutter, denoiser and dimensions. Vary only the sample count. Compute "
    "OpenCV BGR-to-gray at 1920x1080. The flat patch mask is shared, based on "
    "a 5x5 spatial range < 13 on the pair-average image, with values from 12 "
    "through 234. Use the RMS of the four-neighbour Laplacian divided by "
    "sqrt(20) as a texture-plus-noise proxy. It cannot distinguish fine "
    "geometry from noise. Three consecutive frame triples are matched with "
    "pyramidal Lucas-Kanade as in compare_light, once from each sample "
    "count to expose selection bias. Raw refers to the tracking source and "
    "post to the other sample count. These measurements precede all temporal "
    "processing and are not a verdict on a 4K movie."
)


def load_set(samples):
    folder = BASE / f"s{samples}"
    spec = doc(folder / "source.json")
    assert spec["revision"] == "xiasha73"
    assert spec["scene"] == "scenes/xiasha73.blend"
    assert spec["sha256"] == digest(Path(spec["scene"]))
    assert spec["ranges"] == [
        [57417, 57417],
        [57447, 57451],
        [57464, 57464],
        [57512, 57512],
    ]
    assert (spec["width"], spec["height"], spec["fps"]) == (1920, 1080, 24)
    for name, sha in spec["scripts"].items():
        assert digest(Path("scripts", name + ".py")) == sha
    frames = load_records(folder, spec, True)
    assert set(frames) == {str(i) for i in ALL}
    assert all(q["samples"] == samples for q in frames.values())
    for shot in spec["shots"]:
        assert shot.pop("samples") == samples
    images = {}
    for i in ALL:
        rgb = cv.imread(str(folder / f"{i}.png"), cv.IMREAD_COLOR)
        assert rgb.shape == (1080, 1920, 3)
        images[i] = cv.cvtColor(rgb, cv.COLOR_BGR2GRAY)
    note = {
        "source_sha256": digest(folder / "source.json"),
        "frames_sha256": digest(folder / "frames.json"),
        "samples": samples,
        "images": {str(i): frames[str(i)]["sha256"] for i in ALL},
        "seconds": [frames[str(i)]["seconds"] for i in ALL],
    }
    return spec, images, note


def regions(a, b):
    mean = cv.addWeighted(a, 0.5, b, 0.5, 0)
    kernel = np.ones((5, 5), dtype=np.uint8)
    span = cv.dilate(mean, kernel) - cv.erode(mean, kernel)
    mask = (span < 13) & (mean >= 12) & (mean <= 234)
    mask[[0, -1], :] = False
    mask[:, [0, -1]] = False
    assert mask.any()
    row = {"flat": int(mask.sum())}
    for key, image in zip(("s34", "s96"), (a, b), strict=True):
        patch = cv.Laplacian(image, cv.CV_32F)[mask]
        row[key] = {
            "flat_rms": round(float(np.sqrt(np.mean(patch**2, dtype="f8") / 20)), 5),
            "below_6_pct": round(float((image < 6).mean() * 100), 5),
            "above_249_pct": round(float((image > 249).mean() * 100), 5),
            "mean": round(float(image.mean()), 5),
        }
    return row


def tracks(first, second):
    grid = layout(first[57447].shape)
    rows = []
    for i in list(TRACK)[1:-1]:
        test = [(first[j], second[j]) for j in (i - 1, i, i + 1)]
        rows.append({"frame": i, **triple(*test, grid)})
    stats = summary(rows)
    assert stats["valid_triples"] == stats["triples"] == 3
    return {"samples": rows, "summary": stats}


def make():
    assert __debug__ and Path.cwd() == ROOT
    cv.setNumThreads(2)
    low, a, before = load_set(34)
    high, b, after = load_set(96)
    assert low == high
    assert not set(before["images"].values()).intersection(after["images"].values())
    rows = [{"frame": i, **regions(a[i], b[i])} for i in ALL]
    result = {
        "study": METHOD,
        "revision": low["revision"],
        "scene_sha256": low["sha256"],
        "opencv": cv.__version__,
        "numpy": np.__version__,
        "code": {
            key: digest(Path("scripts", key + ".py"))
            for key in ("vine_sampling", "compare_light")
        },
        "inputs": [before, after],
        "rows": rows,
        "track34": tracks(a, b),
        "track96": tracks(b, a),
        "medians": {
            key: {
                field: round(median(row[key][field] for row in rows), 5)
                for field in rows[0][key]
            }
            for key in ("s34", "s96")
        },
    }
    if META.exists():
        assert doc(META) == result
    else:
        save(META, result)
    print("SAMPLE COMPARISON", result["medians"])
    for source in ("track34", "track96"):
        print(source, result[source]["summary"]["medians"])


if __name__ == "__main__":
    make()
