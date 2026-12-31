"""Assemble a 36 s, 7-camera UHD passage without resampling video or audio.

Run from the project root in the post environment. Use "plan", "audio",
"bake [keys...]", then "make" and "check". Scratch clips are silent, closed
GOPs. An edit joins their packets without another AVC generation. Never
use an HD master or a compressed movie as a picture source for this cut.
"""

from __future__ import annotations

import argparse
import fcntl
import io
import os
import subprocess
import tempfile
import wave
from fractions import Fraction
from pathlib import Path
from statistics import median

import axis_shade
import bgm_timing76
import daybreak_arc_sources76 as inputs
import numpy as np
import span_join76 as join
from daybreak_arc_contract76 import (
    AUDIO,
    COUNT,
    CUES,
    CUTS,
    END,
    FADE,
    FPS,
    KEYS,
    MOVIE,
    NAME,
    PER_FRAME,
    PRINT_4K,
    RATE,
    SIZE,
    START,
    WINDOW,
    WORK,
    layout,
)
from daybreak_assets76 import CREDITS, EDIT, MIX_SHA
from daybreak_edit76 import TOTAL
from daybreak_reel76 import credits, pcm, sample_lag
from daybreak_sources76 import doc, save_new, sha
from produce_sky import ROOT
from wind_reel76 import FF, TRANSFER, probe

ENCODE = [
    "-c:v",
    "libx264",
    "-preset",
    "slow",
    "-threads",
    "4",
    "-crf",
    "13",
    "-g",
    "48",
    "-sc_threshold",
    "0",
    "-keyint_min",
    "1",
    "-forced-idr",
    "1",
    "-x264-params",
    "open-gop=0",
]
RECIPE = (
    "daybreak_arc_contract76",
    "daybreak_arc_sources76",
    "daybreak_arc76",
    "span_join76",
    "axis_shade",
    "stabilize_light",
    "temporal",
    "compare_light",
    "verify_detail",
)


def trim_edge(samples, length, reverse=False):
    """Fade only the requested stereo PCM24 samples. Keep the body bit exact."""
    assert 2 <= length <= len(samples) // 6 and len(samples) % 6 == 0
    for i in range(length):
        start = len(samples) - 6 * (i + 1) if reverse else i * 6
        for offset in (start, start + 3):
            value = int.from_bytes(samples[offset : offset + 3], "little", signed=True)
            value = round(value * i / (length - 1))
            samples[offset : offset + 3] = value.to_bytes(3, "little", signed=True)


def audio_bytes(source):
    with wave.open(str(source), "rb") as f:
        assert f.getparams()[:4] == (2, 3, RATE, TOTAL * PER_FRAME)
        f.setpos(WINDOW[0])
        window = f.readframes(WINDOW[1] - WINDOW[0])
    samples = bytearray(window)
    assert len(samples) == COUNT * PER_FRAME * 6
    trim_edge(samples, FADE[0])
    trim_edge(samples, FADE[1], True)
    assert samples[:6] == samples[-6:] == bytes(6)
    a, b = 6 * FADE[0], -6 * FADE[1]
    assert samples[a:b] == window[a:b]
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((2, 3, RATE, 0, "NONE", "not compressed"))
        f.writeframes(samples)
    return out.getvalue()


def sound(create=False):
    hashes = {}
    for label, source, ref, dest in AUDIO:
        assert sha(source) == ref and dest.parent.resolve() == ROOT / dest.parent
        data = audio_bytes(source)
        if create and not dest.exists():
            with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
                file = Path(temp) / dest.name
                file.write_bytes(data)
                os.link(file, dest)
        assert not dest.is_symlink() and dest.read_bytes() == data
        hashes[label] = {"path": str(dest), "sha256": sha(dest), "original_sha256": ref}
    return hashes


def transform(t):
    convert = axis_shade.CONVERT.replace("1920:1080", "3840:2160")
    assert "3840:2160" in convert and "1920" not in convert
    effects = [convert]
    if t.key == "H15":
        assert axis_shade.GAINS[15] == 0.51
        effects.append(axis_shade.lut(15))
    return ",".join([*effects, axis_shade.MARK])


def config(t):
    return {
        "selection": layout()[KEYS.index(t.key)],
        "edl_sha256": inputs.shoot.LOCK,
        "fps": FPS,
        "size": list(SIZE),
        "transfer": transform(t),
        "encoder": ENCODE,
        "ffmpeg": subprocess.check_output(
            ["ffmpeg", "-version"], text=True
        ).splitlines()[0],
        "code": {k: sha(Path("scripts") / (k + ".py")) for k in RECIPE},
    }


def paths(t):
    return WORK / (t.key + ".mp4"), WORK / (t.key + ".json")


def jpeg_free_input(folder, t):
    # Cap the demuxed time range as well as the encoded frame count. D14
    # and D17 have extra tail handles used only by the temporal filter.
    return [
        "-threads",
        "2",
        "-framerate",
        str(FPS),
        "-start_number",
        str(t.first),
        "-t",
        f"{t.size / FPS:.9f}",
        "-i",
        str(folder / "%05d.png"),
    ]


def signature(movie, t):
    join.path_line(movie)
    avc = axis_shade.avcc(movie, t.size)
    packets = axis_shade.packets(movie, "v:0")
    assert len(packets) == t.size
    assert len(probe(movie, "-show_streams")["streams"]) == 1
    return {"sha256": sha(movie), "avc": avc, "payload": join.payload(packets, 0)}


def error_rows(path, tag, length):
    values = []
    for i, line in enumerate(path.read_text().splitlines(), 1):
        data = dict(part.split(":", 1) for part in line.split() if ":" in part)
        assert int(data["n"]) == i
        values.append(float(data[tag]))
    assert len(values) == length and np.isfinite(values).all()
    return values


def encode(folder, t, movie):
    src = jpeg_free_input(folder, t)
    subprocess.run(
        [
            *FF,
            "-filter_threads",
            "1",
            *src,
            "-frames:v",
            str(t.size),
            "-map",
            "0:v:0",
            "-an",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-vf",
            transform(t),
            "-fps_mode",
            "passthrough",
            *ENCODE,
            *TRANSFER,
            "-movflags",
            "+faststart",
            "-video_track_timescale",
            "24000",
            movie,
        ],
        check=True,
    )
    sig = signature(movie, t)
    ssim = movie.with_suffix(".ssim")
    psnr = movie.with_suffix(".psnr")
    # Repeat the exact RGB -> YUV operation on the post frames, without x264.
    filt = (
        f"[0:v]{transform(t)},split[raw_a][raw_b];[1:v]split[enc_a][enc_b];"
        f"[enc_a][raw_a]ssim=stats_file={ssim}:shortest=1[s];"
        f"[enc_b][raw_b]psnr=stats_file={psnr}:shortest=1[p]"
    )
    subprocess.run(
        [
            *FF,
            "-filter_complex_threads",
            "1",
            *src,
            "-threads",
            "3",
            "-i",
            movie,
            "-filter_complex",
            filt,
            "-map",
            "[s]",
            "-map",
            "[p]",
            "-an",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    x = error_rows(ssim, "All", t.size)
    y = error_rows(psnr, "psnr_avg", t.size)
    assert min(x) > 0.90 and min(y) > 32, (t.key, min(x), min(y))
    return {
        "signature": sig,
        "ssim": x,
        "psnr_db": y,
        "ssim_min": min(x),
        "psnr_min_db": min(y),
        "ssim_median": median(x),
        "psnr_median_db": median(y),
    }


def baked(t):
    file, path = paths(t)
    assert not path.is_symlink() and path.resolve() == ROOT / path
    row = doc(path)
    assert (
        row["config"] == config(t) and signature(file, t) == row["encode"]["signature"]
    )
    source = inputs.folder(t)
    assert str(source) == row["negative"]["source"]
    for name in ("source", "frames"):
        assert sha(source / (name + ".json")) == row["negative"][name + "_sha256"]
    assert row["negative"]["range"] == list(inputs.extent(t))
    assert len(row["encode"]["ssim"]) == len(row["encode"]["psnr_db"]) == t.size
    return row


def bake(t):
    file, receipt = paths(t)
    if file.exists() or receipt.exists():
        baked(t)
        print("Already checked", t.camera, flush=True)
        return
    recipe = config(t)
    with tempfile.TemporaryDirectory(dir=WORK, prefix=t.key + "-") as temp:
        dest = Path(temp).absolute().relative_to(ROOT)
        folder, source = inputs.post(t, dest)
        tmp = dest / file.name
        quality = encode(folder, t, tmp)
        assert config(t) == recipe
        row = {"config": recipe, "negative": source, "encode": quality}
        save_new(dest / receipt.name, row)
        os.link(tmp, file)
        os.link(dest / receipt.name, receipt)
    assert baked(t) == row
    print(
        "RGB CHECKED",
        t.camera,
        t.size,
        quality["ssim_median"],
        quality["psnr_median_db"],
        flush=True,
    )


def assemble(file, temp):
    playlist = temp / "edit.ffconcat"
    script = ["ffconcat version 1.0\n"]
    for t in CUTS:
        script.extend([join.path_line(paths(t)[0]), f"duration {t.size / FPS:.9f}\n"])
    playlist.write_text("".join(script))
    subprocess.run(
        [
            *FF,
            "-copyts",
            "-f",
            "concat",
            "-safe",
            "0",
            "-auto_convert",
            "0",
            "-protocol_whitelist",
            "file",
            "-i",
            playlist,
            "-i",
            AUDIO[-1][3],
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-c:v",
            "copy",
            "-avoid_negative_ts",
            "disabled",
            "-video_track_timescale",
            "24000",
            "-c:a",
            "aac",
            "-ar",
            str(RATE),
            "-b:a",
            "320k",
            "-metadata",
            "title=" + NAME,
            "-metadata",
            "artist=HDU Through the Lens",
            "-metadata",
            "comment=" + credits(),
            "-movflags",
            "+faststart",
            file,
        ],
        check=True,
    )


def verify_sound(path):
    decoded, ref = pcm(path), pcm(AUDIO[-1][3])
    n = COUNT * PER_FRAME
    assert n <= len(decoded) < n + 1024 and len(ref) == n and np.isfinite(decoded).all()
    scores = []
    for i in range(0, n, RATE):
        for x, y in zip(decoded[i : i + RATE].T, ref[i : i + RATE].T, strict=True):
            lag, r = sample_lag(x.astype("d"), y.astype("d"))
            assert abs(lag) <= 1 and r > 0.95, (i, lag, r)
            scores.append((lag, r))
    snr = 10 * np.log10(
        np.sum(ref.astype("d") ** 2, axis=0)
        / np.sum((decoded[:n] - ref).astype("d") ** 2, axis=0)
    )
    assert min(snr) > 23 and len(scores) == 72
    level = bgm_timing76.loudness(path, 0, COUNT // FPS)
    assert level["true_peak_dbtp"] < -1 and -19 < level["integrated_lufs"] < -12
    return {
        **level,
        "samples_per_channel": n,
        "extra_decoder_samples": len(decoded) - n,
        "windows": len(scores),
        "maximum_lag_samples": max(abs(v[0]) for v in scores),
        "minimum_correlation": round(min(v[1] for v in scores), 6),
        "snr_db": snr.round(3).tolist(),
    }


def inspect(movie, sources, audio):
    meta = probe(movie, "-show_streams", "-show_format", "-show_chapters")
    v, a = meta["streams"]
    assert not meta["chapters"] and meta["format"]["tags"]["title"] == NAME
    assert meta["format"]["tags"]["comment"].strip() == credits()
    assert (v["width"], v["height"], v["codec_name"], v["pix_fmt"]) == (
        *SIZE,
        "h264",
        "yuv420p",
    )
    assert v["color_range"] == "tv" and all(
        v[k] == "bt709" for k in ("color_space", "color_primaries", "color_transfer")
    )
    assert Fraction(v["r_frame_rate"]) == Fraction(v["avg_frame_rate"]) == FPS
    assert (a["codec_name"], a["channels"], int(a["sample_rate"])) == ("aac", 2, RATE)
    for stream in (v, a):
        assert int(stream["start_pts"]) == 0
        assert int(stream["duration_ts"]) * Fraction(stream["time_base"]) * FPS == COUNT
    avc = axis_shade.avcc(movie, COUNT)
    packets = axis_shade.packets(movie, "v:0")
    assert len(packets) == COUNT
    for t, row in zip(CUTS, sources, strict=True):
        i = t.start - START
        sig = row["encode"]["signature"]
        assert sig["avc"] == avc
        assert sig["payload"] == join.payload(packets[i : i + t.size], i)
    quality = {}
    for key in ("ssim", "psnr_db"):
        values = [q for row in sources for q in row["encode"][key]]
        assert len(values) == COUNT
        quality[key] = {
            "minimum": min(values),
            "median": median(values),
            "worst_frame": values.index(min(values)) + 1,
        }
    return {
        "revision": "xiasha76-daybreak-b",
        "title": NAME,
        "file": str(MOVIE),
        "frames": COUNT,
        "fps": FPS,
        "size": list(SIZE),
        "duration": COUNT // FPS,
        "source_window": [START, END],
        "sample_window": list(WINDOW),
        "edge_fade_samples": list(FADE),
        "cues_1based": CUES,
        "motion_blur": 0.44,
        "samples": 72,
        "graphics": False,
        "shots": layout(),
        "sources": sources,
        "audio_files": audio,
        "audio": verify_sound(movie),
        "sha256": sha(movie),
        "bytes": movie.stat().st_size,
        "edl_sha256": sha(EDIT),
        "film_sha256": inputs.FEATURE,
        "scene_sha256": inputs.shoot.PROOF,
        "credits_sha256": sha(CREDITS),
        "mix_sha256": MIX_SHA,
        "pts_checked": COUNT,
        "unchanged_packets": COUNT,
        "full_resolution_comparison": quality,
    }


def finish(create):
    audio = sound()
    sources = [baked(t) for t in CUTS]
    assert len({s["encode"]["signature"]["avc"] for s in sources}) == 1
    if create:
        assert not MOVIE.exists() and not PRINT_4K.exists()
        with tempfile.TemporaryDirectory(dir=MOVIE.parent, prefix="assemble-") as d:
            movie = Path(d).absolute().relative_to(ROOT) / MOVIE.name
            assemble(movie, Path(d))
            record = inspect(movie, sources, audio)
            assert all(baked(t) == row for t, row in zip(CUTS, sources, strict=True))
            os.link(movie, MOVIE)
            save_new(PRINT_4K, record)
    assert doc(PRINT_4K) == inspect(MOVIE, sources, audio)
    print("UHD VERIFIED", COUNT, sha(MOVIE), doc(PRINT_4K)["audio"], flush=True)


def main():
    assert __debug__ and Path.cwd() == ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "audio", "bake", "make", "check"))
    parser.add_argument("keys", nargs="*")
    a = parser.parse_args()
    if a.keys and (
        a.command != "bake"
        or not set(a.keys) <= set(KEYS)
        or len(set(a.keys)) != len(a.keys)
    ):
        parser.error("Use one or more different keys after bake")
    inputs.check_edit()
    if a.command == "plan":
        for t in CUTS:
            f = inputs.folder(t) / "frames.json"
            rows = doc(f) if f.is_file() else {}
            print(
                t.key,
                t.start + 1,
                t.stop,
                sum(str(i) in rows for i in range(t.first, t.last + 1)),
                "/",
                t.size,
                inputs.folder(t),
            )
        return
    WORK.mkdir(exist_ok=True)
    assert WORK.resolve() == ROOT / WORK
    with (WORK / ".lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_NB | fcntl.LOCK_EX)
        if a.command == "audio":
            print(sound(True))
        elif a.command == "bake":
            for t in CUTS:
                if not a.keys or t.key in a.keys:
                    bake(t)
        else:
            finish(a.command == "make")


if __name__ == "__main__":
    main()
