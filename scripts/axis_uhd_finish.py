"""Post and verify one native UHD shot, kept separate from the 1080p edit."""

import argparse
import tempfile
from pathlib import Path
from statistics import median

import axis_clips
import axis_compare
import conform_sky as film
import film_tones
import numpy as np
from axis_uhd import (
    EDITION,
    END,
    FEATURE,
    LENGTH,
    META,
    POST,
    RAW,
    SAMPLES,
    SHOT,
    START,
    TILE,
    TRIAL_PROOF,
    cpu_logs,
    doc,
    ranges,
)
from PIL import Image
from produce_sky import digest, save
from production_report import largest
from sky_credits import credit_text

WH = (3840, 2160)
CLIP = axis_clips.OUT / "four-seasons-3840.mp4"
REPORT = META / "xiasha76-axis-uhd.json"
CHECK = Path("scratch/xiasha76-axis-uhd-check")
POSTED = CHECK / "post.json"
STEM = f"{START}-{END}.json"


def check_trial(spec):
    proof = doc(TRIAL_PROOF)
    assert spec["sha256"] == proof["scene_sha256"]
    assert spec["denoise_device"] == proof["denoise_device"] == "CPU"
    assert spec["tile_size"] == proof["tile_size"] == TILE
    assert spec["cpu_oidn_sha256"] == proof["cpu_oidn_sha256"]
    assert spec["oidn_budget"]["maxMemoryMB"] == 300
    assert spec["shots"][12]["samples"] == proof["samples"] == SAMPLES
    assert proof["wh"] == [spec["width"], spec["height"]] == list(WH)
    assert set(proof["tests"]) == {str(f) for f, _ in ranges(True)}


def validate(spec):
    hd = doc(FEATURE / "source.json")
    assert spec["revision"] == EDITION and spec["ranges"] == ranges(False)
    assert (spec["width"], spec["height"]) == WH
    assert hd["width"] * 2 == WH[0] and hd["height"] * 2 == WH[1]
    for key in (
        "scene",
        "sha256",
        "shutter",
        "sampling",
        "seed",
        "blender",
        "fps",
        "backend",
        "compositor",
        "denoise",
        "oidn_budget",
    ):
        assert spec[key] == hd[key], key
    check_trial(spec)
    assert spec["shots"][12] == hd["shots"][12]
    assert hd["scripts"].items() <= spec["scripts"].items()
    assert spec["sha256"] == digest(spec["scene"])
    assert all(digest(f"scripts/{k}.py") == s for k, s in spec["scripts"].items())


def process():
    """Use the post environment. Keep the full 4K colour samples at every stage."""
    import compare_light
    import cv2 as cv
    import stabilize_light
    import verify_detail

    spec = doc(RAW / "source.json")
    validate(spec)
    frames = doc(RAW / "frames.json")
    assert set(frames) == {str(i) for i in range(START, END + 1)}
    assert not POST.is_symlink() and not CHECK.is_symlink()
    for sub in ("matched", "detail"):
        (CHECK / sub).mkdir(parents=True, exist_ok=True)
    cv.setNumThreads(3)
    stabilize_light.filter_shot(RAW, POST, START, END, tag=SHOT["name"])
    track = compare_light.measure(
        RAW, POST, CHECK / "matched", spec, SHOT, START, END, frames
    )
    detail = verify_detail.check(SHOT, RAW, POST, CHECK / "detail", spec, frames)
    assert len(track["rows"]) == len(detail["rows"]) == LENGTH - 2
    assert track["summary"]["valid_triples"] > 0
    items = {
        "matched": (track, compare_light.METHOD),
        "detail": (detail, verify_detail.METHOD),
    }
    report = {
        k: {"method": method, **info["inputs"], **info["summary"]}
        for k, (info, method) in items.items()
    }
    if POSTED.exists():
        assert doc(POSTED) == report
    else:
        save(POSTED, report)
    print("UHD POST", track["summary"]["medians"], detail["summary"]["strong"])


def decoded(movie):
    """Compare each stored Y plane to its same-frame RGB source, at native size."""
    w, h = WH
    rows, errors = [], []
    for i, packet in film_tones.planes(movie, WH, START, LENGTH):
        rows.append(film_tones.inspect(packet, WH, i))
        with Image.open(POST / f"{i}.png") as image:
            assert image.mode == "RGB" and image.size == WH
            rgb = np.asarray(image)
            error = np.frombuffer(packet, "u1").reshape(h, w).astype("f")
            error -= 16
            error *= 255 / 219
            for channel, wt in enumerate((0.2126, 0.7152, 0.0722)):
                error -= rgb[:, :, channel] * np.float32(wt)
            mae = float(np.abs(error).mean(dtype=np.float64))
            assert mae < 7, (i, mae)
            errors.append((round(mae, 5), i))
            del rgb, error
    assert len(errors) == LENGTH
    levels = film_tones.summary(rows, [SHOT])
    return {
        "frames": LENGTH,
        "method": levels["method"],
        "levels": levels["shots"][0],
        "reference": "Unscaled native Y vs matching RGB PNG weighted 0.2126, 0.7152, 0.0722.",
        "median_mean_abs_error": round(median(e for e, _ in errors), 5),
        "largest_error_and_frame": list(max(errors)),
    }


def inspect():
    """Portable verification. Does not require the render cache or OIDN binary."""
    row = doc(REPORT)
    hd = axis_clips.inspect(axis_compare.SOUND, "seasons")
    assert row["revision"] == EDITION and row["no_graphics"]
    assert row["scene_sha256"] == hd["scene_sha256"] == doc(TRIAL_PROOF)["scene_sha256"]
    assert row["score_sha256"] == hd["score_sha256"]
    assert row["range"] == hd["range"] == [START, END]
    assert row["hd_sha256"] == hd["sha256"]
    assert row["video"] == str(CLIP) and not CLIP.is_symlink()
    assert row["sha256"] == digest(CLIP) and row["bytes"] == CLIP.stat().st_size
    assert (row["width"], row["height"]) == WH and row["samples"] == SAMPLES
    assert row["decoded"] == row["pts_checked"] == row["native"]["frames"] == LENGTH
    assert row["audio"]["pcm_samples"] == LENGTH * 2000
    assert row["quality"]["matched"]["triples"] == LENGTH - 2
    assert row["quality"]["detail"]["max_abs_change"] <= 7
    assert row["spec"]["sha256"] == row["scene_sha256"]
    assert row["spec"]["ranges"] == ranges(False)
    check_trial(row["spec"])
    assert all(
        digest(f"scripts/{k}.py") == s for k, s in row["spec"]["scripts"].items()
    )
    assert all(digest(f"scripts/{k}.py") == s for k, s in row["finish"].items())
    assert row["audio_hash"] == axis_compare.audio_packets(CLIP)
    assert row["audio_hash"] == axis_compare.audio_packets(axis_compare.SOUND)
    return row


def build(verify):
    hd = axis_clips.inspect(axis_compare.SOUND, "seasons")
    with cpu_logs(film):
        spec, proof = film.inspect_sources(RAW, POST, excerpt=(13,))
    validate(spec)
    assert hd["scene_sha256"] == spec["sha256"]
    assert len(proof) == 1 and proof[0]["frames"] == LENGTH
    assert (CLIP.parent / "CREDITS.txt").read_text() == credit_text()
    quality = doc(POSTED)
    for key in ("matched", "detail"):
        field = quality[key]
        assert field["spec_sha256"] == digest(RAW / "source.json")
        assert field["receipt_sha256"] == proof[0]["receipt_sha256"]
        module = "compare_light" if key == "matched" else "verify_detail"
        assert field["script_sha256"] == digest(f"scripts/{module}.py")
    batches = {q["batch"] for q in doc(RAW / "frames.json").values()}
    events = [doc(RAW / "batches" / b / "status.json") for b in sorted(batches)]
    assert all(r["exit"] == 0 and r["samples"] == SAMPLES for r in events)
    if verify:
        previous = inspect()
    elif REPORT.exists() or CLIP.exists():
        raise FileExistsError(CLIP)
    with tempfile.TemporaryDirectory(dir=CLIP.parent) as directory:
        path = CLIP if verify else Path(directory) / CLIP.name
        if not verify:
            film.encode(
                POST,
                path,
                WH[0],
                first=START,
                length=LENGTH,
                crf="13",
                preset="slow",
                excerpt=True,
            )
        info = film.check_video(path, WH[0], POST, excerpt=(13,))
        audio_hash = axis_compare.audio_packets(path)
        assert audio_hash == axis_compare.audio_packets(axis_compare.SOUND)
        info.update(
            revision=EDITION,
            range=[START, END],
            samples=SAMPLES,
            video=str(CLIP),
            hd_sha256=hd["sha256"],
            sha256=digest(path),
            bytes=path.stat().st_size,
            score_sha256=digest(film.MASTER),
            audio_hash=audio_hash,
            no_graphics=True,
            scene_sha256=spec["sha256"],
            spec=spec,
            frames_sha256=digest(RAW / "frames.json"),
            post=proof,
            quality=quality,
            native=decoded(path),
            accepted_batches=len(events),
            accepted_s=round(sum(e["elapsed"] for e in events), 3),
            sampled_peaks=largest([e["peaks"] for e in events]),
            finish={
                k: digest(f"scripts/{k}.py")
                for k in (
                    "axis_uhd_finish",
                    "conform_sky",
                    "film_tones",
                    "stabilize_light",
                    "compare_light",
                    "verify_detail",
                    "temporal",
                )
            },
        )
        if verify:
            assert info == previous
        else:
            CLIP.hardlink_to(path)
            save(REPORT, info)
            inspect()
    print("VERIFIED UHD", CLIP, info["decoded"], info["native"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python assertions for these checks")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("post", "encode", "verify", "check"))
    job = cli.parse_args().action
    if job == "post":
        process()
    elif job == "check":
        print("VERIFIED UHD", inspect()["sha256"])
    else:
        build(job == "verify")
