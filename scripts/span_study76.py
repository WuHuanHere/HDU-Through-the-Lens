"""Compare three native pilots to the actual D11, D12 and D16 HD poses.

Only the diagnostic is reduced to HD. Rendered frames remain full-size.
The control has to reproduce its original centre pixels exactly before
any motion, tonal or edge measurements are accepted.
"""

import argparse
import fcntl
import json
from pathlib import Path

import span_render76 as span
from axis_uhd import FEATURE, META, doc
from produce_sky import ROOT, digest

METHOD = (
    "Centres are the maximum hot-area frames in the original 640x360 stability "
    "report. Three frames at the same poses and shutter, 3840x2160 at 72 spp. "
    "Only this diagnostic reduces to HD with the quarter kernel. Compare "
    "centre-only temporal filtering, with unfiltered neighbours on each side. "
    "Original_track raw→post is HD→trial at the same LK locations. New_track "
    "raw→post is trial→HD. DIS is a separate 640x360 measurement. Contrast is "
    "the trial/original Sobel RMS ratio over the original edge mask. RGB means "
    "and channel crest counts are measured directly on the native centre PNG. "
    "Small motion, occlusion and filtering differences can move the values."
)


def codes():
    return {
        k: digest(f"scripts/{k}.py")
        for k in (
            "span_render76",
            "native_resume",
            "span_study76",
            "rooms_detail",
            "compare_light",
            "verify_detail",
            "temporal",
            "stabilize_light",
        )
    }


def entry(number, frames):
    import cv2 as cv
    import numpy as np
    import rooms_detail as detail

    shot = span.shot(number)
    start, end = shot["first"], shot["last"]
    peak = doc(META / "xiasha76-stability.json")["shots"][number - 1]
    left, middle, right = span.frames(number)
    assert peak["name"] == shot["name"] and peak["worst"]["frame"] + 56000 == middle
    movie = doc(META / "film-xiasha76-1920.json")
    assert movie["frames_sha256"] == digest(FEATURE / "frames.json")
    assert movie["spec_sha256"] == digest(FEATURE / "source.json")
    raw = doc(FEATURE / "frames.json")
    info = detail.HD / f"{start}-{end}.json"
    assert digest(info) == movie["post"][number - 1]["receipt_sha256"]
    post = doc(info)
    assert post["input"]["shot"] == shot["name"]
    assert post["input"]["range"] == [start, end]
    rows = {str(r["frame"]): r for r in post["frames"]}
    inputs = {
        i: {
            key: source[str(i)]["sha256"]
            for key, source in (("raw", raw), ("native", frames), ("post", rows))
        }
        for i in span.frames(number)
    }
    cv.setNumThreads(2)
    before = detail.clean(list(detail.read_frames(FEATURE, inputs, "raw", left, right)))
    control = next(detail.read_frames(detail.HD, inputs, "post", middle, middle))
    if not np.array_equal(before[1], control):
        raise ValueError(f"HD replay differs at {middle}")
    base = span.folder(number)
    native = list(detail.read_frames(base, inputs, "native", left, right))
    after = detail.clean([detail.reduce_frame(im, "quarter") for im in native])
    rgb = native[1][:, :, ::-1]
    comparison = detail.compare(before, after)
    return {
        "shot": shot["name"],
        "centre": middle,
        "recipe_sha256": digest(base / "source.json"),
        "frames": {str(k): v for k, v in inputs.items()},
        "hd_replay_equal": True,
        "hd_motion": detail.motion(before),
        "hd_comparison": comparison,
        "rgb_means": np.round(rgb.mean(axis=(0, 1)), 5).tolist(),
        "rgb_ge250_pct": np.round((rgb >= 250).mean(axis=(0, 1)) * 100, 5).tolist(),
        "versions": [cv.__version__, np.__version__],
    }


def check(number, frames):
    assert span.STUDY.is_file() and not span.STUDY.is_symlink()
    data = doc(span.STUDY)
    assert data["method"] == METHOD and data["scripts"] == codes()
    assert data["scene_sha256"] == digest("scenes/xiasha76.blend")
    assert set(data["pilots"]) == set(map(str, span.PILOT))
    row = data["pilots"][str(number)]
    assert row["centre"] == span.PILOT[number] and row["hd_replay_equal"]
    assert row["shot"] == span.shot(number)["name"]
    assert row["recipe_sha256"] == digest(span.folder(number) / "source.json")
    assert set(row["frames"]) == set(map(str, span.frames(number)))
    for key, inputs in row["frames"].items():
        assert inputs["native"] == frames[key]["sha256"]
    values = row["hd_comparison"]
    assert values["original_track"]["matched"] > 0
    assert values["new_track"]["matched"] > 0
    assert abs(values["mean_bias"]) < 3
    return row


def run(save):
    pilots = {}
    for number in span.PILOT:
        raw = span.folder(number)
        with (raw / ".lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            rows = span.validate(number, span.recipe(number), raw)
            row = entry(number, rows)
            if not save:
                assert check(number, rows) == row
            pilots[str(number)] = row
        print("PILOT", number, row["hd_comparison"], flush=True)
    study = {
        "scene_sha256": digest("scenes/xiasha76.blend"),
        "scripts": codes(),
        "method": METHOD,
        "pilots": pilots,
    }
    if save:
        with span.STUDY.open("x") as stream:
            json.dump(study, stream, ensure_ascii=False, indent=1, allow_nan=False)
            stream.write("\n")
    assert doc(span.STUDY) == study
    print("SPAN PILOTS MEASURED", len(pilots))


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python at the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    run(parser.parse_args().save)
