"""Independent full decode of the seven-shot Daybreak UHD passage.

Match the same editorial moment in the existing 96-second print against
both neighbours. Inspect native luma levels and measure motion-compensated
excursions only within shots. Neither test implies a guarantee of no shimmer.
"""

import hashlib
import tempfile
from pathlib import Path
from statistics import median

import cv2 as cv
import film_tones
import numpy as np
import temporal
from daybreak_arc_contract76 import (
    COUNT,
    CUES,
    CUTS,
    END,
    MOVIE,
    PRINT_4K,
    REVIEW,
    SIZE,
    START,
    WORK,
    layout,
)
from daybreak_arc_sources76 import FEATURE, check_edit
from daybreak_assets76 import EDIT
from daybreak_edit76 import FILM, TOTAL
from daybreak_sources76 import doc, save_new, sha
from PIL import Image
from produce_sky import ROOT

HD_MOTION = REVIEW.with_name("xiasha76-daybreak-motion.json")
HD_SIZE = (1920, 1080)
METHOD = (
    "For each decoded 3840x2160 BT.709 Y plane compare the 480x270 BOX mean "
    "absolute difference to the corresponding 1920x1080 Daybreak print and "
    "to both neighbouring presentation times, including the cut edges. "
    "Separate 640x360 DIS three-frame motion audit uses no tracks between cuts. "
    "Dark and bright counts are screening indicators, not a perceptual verdict."
)


def small(plane, size):
    return np.asarray(
        Image.frombytes("L", size, plane).resize((480, 270), Image.Resampling.BOX),
        dtype=np.uint8,
    )


def correspondence(uhd, hd):
    assert len(hd) == 3 and uhd.shape == hd[1].shape
    values = [float(cv.absdiff(uhd, other).mean()) for other in hd]
    # Lower error for the intended frame than either of its neighbours.
    return round(values[1], 6), round(min(values[0], values[2]) - values[1], 6)


def assess():
    hd = [
        small(data, HD_SIZE)
        for k, data in film_tones.planes(FILM, HD_SIZE, 0, TOTAL)
        if START - 1 <= k <= END
    ]
    assert len(hd) == COUNT + 2
    tones = []
    scores = []
    hashes = set()
    for n, plane in film_tones.planes(MOVIE, SIZE, 0, COUNT):
        hashes.add(hashlib.sha256(plane).digest())
        tones.append(film_tones.inspect(plane, SIZE, n + 1))
        e, margin = correspondence(small(plane, SIZE), hd[n : n + 3])
        scores.append((e, margin))
    assert len(hashes) == len(tones) == len(scores) == COUNT
    per_shot = []
    windows = []
    for t in CUTS:
        start, end = t.start - START, t.stop - START
        part = scores[start:end]
        error, margin = zip(*part, strict=True)
        assert len(part) == t.size
        flags = [j + start + 1 for j, (e, m) in enumerate(part) if m <= 0]
        info = {
            "name": t.camera,
            "frames": len(part),
            "median_error": round(median(error), 6),
            "maximum_error": max(error),
            "worst_frame": start + error.index(max(error)) + 1,
            "minimum_margin": min(margin),
            "uncertain": flags,
        }
        print("ALIGNED", info, flush=True)
        assert max(error) < 6 and not flags, info
        per_shot.append(info)
        windows.append({"name": t.camera, "first": start + 1, "last": end})
    stats = film_tones.summary(tones, windows)
    stats.pop("sequence")
    return {
        "hd_sha256": FEATURE,
        "distinct_luma_planes": len(hashes),
        "closest_presentations": COUNT,
        "shots": per_shot,
        "tones": stats,
    }


def motion():
    old = doc(HD_MOTION)
    assert old["sha256"] == FEATURE and old["edl_sha256"] == sha(EDIT)
    with tempfile.TemporaryDirectory(dir=WORK) as d:
        report = Path(d) / "flow.json"
        temporal.measure(
            temporal.read_clip(MOVIE, 640),
            [(t.camera, t.size) for t in CUTS],
            report,
            str(MOVIE),
        )
        data = doc(report)
    assert (
        data["frames"] == COUNT
        and sum(row["triples"] for row in data["shots"]) == COUNT - 2 * len(CUTS) == 850
    )
    for t, row, prior in zip(CUTS, data["shots"], old["shots"][12:19], strict=True):
        assert t.camera == row["name"] == prior["name"]
        assert (
            t.size == row["frames"] == prior["frames"] and row["triples"] == t.size - 2
        )
        worst = row["worst"]
        f = worst["frame"] + START
        assert t.start + 1 < f < t.stop
        worst["full_edit_frame"] = f
        worst["source_frame"] = t.native_frame(f - 1)
        row["hd_median"] = prior["median"]
        row["hd_worst"] = prior["worst"]
    return data


def main():
    assert __debug__ and Path.cwd() == ROOT
    cv.setNumThreads(3)
    check_edit()
    print_data = doc(PRINT_4K)
    assert print_data["sha256"] == sha(MOVIE) and print_data["shots"] == layout()
    assert print_data["cues_1based"] == CUES and print_data["frames"] == COUNT
    result = {
        "method": METHOD,
        "file": str(MOVIE),
        "sha256": sha(MOVIE),
        "print_sha256": sha(PRINT_4K),
        "opencv": cv.__version__,
        "code": {
            k: sha(Path(f"scripts/{k}.py"))
            for k in ("daybreak_arc_review76", "film_tones", "temporal")
        },
        **assess(),
        "motion": motion(),
    }
    assert result["sha256"] == sha(MOVIE)
    save_new(REVIEW, result)
    print("REVIEWED", MOVIE, sha(REVIEW))


if __name__ == "__main__":
    main()
