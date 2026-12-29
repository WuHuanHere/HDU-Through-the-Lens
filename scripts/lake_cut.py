"""Make a native, six-second Yueya Lake print from the 76 camera master.

The two trial triples and the unrendered gaps are separate ranges. Validate
that manifest directly instead of treating it like a single-range D13 run.
No HD upscaling, look changes, optical interpolation or borrowed lake frames.
"""

import argparse
import fcntl
import math
import tempfile
from fractions import Fraction
from pathlib import Path
from statistics import median

import axis_compare
import axis_shade
import axis_uhd_finish as axis
import conform_sky as film
import film_tones
import native_pass as take
import numpy as np
from axis_uhd import META, doc
from PIL import Image
from produce_sky import ROOT, digest, save
from production_report import largest
from sky_credits import credit_text

SHOT = take.SHOTS[17]
FIRST, LAST = (SHOT[k] for k in ("first", "last"))
LENGTH = LAST - FIRST + 1
RAW = take.folder(18)
POST = RAW.with_name(RAW.name + "-post")
WORK = Path("scratch/xiasha76-lake-cut")
QUALITY = WORK / "quality.json"
VIDEO = axis.CLIP.with_name("yueya-lake-3840.mp4")
REPORT = META / "xiasha76-lake-uhd.json"
SIZE = (3840, 2160)


def code():
    return {
        k: digest(f"scripts/{k}.py")
        for k in (
            "lake_cut",
            "native_pass",
            "axis_compare",
            "conform_sky",
            "film_tones",
            "stabilize_light",
            "verify_detail",
            "compare_light",
            "temporal",
            "sky_credits",
        )
    }


def sources():
    spec = take.recipe(18)
    rows = take.validate(18, spec, False)
    take.check_trial(18, rows)
    assert (spec["width"], spec["height"]) == SIZE
    assert spec["sha256"] == axis_shade.feature()["scene_sha256"]
    assert (FIRST, LAST, LENGTH, film.FPS) == (57825, 57968, 144, 24)
    assert spec["fps"] == film.FPS and spec["shots"][17]["light"] == "blue"
    assert spec["shots"][17]["samples"] == 72
    assert all(digest(f"scripts/{k}.py") == h for k, h in spec["scripts"].items())
    assert set(rows) == set(map(str, range(FIRST, LAST + 1)))
    return spec, rows


def receipt(rows):
    path = POST / f"{FIRST}-{LAST}.json"
    result = doc(path)
    source = result["input"]
    assert source["range"] == [FIRST, LAST] and source["shot"] == SHOT["name"]
    assert (source["flow_width"], source["strength"]) == (1280, 0.59)
    assert source["code"] == [code()[k] for k in ("stabilize_light", "temporal")]
    assert len(list(POST.glob("*.png"))) == LENGTH
    for i, raw, record in zip(
        range(FIRST, LAST + 1), source["source"], result["frames"], strict=True
    ):
        png = POST / f"{i}.png"
        assert not png.is_symlink() and record["frame"] == i
        assert raw == rows[str(i)]["sha256"] == digest(RAW / png.name)
        assert record["sha256"] == digest(png)
        if i in (FIRST, LAST):
            assert record["sha256"] == raw
        else:
            assert record["max_change"] <= math.ceil(12 * source["strength"])
    return digest(path)


def post():
    import compare_light
    import cv2 as cv
    import stabilize_light
    import verify_detail

    spec, frames = sources()
    cv.setNumThreads(3)
    for sub in ("detail", "matched"):
        (WORK / sub).mkdir(exist_ok=True)
    stabilize_light.filter_shot(RAW, POST, FIRST, LAST, tag=SHOT["name"])
    check = receipt(frames)
    matched = compare_light.measure(
        RAW, POST, WORK / "matched", spec, SHOT, FIRST, LAST, frames
    )
    detail = verify_detail.check(SHOT, RAW, POST, WORK / "detail", spec, frames)
    results = {}
    for key, data, module in (
        ("matched", matched, compare_light),
        ("detail", detail, verify_detail),
    ):
        assert len(data["rows"]) == LENGTH - 2
        assert data["inputs"]["receipt_sha256"] == check
        assert data["inputs"]["spec_sha256"] == digest(RAW / "source.json")
        results[key] = {"method": module.METHOD, **data["inputs"], **data["summary"]}
    assert matched["summary"]["valid_triples"] > 0
    if QUALITY.exists():
        assert doc(QUALITY) == results
    else:
        save(QUALITY, results)
    print("Lake UHD post", matched["summary"]["medians"], detail["summary"]["strong"])


def stream(probe, packets, count):
    video, audio = probe["streams"]
    tags = probe["format"]["tags"]
    assert (
        tags["title"] == film.TITLE and tags["comment"].strip() == credit_text().strip()
    )
    assert (video["width"], video["height"]) == SIZE
    assert (video["codec_name"], video["pix_fmt"], video["color_range"]) == (
        "h264",
        "yuv420p",
        "tv",
    )
    assert all(
        video[k] == "bt709"
        for k in ("color_space", "color_primaries", "color_transfer")
    )
    assert (
        Fraction(video["avg_frame_rate"]) == Fraction(video["r_frame_rate"]) == film.FPS
    )
    assert Fraction(video["sample_aspect_ratio"].replace(":", "/")) == 1
    assert (audio["codec_name"], audio["channels"], int(audio["sample_rate"])) == (
        "aac",
        2,
        48000,
    )
    for track in (video, audio):
        assert int(track["start_pts"]) == 0
        assert (
            int(track["duration_ts"]) * Fraction(track["time_base"]) * film.FPS == count
        )
    assert len(packets) == count
    tick = Fraction(video["time_base"]) * film.FPS
    for i, p in enumerate(sorted(packets, key=lambda p: int(p["pts"]))):
        assert int(p["pts"]) * tick == i and int(p["duration"]) * tick == 1
        if not i:
            assert "K" in p["flags"]


def readback(path, shot, folder):
    """Full native-size decode. Recheck against the matching RGB frame and mix."""
    start, end = shot["first"], shot["last"]
    count = end - start + 1
    probe = film.ffprobe(path, "-show_streams", "-show_format")
    packets = film.ffprobe(
        path,
        "-select_streams",
        "v",
        "-show_packets",
        "-show_entries",
        "packet=pts,duration,flags",
    )["packets"]
    stream(probe, packets, count)
    audio = film.inspect_audio(path, window=(start - film.FIRST, count))
    levels, errors = [], []
    w, h = SIZE
    previous = None
    for i, plane in film_tones.planes(path, SIZE, start, count):
        assert plane != previous, ("repeated luma", i)
        previous = plane
        levels.append(film_tones.inspect(plane, SIZE, i))
        with Image.open(folder / f"{i}.png") as image:
            assert image.mode == "RGB" and image.size == SIZE
            data = np.asarray(image)
            y = np.frombuffer(plane, "u1").reshape(h, w).astype("f")
            y -= 16
            y *= 255 / 219
            for c, k in enumerate((0.2126, 0.7152, 0.0722)):
                y -= data[:, :, c] * np.float32(k)
            error = float(np.abs(y).mean(dtype="f8"))
            assert error < 7, (i, error)
            errors.append((round(error, 5), i))
            del data, y
    assert len(errors) == count
    result = film_tones.summary(levels, [shot])
    return {
        "decoded": count,
        "pts_checked": len(packets),
        "audio": audio,
        "audio_hash": axis_compare.audio_packets(path),
        "method": result["method"],
        "levels": result["shots"][0],
        "median_mean_abs_error": round(median(e for e, _ in errors), 5),
        "largest_error_and_frame": list(max(errors)),
    }


def control():
    original = axis.inspect()
    data = readback(axis.CLIP, axis.SHOT, axis.POST)
    for key, value in data.items():
        other = (
            original
            if key in ("decoded", "pts_checked", "audio", "audio_hash")
            else original["native"]
        )
        assert value == other[key], key
    print("Same 192 frames, audio, levels and errors as independent D13 readback")


def inspect(path=VIDEO, report=REPORT):
    """Portable verification without the private raw-frame cache."""
    data = doc(report)
    assert not path.is_symlink() and data["video"] == str(VIDEO)
    assert data["sha256"] == digest(path) and data["bytes"] == path.stat().st_size
    assert data["revision"] == "xiasha76" and data["no_graphics"] is True
    assert data["scene_sha256"] == axis_shade.feature()["scene_sha256"]
    assert data["range"] == [FIRST, LAST] and data["shot"] == SHOT["name"]
    assert data["size"] == list(SIZE) and data["samples"] == 72 and data["fps"] == 24
    assert data["score_sha256"] == digest(film.MASTER)
    assert data["trial_sha256"] == digest(take.report(18))
    assert data["decoded"] == data["pts_checked"] == LENGTH
    assert data["audio"]["pcm_samples"] == LENGTH * 2000
    assert data["audio_hash"] == axis_compare.audio_packets(path)
    assert data["quality"]["matched"]["triples"] == LENGTH - 2
    assert data["quality"]["detail"]["max_abs_change"] <= 7
    assert data["code"] == code()
    for key, module in (("matched", "compare_light"), ("detail", "verify_detail")):
        row = data["quality"][key]
        assert row["receipt_sha256"] == data["post_sha256"]
        assert row["spec_sha256"] == data["source_sha256"]
        assert row["script_sha256"] == data["code"][module]
    return data


def release(action):
    candidate, report = WORK / VIDEO.name, WORK / REPORT.name
    if action == "check":
        print("Verified", VIDEO, inspect()["sha256"])
        return
    if action == "keep":
        import shutil

        data = inspect(candidate, report)
        assert doc(WORK / "readback.json") == {
            "movie": data["sha256"],
            "report": digest(report),
        }
        if VIDEO.exists() or REPORT.exists():
            raise FileExistsError(VIDEO)
        with tempfile.TemporaryDirectory(dir=VIDEO.parent) as temp:
            clone = Path(temp) / VIDEO.name
            shutil.copyfile(candidate, clone)
            assert digest(clone) == data["sha256"]
            VIDEO.hardlink_to(clone)
        with REPORT.open("xb") as dst:
            dst.write(report.read_bytes())
        assert inspect() == data
        return
    spec, frames = sources()
    film.check_audio(film.AUDIO)
    assert (VIDEO.parent / "CREDITS.txt").read_text() == credit_text()
    proof = receipt(frames)
    quality = doc(QUALITY)
    events = [
        doc(RAW / "batches" / s / "status.json")
        for s in sorted({v["batch"] for v in frames.values()})
    ]
    if action == "readback":
        inspect(candidate, report)
    elif candidate.exists() or report.exists():
        raise FileExistsError(candidate)
    with tempfile.TemporaryDirectory(dir=WORK) as temp:
        path = candidate if action == "readback" else Path(temp) / candidate.name
        if action == "encode":
            film.encode(
                POST, path, SIZE[0], first=FIRST, length=LENGTH, crf="13", excerpt=True
            )
        data = dict(
            revision=spec["revision"],
            shot=SHOT["name"],
            scene_sha256=spec["sha256"],
            size=list(SIZE),
            samples=72,
            fps=film.FPS,
            range=[FIRST, LAST],
            no_graphics=True,
            video=str(VIDEO),
            sha256=digest(path),
            bytes=path.stat().st_size,
            score_sha256=digest(film.MASTER),
            trial_sha256=digest(take.report(18)),
            source_sha256=digest(RAW / "source.json"),
            frames_sha256=digest(RAW / "frames.json"),
            post_sha256=proof,
            quality=quality,
            code=code(),
            accepted_batches=len(events),
            accepted_s=round(sum(e["elapsed"] for e in events), 3),
            sampled_peaks=largest([e["peaks"] for e in events]),
            **readback(path, SHOT, POST),
        )
        if action == "readback":
            assert data == doc(report)
            save(
                WORK / "readback.json",
                {"movie": data["sha256"], "report": digest(report)},
            )
        else:
            note = Path(temp) / report.name
            save(note, data)
            assert inspect(path, note) == data
            path.rename(candidate)
            note.rename(report)
        print(action, data["sha256"], data["largest_error_and_frame"], flush=True)


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python from the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "action", choices=("control", "post", "encode", "readback", "keep", "check")
    )
    mode = cli.parse_args().action
    if mode == "check":
        release(mode)
    else:
        if WORK.resolve() != ROOT / WORK or POST.resolve() != ROOT / POST:
            raise ValueError("Use separate local work directories")
        WORK.mkdir(parents=True, exist_ok=True)
        with (WORK / ".lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if mode == "control":
                control()
            elif mode == "post":
                post()
            else:
                release(mode)
