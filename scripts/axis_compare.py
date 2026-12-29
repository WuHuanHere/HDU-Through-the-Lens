"""A separate synchronized 74/76 screening strip. Never a feature input.

Read each side directly from its lossless post sequence. Preserve both full
1920x1080 images and the validated AAC track from the 76 chapter. Reject
reversed sides, duplicate frames, wrong offsets or mismatched source digests.
"""

import argparse
import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np
from axis_clips import CASES, META, OUT, inspect
from campus_edit import FPS
from conform_sky import ffprobe, inspect_sources
from PIL import Image
from produce_sky import digest, save
from sky_credits import credit_text

TARGET = OUT / "xiasha74-and-76.mp4"
REPORT = META / "xiasha76-side-by-side.json"
TITLE = "四季 · 左 74 学林街　右 76 问鼎广场至图书馆"
KEYS = ("reference", "seasons")
FRAMES = range(57153, 57345)
LENGTH = len(FRAMES)
SOUND = OUT / CASES["seasons"][2]


def sources(*, deep):
    sides, records = [], {}
    for key in KEYS:
        revision, excerpt, name = CASES[key]
        clip = inspect(OUT / name, key)
        assert clip["range"] == [FRAMES.start, FRAMES.stop - 1]
        assert (clip["width"], clip["height"]) == (1920, 1080)
        frames = Path(f"renders/{revision}-post-1920")
        if deep:
            raw = Path(f"renders/{revision}-sky-1920")
            scene, post = inspect_sources(raw, frames, excerpt=excerpt)
            assert scene["sha256"] == clip["scene_sha256"] and clip["post"] == post
        sides.append(frames)
        records[revision] = {
            "scene_sha256": clip["scene_sha256"],
            "clip_sha256": clip["sha256"],
            "post_sha256": clip["post"][0]["receipt_sha256"],
        }
    assert len({s["scene_sha256"] for s in records.values()}) == len(sides) == 2
    return sides, records


def encode(sides, target):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-xerror",
        "-filter_complex_threads",
        "1",
    ]
    graph = []
    for i, folder in enumerate(sides):
        cmd += [
            "-threads",
            "1",
            "-framerate",
            str(FPS),
            "-start_number",
            str(FRAMES.start),
            "-i",
            str(folder / "%05d.png"),
        ]
        graph.append(
            f"[{i}:v]scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:"
            f"in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p[im{i}]"
        )
    graph.append(
        "[im0][im1]hstack=inputs=2:shortest=1,"
        "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[duo]"
    )
    cmd += [
        "-i",
        str(SOUND),
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[duo]",
        "-map",
        "2:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-fps_mode",
        "passthrough",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "14",
        "-threads",
        "2",
        "-x264-params",
        "rc-lookahead=16:ref=3",
        "-g",
        "24",
        "-color_range",
        "tv",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:a",
        "copy",
        "-t",
        str(LENGTH // FPS),
        "-metadata",
        "title=" + TITLE,
        "-metadata",
        "comment=" + credit_text().strip(),
        "-movflags",
        "+faststart",
        "-video_track_timescale",
        "24000",
        str(target),
    ]
    subprocess.run(cmd, check=True)


def audio_packets(path):
    return subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:a",
            "-c",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ],
        text=True,
    ).strip()


def stream(path):
    metadata = ffprobe(path, "-show_streams", "-show_format")
    v, a = metadata["streams"]
    assert (v["width"], v["height"], v["codec_name"], v["pix_fmt"]) == (
        3840,
        1080,
        "h264",
        "yuv420p",
    )
    assert all(
        v[key] == "bt709"
        for key in ("color_space", "color_transfer", "color_primaries")
    )
    assert v["color_range"] == "tv" and Fraction(v["avg_frame_rate"]) == FPS
    assert (a["codec_name"], a["channels"], a["sample_rate"]) == ("aac", 2, "48000")
    for track in (v, a):
        assert track["start_pts"] == 0
        assert track["duration_ts"] * Fraction(track["time_base"]) * FPS == LENGTH
    tags = metadata["format"]["tags"]
    assert tags["title"] == TITLE and tags["comment"].strip() == credit_text().strip()
    signature = audio_packets(path)
    assert signature == audio_packets(SOUND)
    packets = ffprobe(
        path,
        "-select_streams",
        "v",
        "-show_packets",
        "-show_entries",
        "packet=pts,duration",
    )["packets"]
    assert len(packets) == LENGTH
    unit = Fraction(v["time_base"]) * FPS
    for i, packet in enumerate(sorted(packets, key=lambda p: int(p["pts"]))):
        assert unit * int(packet["pts"]) == i and unit * int(packet["duration"]) == 1
    return signature


def decode(path, sides):
    w, h = 640, 360
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-filter_threads",
        "1",
        "-vf",
        f"scale={w * 2}:{h}:flags=area:in_color_matrix=bt709:in_range=limited:out_range=full,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-c:v",
        "rawvideo",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    errors = []
    previous = [None, None]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as reader:
        for f in FRAMES:
            block = reader.stdout.read(2 * w * h * 3)
            assert len(block) == 2 * w * h * 3
            pair = np.frombuffer(block, np.uint8).reshape(h, w * 2, 3)
            row = []
            for j, folder in enumerate(sides):
                image = pair[:, w * j : w * (j + 1)]
                with Image.open(folder / f"{f}.png") as pic:
                    ref = np.asarray(
                        pic.resize((w, h), Image.Resampling.BOX), dtype="i2"
                    )
                mae = float(np.abs(ref - image).mean())
                assert mae < 7 and not np.array_equal(previous[j], image), (
                    folder,
                    f,
                    mae,
                )
                previous[j] = image
                row.append(round(mae, 5))
            errors.append(row)
        assert reader.stdout.read(1) == b"" and reader.wait() == 0
    assert len(errors) == LENGTH
    return {
        "frame_size": [w, h],
        "max_mean_rgb_error": np.max(errors, axis=0).tolist(),
        "mean_rgb_error_each_frame": errors,
    }


def inspect_pair():
    doc = json.loads(REPORT.read_text())
    assert not TARGET.is_symlink() and digest(TARGET) == doc["sha256"]
    assert doc["audio_packets"] == stream(TARGET)
    assert doc["versions"] == sources(deep=False)[1]
    assert doc["frames_per_side"] == LENGTH and doc["video"] == str(TARGET)
    return doc


def main(verify):
    sides, records = sources(deep=True)
    if verify:
        old = inspect_pair()
    elif TARGET.exists() or REPORT.exists():
        raise FileExistsError(TARGET)
    with tempfile.TemporaryDirectory(dir=OUT, prefix=".comparison-") as work:
        output = TARGET if verify else Path(work) / TARGET.name
        if not verify:
            encode(sides, output)
        doc = {
            "video": str(TARGET),
            "sha256": digest(output),
            "versions": records,
            "left_right": list(records),
            "frames_per_side": LENGTH,
            "first": FRAMES.start,
            "last": FRAMES.stop - 1,
            "fps": FPS,
            "audio_packets": stream(output),
            "picture_check": decode(output, sides),
        }
        if verify:
            assert old == doc
        else:
            TARGET.hardlink_to(output)
            save(REPORT, doc)
    print(
        "VERIFIED",
        TARGET,
        LENGTH,
        "left 74, right 76",
        doc["picture_check"]["max_mean_rgb_error"],
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use assertions to check the A/B footage")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    main(parser.parse_args().verify)
