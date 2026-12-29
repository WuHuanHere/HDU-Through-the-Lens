"""Encode the opening or the complete Wind at Xiasha print from signed RGB images."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path

import axis_shade
import bgm_timing76 as sound
import numpy as np
import wind_sources76 as assets
from wind_edit76 import FILM, FPS, MIX, SHA, TITLE, TOTAL, timeline
from wind_foley76 import CREDITS, credit_text, sha

FIRST_LOOK = FILM.with_name("风起下沙-开场20秒.mp4")
STATS = assets.META / "xiasha76-wind-print.json"
FF = ["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-xerror", "-n"]
READ = [
    "-filter_threads",
    "1",
    "-threads",
    "2",
    "-framerate",
    str(FPS),
    "-start_number",
    "1",
]
TRANSFER = [
    "-color_range",
    "tv",
    "-color_primaries",
    "bt709",
    "-colorspace",
    "bt709",
    "-color_trc",
    "bt709",
]


def probe(path, *args):
    return json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-print_format", "json", *args, path]
        )
    )


def chain(shots):
    """Apply the three display curves at the *new* cut boundaries."""
    parts = [axis_shade.CONVERT]
    for t in shots:
        if t.number in assets.GAINS:
            gain = assets.GAINS[t.number]
            parts.append(
                "lutyuv=y='if(between(val,17,54),val+"
                f"{gain}*(val-16)*pow((55-val)/39,3)+0.5,val)':u=val:v=val"
                + f":enable='between(n,{t.start},{t.stop - 1})'"
            )
    return ",".join([*parts, axis_shade.MARK])


def credits(preview):
    text = CREDITS.read_text()
    assert text == credit_text()
    if preview:
        text += "\n开场试剪取 0 至 20 秒，最后 160 毫秒音量渐收。\n"
    return text.strip()


def rows(preview):
    if preview:
        old = assets.old()
        return [assets.row(t, *old[t.number], True) for t in timeline()[:5]]
    return assets.decision_list()["shots"]


@contextmanager
def conform(folder, records):
    folder.mkdir()
    with tempfile.TemporaryDirectory(dir=folder) as root:
        dest = Path(root)
        count = 0
        for t, rec in zip(timeline()[: len(records)], records, strict=True):
            assert rec["camera"] == t.camera and rec["stage"] == [t.first, t.last]
            src = Path(rec["receipt"]).parent
            assert count == t.start
            for j in range(t.first, t.last + 1):
                count += 1
                path = (src / f"{j:05}.png").resolve(strict=True)
                assert path == Path.cwd() / src / path.name
                (dest / f"{count:05}.png").symlink_to(path)
        assert count == timeline()[len(records) - 1].stop
        yield dest / "%05d.png"


def encode(pattern, out, preview):
    shots = timeline()[:5] if preview else timeline()
    cues = ",".join(f"{t.start / FPS:.6f}" for t in shots[1:])
    aud = (
        ["-af", "atrim=end_sample=960000,afade=t=out:ss=952320:ns=7680"]
        if preview
        else []
    )
    title = TITLE + (" · 开场试剪" if preview else "")
    params = (
        ["-preset", "medium", "-threads", "2", "-rc-lookahead", "12", "-refs", "3"]
        if preview
        else ["-preset", "slow", "-threads", "7"]
    )
    cmd = [
        *FF,
        *READ,
        "-i",
        pattern,
        "-i",
        MIX,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        chain(shots),
        "-fps_mode",
        "passthrough",
        "-c:v",
        "libx264",
        *params,
        "-crf",
        "14",
        "-g",
        "48",
        "-keyint_min",
        "1",
        "-sc_threshold",
        "0",
        "-forced-idr",
        "1",
        "-force_key_frames",
        cues,
        "-video_track_timescale",
        "24000",
        *TRANSFER,
        *aud,
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        "48000",
        "-metadata",
        "title=" + title,
        "-metadata",
        "artist=HDU Through the Lens",
        "-metadata",
        "comment=" + credits(preview),
        "-movflags",
        "+faststart",
        out,
    ]
    subprocess.run(cmd, check=True)


def verify_audio(movie, size):
    """Cross-correlate across both tracks at every second, including joins."""
    get = lambda p: [*FF, "-i", p, "-map", "0:a:0", "-vn", "-f", "f32le", "-"]

    def samples(p):
        return np.frombuffer(subprocess.check_output(get(p)), "<f4").reshape(-1, 2)

    a = samples(movie)
    b = samples(MIX)[:size]
    assert size <= len(a) < size + 1024 and np.isfinite(a).all()
    b = b.copy()
    if size == 960000:
        b[-7680:] *= (np.arange(7680, 0, -1) / 7680)[:, None]
    n = 48000
    corr = []
    for i in range(0, size, n):
        A = a[i : i + n].mean(1).astype("float64")
        B = b[i : i + n].mean(1).astype("float64")
        xy = np.fft.irfft(np.fft.rfft(A) * np.conj(np.fft.rfft(B)))
        if np.sum(B * B) < 0.0001:
            continue
        lag = int(xy.argmax())
        lag = lag if lag < n // 2 else lag - n
        sim = float(xy.max() / np.sqrt((A @ A) * (B @ B)))
        assert abs(lag) <= 1 and sim > 0.94, (i, lag, sim)
        corr.append((lag, sim))
    error = a[:size].astype("float64") - b
    snr = 10 * np.log10(np.sum(b.astype("float64") ** 2) / np.sum(error**2))
    measures = sound.loudness(movie, 0, size // n)
    assert (
        measures["true_peak_dbtp"] < -1.5
        and -17.3 < measures["integrated_lufs"] < -14.6
    )
    assert snr > 24 and len(corr) >= size // n - 1
    return {
        "samples_per_channel": size,
        "decoder_padding": len(a) - size,
        "windows": len(corr),
        "max_offset_samples": max(abs(v[0]) for v in corr),
        "min_correlation": round(min(v[1] for v in corr), 6),
        "snr_db": round(float(snr), 3),
        **measures,
    }


def verify(path, preview=False):
    shots = timeline()[:5] if preview else timeline()
    count = shots[-1].stop
    info = probe(path, "-show_format", "-show_streams", "-show_chapters")
    v, a = info["streams"]
    assert not info["chapters"]
    tags = info["format"]["tags"]
    assert tags["title"] == TITLE + (" · 开场试剪" if preview else "") and tags[
        "comment"
    ].strip() == credits(preview)
    assert (v["codec_name"], v["width"], v["height"], v["pix_fmt"]) == (
        "h264",
        1920,
        1080,
        "yuv420p",
    )
    assert (
        all(
            v[k] == "bt709"
            for k in ("color_space", "color_transfer", "color_primaries")
        )
        and v["color_range"] == "tv"
    )
    assert Fraction(v["avg_frame_rate"]) == Fraction(v["r_frame_rate"]) == FPS
    assert (
        int(v["nb_frames"]) == count
        and int(v["start_pts"]) == 0
        and int(a["start_pts"]) == 0
    )
    assert (
        a["codec_name"] == "aac"
        and int(a["sample_rate"]) == 48000
        and a["channels"] == 2
    )
    for stream in (v, a):
        assert int(stream["duration_ts"]) * Fraction(stream["time_base"]) == Fraction(
            count, FPS
        )
    frames = probe(
        path,
        "-select_streams",
        "v",
        "-show_frames",
        "-show_entries",
        "frame=pts,key_frame",
    )["frames"]
    assert len(frames) == count
    assert all(
        int(f["pts"]) * Fraction(v["time_base"]) == Fraction(i, FPS)
        for i, f in enumerate(frames)
    )
    assert all(frames[t.start]["key_frame"] for t in shots)
    with subprocess.Popen(
        [
            *FF,
            "-threads",
            "2",
            "-i",
            path,
            "-an",
            "-map",
            "0:v:0",
            "-pix_fmt",
            "yuv420p",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        unique = set()
        for i in range(count):
            buf = proc.stdout.read(1920 * 1080 * 3 // 2)
            assert len(buf) == 1920 * 1080 * 3 // 2
            unique.add(hashlib.sha256(buf).digest())
        assert not proc.stdout.read(1) and proc.wait() == 0 and len(unique) == count
    return {
        "width": 1920,
        "height": 1080,
        "fps": FPS,
        "frames": count,
        "duration_s": count / FPS,
        "source_campus": SHA,
        "pts_checked": len(frames),
        "distinct_decoded_frames": len(unique),
        "keyed_cuts": [t.start for t in shots],
        "no_graphics": True,
        "video": "H.264 · yuv420p · BT.709 · limited · CRF 14",
        "audio": verify_audio(path, count * 2000),
        "mix_sha256": sha(MIX),
        "sha256": sha(path),
        "bytes": path.stat().st_size,
    }


def make(preview):
    out = FIRST_LOOK if preview else FILM
    assert sha(MIX) == assets.doc(sound.OUT)["audio"][1]["sha256"]
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    shot_data = rows(preview)
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        folder = Path(d)
        path = folder / out.name
        with conform(folder / "sequence", shot_data) as pattern:
            encode(pattern, path, preview)
        stats = verify(path, preview)
        os.link(path, out)
    if not preview:
        assert stats["frames"] == TOTAL
        stats.update(
            edl_sha256=sha(assets.EDIT),
            scene_sha256=assets.doc(assets.EDIT)["scene_sha256"],
        )
        with STATS.open("x") as f:
            f.write(json.dumps(stats, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(stats, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    assert __debug__
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["opening", "make", "verify", "check-opening"])
    a = cli.parse_args()
    if a.action in ("make", "opening"):
        make(a.action == "opening")
    elif a.action == "check-opening":
        print(verify(FIRST_LOOK, True))
    else:
        result = verify(FILM)
        assert result.items() <= assets.doc(STATS).items()
        print("WIND VERIFIED", result["sha256"])
