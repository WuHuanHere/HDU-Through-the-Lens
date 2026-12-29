"""Read the original local 76 film, without changing media or generating audio.

Each interval starts on the edit grid. No tempo estimation, no motion across
cuts and no claim that apparent screen displacement is physical camera speed.
Only a half-second aggregate of the mixed level enters the chart.
"""

import argparse
import json
import math
import subprocess
from pathlib import Path

import axis_edit
import axis_shade
import film_tones
import numpy as np
from campus_edit import BEAT, BPM, FIRST, FPS, LAST, TOTAL
from produce_sky import ROOT, digest

REPORT = Path("data/metadata/xiasha76-rhythm.json")
SIZE = (480, 270)
DESCRIPTION = (
    "24 fps, 120 BPM editing grid, 12 frames. Level is stereo RMS in dBFS of "
    "the decoded film mix per 24000 samples per channel, not integrated LUFS. "
    "Mean Y on native image, expanded video range. Apparent p50 and p90 motion "
    "in pixels/frame on a 480x270 area reduction, median within each beat. "
    "At cuts, omit motion across the boundary. DIS forward/reverse error below "
    "0.8 px and 5x5 mean absolute error below 15 Y codes. Coverage is the "
    "median percent of accepted pixels. Not a camera speed or tempo detector."
)


def timeline():
    assert (FIRST, LAST, TOTAL, FPS, BEAT, BPM) == (56001, 58304, 2304, 24, 12, 120)
    first = FIRST
    for shot in axis_edit.edit():
        assert shot["first"] == first
        stop = shot["last"] + 1
        assert (stop - first) % BEAT == 0
        for at in range(first, stop, BEAT):
            yield at, shot["name"].split()[0], at == first
        first = stop
    assert first == LAST + 1


def level(samples):
    if samples.shape != (24000, 2) or samples.dtype != np.dtype("<i2"):
        raise ValueError("Expected half a second of signed stereo PCM at 48 kHz")
    rms = math.sqrt(float(np.mean(np.square(samples.astype(float) / 32768.0))))
    return round(20 * math.log10(max(rms, 1e-10)), 2)


def code():
    return {
        k: digest(f"scripts/{k}.py")
        for k in ("axis_rhythm", "axis_edit", "film_tones", "temporal")
    }


def measure():
    import cv2 as cv
    import temporal

    cv.setNumThreads(1)
    film = axis_shade.feature()
    path = axis_shade.ORIGINAL
    assert (film["width"], film["height"]) == (1920, 1080)
    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-xerror",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-vn",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-f",
            "s16le",
            "-",
        ]
    )
    audio = np.frombuffer(pcm, dtype="<i2")
    assert TOTAL * 4000 <= audio.size < TOTAL * 4000 + 4096
    blocks = audio[: TOTAL * 4000].reshape(-1, 24000, 2)
    frames = film_tones.planes(path, (1920, 1080), FIRST, TOTAL)
    prev = None
    records = []
    grid = temporal.grid(np.empty(SIZE[::-1], "u1"))
    for (at, name, cut), stereo in zip(timeline(), blocks, strict=True):
        movement, scores, lights = [], [], []
        if cut:
            prev = None
        for expected in range(at, at + BEAT):
            f, packet = next(frames)
            assert f == expected
            y = np.frombuffer(packet, "u1").reshape(1080, 1920)
            lights.append(film_tones.inspect(packet, (1920, 1080), f)["mean"])
            small = cv.resize(y, SIZE, interpolation=cv.INTER_AREA)
            if prev is not None:
                forward, reverse = temporal.pair(prev, small)
                image, valid = temporal.align(grid, small, forward, reverse)
                valid &= cv.blur(cv.absdiff(image, prev), (5, 5)) < 15
                movement.append(
                    np.percentile(
                        np.linalg.norm(forward[valid], axis=1), [50, 90]
                    ).round(3)
                )
                scores.append(round(100 * np.count_nonzero(valid) / valid.size, 2))
            prev = small
        assert len(movement) == BEAT - int(cut)
        records.append(
            {
                "frame": at,
                "sec": (at - FIRST) / FPS,
                "shot": name,
                "dbfs": level(stereo),
                "light": round(float(np.mean(lights)), 2),
                "median_speed": np.median(movement, axis=0).round(3).tolist(),
                "coverage": round(float(np.median(scores)), 2),
            }
        )
        if cut:
            print("DECODED", name, at, flush=True)
    assert next(frames, None) is None
    return {
        "revision": "xiasha76",
        "movie": str(path),
        "movie_sha256": film["sha256"],
        "grid": [BPM, BEAT, FPS],
        "motion_grid": list(SIZE),
        "method": DESCRIPTION,
        "opencv": cv.__version__,
        "numpy": np.__version__,
        "scripts": code(),
        "beats": records,
    }


def validate(rows):
    assert len(rows) == TOTAL // BEAT
    for r, (f, name, _) in zip(rows, timeline(), strict=True):
        assert r["frame"] == f and r["shot"] == name and r["sec"] == (f - FIRST) / FPS
        assert -200 <= r["dbfs"] <= 0 and 0 < r["coverage"] <= 100
        assert -20 <= r["light"] <= 280
        low, high = r["median_speed"]
        assert 0 <= low <= high <= math.hypot(*SIZE)
    return rows


def check():
    record = json.loads(REPORT.read_bytes())
    film = json.loads(axis_shade.FEATURE.read_bytes())
    assert record["revision"] == film["revision"] == "xiasha76"
    assert record["movie_sha256"] == film["sha256"]
    assert record["movie"] == film["video"] == str(axis_shade.ORIGINAL)
    assert record["grid"] == [BPM, BEAT, FPS] and record["motion_grid"] == list(SIZE)
    assert record["scripts"] == code() and record["method"] == DESCRIPTION
    return validate(record["beats"])


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python from the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("save", "verify", "check"))
    opts = parser.parse_args()
    if opts.action != "check":
        if opts.action == "save" and REPORT.exists():
            raise FileExistsError(REPORT)
        data = measure()
        validate(data["beats"])
        if opts.action == "save":
            with REPORT.open("x") as file:
                json.dump(data, file, indent=1, allow_nan=False)
                file.write("\n")
        assert json.loads(REPORT.read_bytes()) == data
    print("VERIFIED", REPORT, len(check()), "editing beats")
