"""Mux the complete subtitle-free edit and re-check the resulting file.

The input is a locked produce_sky sequence and the matching receipts for
stabilize_light. No visual effects, titles, dissolves, grading or retiming.
This step needs Python, numpy, scipy, Pillow, FFmpeg and ffprobe, no Blender.
"""

import argparse
import csv
import json
import math
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
from campus_edit import FIRST, FPS, LAST, TOTAL, edit
from PIL import Image
from produce_sky import clean_times, digest, save
from score_sky import check as check_audio
from sky_credits import credit_text

SHOTS = list(edit())
AUDIO = Path("audio/through-sky")
MASTER = AUDIO / "master.wav"
CREDIT = AUDIO / "CREDITS.txt"
TITLE = "HDU Through the Lens · 逐光"
DURATION = TOTAL // FPS
assert TOTAL % FPS == 0 and DURATION == 96


def inspect_sources(source, frames, *, excerpt=None):
    spec = json.loads((source / "source.json").read_text())
    index = json.loads((source / "frames.json").read_text())
    v = spec["revision"]
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 71
    assert (
        spec["scene"] == f"scenes/{v}.blend" and digest(spec["scene"]) == spec["sha256"]
    )
    assert spec["fps"] == FPS
    assert all(digest(f"scripts/{name}.py") == h for name, h in spec["scripts"].items())
    if excerpt is None:
        assert spec["ranges"] == [[FIRST, LAST]]
        assert set(index) == {str(j) for j in range(FIRST, LAST + 1)}
        assert (
            len(list(frames.glob("*.png"))) == len(list(source.glob("*.png"))) == TOTAL
        )
    else:
        # Whole contiguous cuts only. A production sequence can still be
        # growing beyond these frames, so check only immutable batch receipts.
        assert excerpt in ((13,), (12, 13, 14))
        head = SHOTS[excerpt[0] - 1]["first"]
        tail = SHOTS[excerpt[-1] - 1]["last"]
        assert spec["ranges"] in ([[FIRST, LAST]], [[head, tail]])
        index = {str(j): index[str(j)] for j in range(head, tail + 1)}
    assert source.resolve() != frames.resolve()
    assert spec["worker_log_policy"] == "clean-exit-1"
    log_times = {}
    for frame, row in index.items():
        key = row["batch"]
        assert re.fullmatch(r"\d+-\d+-\d+", key)
        if key not in log_times:
            log_times[key] = clean_times(source / "batches" / key, spec)
        assert log_times[key].get(frame) == row["seconds"] > 0
    summaries = []
    for number, (s, planned) in enumerate(zip(SHOTS, spec["shots"], strict=True), 1):
        a, b = s["first"], s["last"]
        assert [
            planned["first"],
            planned["last"],
            planned["name"],
            planned["light"],
        ] == [a, b, s["name"], s["weather"]]
        if excerpt is not None and number not in excerpt:
            continue
        receipt = frames / f"{a}-{b}.json"
        proof = json.loads(receipt.read_text())
        meta = proof["input"]
        assert meta["range"] == [a, b] and meta["shot"] == s["name"]
        assert meta["code"] == [
            digest(f"scripts/{k}.py") for k in ("stabilize_light", "temporal")
        ]
        assert len(proof["frames"]) == len(meta["source"]) == b - a + 1
        for j, (record, raw) in enumerate(
            zip(proof["frames"], meta["source"], strict=True), a
        ):
            name = f"{j:05d}.png"
            assert (
                record["frame"] == j and index[str(j)]["samples"] == planned["samples"]
            )
            assert index[str(j)]["sha256"] == raw == digest(source / name), name
            assert record["sha256"] == digest(frames / name), name
            if j in (a, b):
                assert raw == record["sha256"]
            else:
                assert record["max_change"] <= math.ceil(12 * meta["strength"])
        mid = proof["frames"][1:-1]
        summaries.append(
            {
                "name": s["name"],
                "receipt_sha256": digest(receipt),
                "frames": len(mid) + 2,
                "strength": meta["strength"],
                "flow_width": meta["flow_width"],
                "mean_abs_change": round(
                    float(np.mean([m["mean_change"] for m in mid])), 5
                ),
                "max_change": max(m["max_change"] for m in mid),
            }
        )
        print("confirmed", s["name"], a, b, flush=True)
    check_audio(AUDIO)
    return spec, summaries


def ffprobe(path, *params):
    return json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", *params, "-of", "json", str(path)]
        )
    )


def encode(
    frames,
    target,
    width,
    *,
    first=FIRST,
    length=TOTAL,
    crf="14",
    preset="slow",
    excerpt=False,
):
    h = width * 9 // 16
    assert width % 32 == 0
    cuts = ",".join(
        f"{(s['first'] - first) / FPS:.6f}"
        for s in SHOTS
        if first <= s["first"] < first + length
    )
    force = ["-force_key_frames", cuts] if cuts else []
    audio_fx = []
    if excerpt:
        assert length > 12 and 48000 % FPS == 0
        count = length * (48000 // FPS)
        audio_fx = [
            "-af",
            (
                f"atrim=end_sample={count},afade=t=in:ss=0:ns=1440,"
                f"afade=t=out:ss={count - 4800}:ns=4800"
            ),
        ]
    # The input already contains Blender's display transform. Specify the
    # full-range RGB to limited-range HD Y'CbCr matrix rather than guessing
    # the matrix from a particular input size or PNG ancillary chunk.
    # Cut boundaries keep Blender's tagged PNGs. Other frames are re-saved
    # by OpenCV without those chunks. FFmpeg 9.1 can propagate either set
    # of tags to x264 despite the output switches, so mark the *converted*
    # frames explicitly as well. setparams does not re-grade the picture.
    chain = (
        f"scale={width}:{h}:flags=lanczos+accurate_rnd+full_chroma_int:"
        "in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p,"
        "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-n",
            "-loglevel",
            "warning",
            "-stats_period",
            "30",
            "-stats",
            "-xerror",
            "-filter_threads",
            "1" if excerpt else "4",
            "-threads",
            "1" if excerpt else "3",
            "-framerate",
            str(FPS),
            "-start_number",
            str(first),
            "-i",
            str(frames / "%05d.png"),
            "-ss",
            f"{(first - FIRST) / FPS:.9f}",
            "-i",
            str(MASTER),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-vf",
            chain,
            "-fps_mode",
            "passthrough",
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            crf,
            "-threads",
            "2" if excerpt else "8",
            "-g",
            "48",
            *force,
            "-color_range",
            "tv",
            "-color_primaries",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            *audio_fx,
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-ar",
            "48000",
            "-metadata",
            f"title={TITLE}",
            "-metadata",
            "artist=HDU Through the Lens",
            "-metadata",
            "comment=" + credit_text().strip(),
            "-movflags",
            "+faststart",
            "-video_track_timescale",
            "24000",
            "-t",
            f"{length / FPS:.9f}",
            str(target),
        ],
        check=True,
    )


def inspect_audio(file, *, window=None):
    run = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-nostdin",
            "-xerror",
            "-i",
            str(file),
            "-map",
            "0:a:0",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    body = json.loads(run.stderr[run.stderr.rindex("{") : run.stderr.rindex("}") + 1])
    levels = {
        k: float(body[k]) for k in ("input_i", "input_lra", "input_tp", "input_thresh")
    }
    if window is None:
        assert -17.5 < levels["input_i"] < -14.5 and levels["input_tp"] < -0.5
    else:
        assert math.isfinite(levels["input_i"]) and levels["input_tp"] < 0

    def pcm(path):
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-xerror",
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-c:a",
                "pcm_f32le",
                "-f",
                "f32le",
                "-",
            ]
        )
        return np.frombuffer(raw, "<f4").reshape(-1, 2)

    left, right = pcm(MASTER), pcm(file)
    assert left.shape == (48000 * DURATION, 2)
    if window is None:
        assert left.shape == right.shape
    else:
        offset, length = window
        begin, end = offset * (48000 // FPS), (offset + length) * (48000 // FPS)
        # Some AAC decoders emit the padded tail of the final 1024-sample
        # packet. The stream duration and every video PTS are checked separately.
        assert 0 <= len(right) - (end - begin) < 1024 and end <= len(left)
        left = left[begin:end].copy()
        right = right[: end - begin]
        left[:1440] *= (np.arange(1440) / 1440)[:, None]
        left[-4800:] *= (1 - np.arange(4800) / 4800)[:, None]
    assert np.isfinite(right).all()
    block = 2 * 48000
    coeff = []
    for start in range(0, len(left), block):
        a = left[start : start + block].astype("f8").ravel()
        b = right[start : start + block].astype("f8").ravel()
        coeff.append(float(np.sum(a * b) / np.sqrt(np.sum(a * a) * np.sum(b * b))))
    assert min(coeff) > 0.96
    return {
        **levels,
        "pcm_samples": len(right),
        "min_2s_zero_lag_correlation": round(min(coeff), 7),
    }


def check_video(file, width, frames, *, excerpt=None):
    if excerpt is None:
        shots, window, total = SHOTS, None, TOTAL
    else:
        assert excerpt in ((13,), (12, 13, 14))
        shots = [SHOTS[i - 1] for i in excerpt]
        total = shots[-1]["last"] + 1 - shots[0]["first"]
        window = (shots[0]["first"] - FIRST, total)
    assert total % FPS == 0
    duration = total // FPS
    probes = ffprobe(file, "-show_streams", "-show_format")
    v, a = probes["streams"]
    tags = probes["format"]["tags"]
    assert tags["comment"].strip() == credit_text().strip() and tags["title"] == TITLE
    assert (v["codec_name"], v["pix_fmt"], v["width"], v["height"]) == (
        "h264",
        "yuv420p",
        width,
        width * 9 // 16,
    )
    assert all(
        v[k] == "bt709" for k in ("color_space", "color_primaries", "color_transfer")
    )
    assert (
        v["color_range"] == "tv"
        and Fraction(v["avg_frame_rate"]) == Fraction(v["r_frame_rate"]) == FPS
    )
    assert (a["codec_name"], int(a["sample_rate"]), a["channels"]) == ("aac", 48000, 2)
    for stream in (v, a):
        assert int(stream["start_pts"]) == 0
        assert int(stream["duration_ts"]) * Fraction(stream["time_base"]) == duration
    packets = ffprobe(
        file,
        "-select_streams",
        "v",
        "-show_packets",
        "-show_entries",
        "packet=pts,duration,flags",
    )["packets"]
    assert len(packets) == total
    cuts = {shot["first"] - shots[0]["first"] for shot in shots}
    tb = Fraction(v["time_base"])
    for i, packet in enumerate(sorted(packets, key=lambda p: int(p["pts"]))):
        assert int(packet["pts"]) * tb * FPS == i
        assert int(packet["duration"]) * tb * FPS == 1
        if i in cuts:
            assert "K" in packet["flags"]
    # One independent decode in presentation order. Compare three frames
    # per shot with the verified post sequence, keeping separate cut metrics.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-threads",
        "2" if excerpt else "6",
        "-i",
        str(file),
        "-map",
        "0:v:0",
        "-filter_threads",
        "3",
        "-vf",
        "scale=640:360:flags=area:in_color_matrix=bt709:in_range=limited:out_range=full,format=rgb24",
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
    report = []
    count = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for shot in shots:
            start, end = shot["first"], shot["last"]
            delta = []
            levels = []
            samples = []
            old = None
            for i in range(start, end + 1):
                raw = proc.stdout.read(640 * 360 * 3)
                assert len(raw) == 640 * 360 * 3
                pic = np.frombuffer(raw, "u1").reshape(360, 640, 3)
                gray = np.asarray(Image.fromarray(pic).convert("L"), dtype="i2")
                if old is not None:
                    delta.append(float(np.abs(gray - old).mean()))
                    assert not np.array_equal(gray, old), ("repeated", i)
                old = gray
                assert gray.std() > 2, ("blank", i)
                levels.append(float(gray.mean()))
                count += 1
                if i in (start, (start + end) // 2, end):
                    with Image.open(frames / f"{i:05d}.png") as source:
                        ref = np.array(
                            source.resize((640, 360), Image.Resampling.LANCZOS),
                            dtype="f",
                        )
                    err = np.abs(pic - ref)
                    assert err.mean() < 7, (i, err.mean())
                    samples.append(
                        {
                            "frame": i,
                            "rgb_mae_640": round(float(err.mean()), 4),
                            "black_le_5_pct": round(float((gray <= 5).mean() * 100), 4),
                            "white_ge_250_pct": round(
                                float((gray >= 250).mean() * 100), 4
                            ),
                        }
                    )
            report.append(
                {
                    "name": shot["name"],
                    "frames": end - start + 1,
                    "samples": samples,
                    "luma_range": [round(min(levels), 4), round(max(levels), 4)],
                    "max_mean_abs_delta": round(max(delta), 5),
                    "max_delta_at": int(start + 1 + np.argmax(delta)),
                    "max_second_difference": round(
                        float(np.abs(np.diff(levels, n=2)).max()), 5
                    ),
                }
            )
        assert proc.stdout.read(1) == b"" and proc.wait() == 0 and count == total
    print("full decode and timestamps", width, count, flush=True)
    return {
        "decoded": count,
        "frames": count,
        "fps": v["avg_frame_rate"],
        "duration_s": duration,
        "pts_checked": len(packets),
        "keyed_cuts": len(cuts),
        "width": width,
        "height": v["height"],
        "format": "H.264 High, 4:2:0, Rec.709 limited range",
        "audio": inspect_audio(file, window=window),
        "cuts": report,
    }


def write_cues(dst):
    with (dst / "shots.csv").open("w", newline="", encoding="utf-8-sig") as out:
        w = csv.writer(out)
        w.writerow(
            [
                "镜头",
                "取景",
                "帧首",
                "帧末",
                "入点秒",
                "出点秒(不含)",
                "拍数",
                "焦距mm",
                "光照",
            ]
        )
        for s in SHOTS:
            w.writerow(
                [
                    s["name"],
                    s["section"],
                    s["first"],
                    s["last"],
                    (s["first"] - FIRST) / FPS,
                    (s["last"] - FIRST + 1) / FPS,
                    s["beats"],
                    s["lens"],
                    s["weather"],
                ]
            )
    (dst / CREDIT.name).write_text(credit_text(), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument(
        "--widths",
        type=int,
        nargs="+",
        help="native and/or lower widths, divisible by 32",
    )
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    spec, proof = inspect_sources(args.source, args.frames)
    rev = spec["revision"]
    if rev == "xiasha76":
        from axis_edit import edit as axis_shots

        SHOTS[:] = list(axis_shots())
    dest = Path("output") / (rev + "-sky")
    dest.mkdir(parents=True, exist_ok=True)
    if not args.verify:
        write_cues(dest)
    assert (dest / CREDIT.name).read_text() == credit_text()
    for width in args.widths or sorted({spec["width"], 1920}, reverse=True):
        if width > spec["width"] or width % 32 or width < 1920:
            raise ValueError(width)
        out = dest / f"HDU Through the Lens - {rev} - {width}.mp4"
        tmp = out.with_suffix(".part.mp4")
        meta = Path(f"data/metadata/film-{rev}-{width}.json")
        if args.verify:
            assert (
                out.exists() and digest(out) == json.loads(meta.read_text())["sha256"]
            )
            candidate = out
        else:
            if out.exists() or tmp.exists():
                raise FileExistsError(out if out.exists() else tmp)
            encode(args.frames, tmp, width)
            candidate = tmp
        summary = check_video(candidate, width, args.frames)
        if not args.verify:
            tmp.replace(out)
        summary.update(
            {
                "revision": rev,
                "video": str(out),
                "sha256": digest(out),
                "bytes": out.stat().st_size,
                "source": str(args.source),
                "post_source": str(args.frames),
                "scene_sha256": spec["sha256"],
                "frames_sha256": digest(args.source / "frames.json"),
                "spec_sha256": digest(args.source / "source.json"),
                "post": proof,
                "original_width": spec["width"],
                "score_sha256": digest(MASTER),
                "credits_sha256": digest(dest / CREDIT.name),
                "no_graphics": True,
                "encoder": subprocess.check_output(
                    ["ffmpeg", "-version"], text=True
                ).splitlines()[0],
            }
        )
        if not args.verify:
            save(meta, summary)
        print("VERIFIED", out, summary["sha256"], summary["audio"], flush=True)


if __name__ == "__main__":
    main()
