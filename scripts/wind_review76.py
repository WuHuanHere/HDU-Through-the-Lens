"""Full-decode checks on Wind at Xiasha. Keep cut boundaries out of temporal tests."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import film_tones
import numpy as np
from wind_edit76 import FILM, FRESH, TOTAL, cues, timeline
from wind_foley76 import sha
from wind_reel76 import FF, READ, STATS, chain, conform
from wind_sources76 import EDIT, META, doc, inputs

RESULT = META / "xiasha76-wind-review.json"
MOTION = META / "xiasha76-wind-motion.json"
BASE = Path("scratch/xiasha76-wind-review")
SIZE = (1920, 1080)


def save(path, result):
    if path.exists():
        assert doc(path) == result
    else:
        with path.open("x") as f:
            f.write(
                json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
            )


def decoded():
    assert sha(FILM) == doc(STATS)["sha256"] and doc(STATS)["edl_sha256"] == sha(EDIT)
    return {"file": str(FILM), "sha256": sha(FILM), "edl_sha256": sha(EDIT)}


def measure():
    import cv2 as cv
    import temporal

    cv.setNumThreads(3)
    data = decoded()
    with tempfile.TemporaryDirectory() as d:
        final = Path(d) / "complete.json"
        temporal.measure(
            temporal.read_clip(FILM, 640),
            [(t.camera, t.size) for t in timeline()],
            final,
            str(FILM),
        )
        raw = doc(final)
    assert (
        raw["frames"] == TOTAL and sum(row["triples"] for row in raw["shots"]) == 2262
    )
    for t, row in zip(timeline(), raw["shots"], strict=True):
        assert (row["name"], row["frames"], row["triples"]) == (
            t.camera,
            t.size,
            t.size - 2,
        )
        j = row["worst"]["frame"]
        assert t.start + 1 < j < t.stop
        row["worst"]["source_frame"] = t.native_frame(j - 1)
    data.update(raw)
    data["opencv"] = cv.__version__
    data["code"] = {
        name: sha(Path("scripts") / (name + ".py"))
        for name in ("temporal", "wind_review76")
    }
    save(MOTION, data)


def visual_scores(pattern, out, path=FILM, shots=None):
    """Compare every decoded frame with the corresponding graded uncompressed input."""
    paths = timeline() if shots is None else shots
    flags = f"[0:v]{chain(paths)},setpts=PTS-STARTPTS,split=2[orig][again];[1:v]setpts=PTS-STARTPTS[avc];[avc][orig]psnr=stats_file={out}/psnr.log[print];[print][again]ssim=stats_file={out}/ssim.log"
    subprocess.run(
        [
            *FF,
            *READ,
            "-i",
            pattern,
            "-threads",
            "3",
            "-i",
            path,
            "-filter_complex_threads",
            "3",
            "-filter_complex",
            flags,
            "-an",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    count = sum(t.size for t in paths)
    result = []
    for key, metric in (("psnr", "psnr_avg"), ("ssim", "All")):
        rows = (out / (key + ".log")).read_text().splitlines()
        numbers = [int(re.search(r"n:\s*(\d+)", r)[1]) for r in rows]
        assert numbers == list(range(1, count + 1))
        values = [float(re.search(metric + r":\s*([0-9.]+)", r)[1]) for r in rows]
        result.append(values)
    return np.array(result)


def quality():
    base = decoded()
    assert doc(MOTION)["sha256"] == base["sha256"]
    rows = inputs(True)
    assert rows == doc(EDIT)["shots"]
    BASE.mkdir(exist_ok=True)
    with (
        tempfile.TemporaryDirectory(dir=BASE) as d,
        conform(Path(d) / "images", rows) as pattern,
    ):
        scores = visual_scores(pattern, Path(d))
    assert scores.shape == (2, TOTAL) and np.isfinite(scores).all()
    tones = [
        film_tones.inspect(raw, SIZE, j)
        for j, raw in film_tones.planes(FILM, SIZE, 1, TOTAL)
    ]
    shots = [
        {"name": t.camera, "first": t.start + 1, "last": t.stop} for t in timeline()
    ]
    summary = film_tones.summary(tones, shots)
    save(
        BASE / "per-frame.json",
        {"y": tones, "psnr": scores[0].tolist(), "ssim": scores[1].tolist()},
    )
    for t, shot in zip(timeline(), summary["shots"], strict=True):
        shot.update(stage=[t.first, t.last], new_camera=t.number in FRESH)
        for i, key in enumerate(("psnr_db", "ssim")):
            values = scores[i, t.start : t.stop]
            worst = int(np.argmin(values))
            shot[key] = {
                "median": round(float(np.median(values)), 6),
                "minimum": round(float(values[worst]), 6),
                "frame": t.start + worst + 1,
                "stage_frame": t.first + worst,
            }
        print(t.camera, shot["ssim"], shot["pulse"], flush=True)
    summary.pop("sequence")
    base.update(summary)
    base["motion_sha256"] = sha(MOTION)
    base["motion_triples"] = sum(x["triples"] for x in doc(MOTION)["shots"])
    base["synchronisation"] = {
        name: {"edit_frame": f + 1, "mean": tones[f]["mean"]}
        for name, f in cues().items()
    }
    base["median_psnr_db"] = round(float(np.median(scores[0])), 4)
    base["median_ssim"] = round(float(np.median(scores[1])), 6)
    base["quality_method"] = (
        "Decoded limited range BT.709 video versus full-size graded PNG inputs. SSIM All and PSNR average of three YUV planes. Low residual is not a measure of historical, photographic or geographic fidelity."
    )
    assert base["motion_triples"] == 2262 and base["median_ssim"] > 0.96
    save(RESULT, base)


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["measure", "quality"])
    if parser.parse_args().mode == "measure":
        measure()
    else:
        quality()
