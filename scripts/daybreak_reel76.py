"""Encode the Daybreak release directly from RGB. No fades, overlay or retime."""

import hashlib
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path

import bgm_timing76 as audio
import numpy as np
from daybreak_assets76 import CREDITS, EDIT, MIX, MIX_SHA, PRINT
from daybreak_edit76 import FILM, FPS, SCENE, TITLE, TOTAL, timeline
from daybreak_sources76 import SCORE, decision_list, doc, save_new, sha
from wind_reel76 import FF, READ, TRANSFER, chain, probe

SIZE = (1920, 1080)
RATE = 48000


@contextmanager
def conform(folder, records):
    """Use one-based editorial numbers. Two shots may share a stage range."""
    with tempfile.TemporaryDirectory(dir=folder) as d:
        dest = Path(d)
        for t, row in zip(timeline(), records, strict=True):
            assert row["camera"] == t.camera and row["key"] == t.key
            assert row["stage"] == [t.first, t.last] and row["edit_1based"] == [
                t.start + 1,
                t.stop,
            ]
            src = Path(row["receipt"]).parent
            for index in range(t.start, t.stop):
                path = src / f"{t.native_frame(index):05d}.png"
                assert path.resolve(strict=True) == Path.cwd() / path
                (dest / f"{index + 1:05d}.png").symlink_to(path.resolve())
        assert sum(1 for _ in dest.glob("*.png")) == TOTAL
        yield dest / "%05d.png"


def credits():
    assert sha(CREDITS) == doc(SCORE)["credits_sha256"]
    return CREDITS.read_text().strip()


def encode(pattern, dest):
    cues = ",".join(f"{t.start / FPS:.8f}" for t in timeline()[1:])
    subprocess.run(
        [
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
            chain(timeline()),
            "-fps_mode",
            "passthrough",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-threads",
            "7",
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
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-ar",
            str(RATE),
            "-metadata",
            "title=" + TITLE,
            "-metadata",
            "artist=HDU Through the Lens",
            "-metadata",
            "comment=" + credits(),
            "-movflags",
            "+faststart",
            dest,
        ],
        check=True,
    )


def sample_lag(a, b):
    """Peak of circular correlation between decoded and master samples."""
    assert a.shape == b.shape and a.ndim == 1
    n = len(a)
    xy = np.fft.irfft(np.fft.rfft(a) * np.conj(np.fft.rfft(b)), n=n)
    k = int(xy.argmax())
    return k if k < n // 2 else k - n, float(xy[k] / np.sqrt((a @ a) * (b @ b)))


def pcm(path):
    audio_data = subprocess.check_output(
        [*FF, "-i", path, "-vn", "-map", "0:a:0", "-f", "f32le", "-"]
    )
    return np.frombuffer(audio_data, "<f4").reshape(-1, 2)


def verify_audio(path):
    assert sha(MIX) == MIX_SHA
    a, b = pcm(path), pcm(MIX)
    size = RATE * TOTAL // FPS
    assert len(b) == size and size <= len(a) < size + 1024 and np.isfinite(a).all()
    checks = []
    noise = np.zeros(2)
    power = np.zeros(2)
    for j in range(0, size, RATE):
        x, y = (p[j : j + RATE].astype("d") for p in (a, b))
        noise += np.sum((x - y) ** 2, axis=0)
        power += np.sum(y**2, axis=0)
        for u, v in zip(x.T, y.T, strict=True):
            if v @ v < 0.0001:
                continue
            lag, r = sample_lag(u, v)
            assert abs(lag) <= 1 and r > 0.94, (j, lag, r)
            checks.append((lag, r))
    snr = 10 * np.log10(power / noise)
    assert min(snr) > 24 and len(checks) >= 2 * (size // RATE - 1)
    meters = audio.loudness(path, 0, size // RATE)
    assert meters["true_peak_dbtp"] < -1.5 and -17.3 < meters["integrated_lufs"] < -14.6
    return dict(
        samples_per_channel=size,
        decoder_padding=len(a) - size,
        one_second_channel_windows=len(checks),
        max_offset_samples=max(abs(q[0]) for q in checks),
        min_correlation=round(min(q[1] for q in checks), 6),
        snr_db_left_right=snr.round(3).tolist(),
        **meters,
    )


def decoded_video(path):
    # Distinct frames, intact decode, unambiguous 1/24 s presentation timestamps.
    meta = probe(path, "-show_format", "-show_streams", "-show_chapters")
    v, a = meta["streams"]
    tags = meta["format"]["tags"]
    assert (
        not meta["chapters"]
        and tags["title"] == TITLE
        and tags["comment"].strip() == credits()
    )
    assert (v["codec_name"], v["width"], v["height"], v["pix_fmt"]) == (
        "h264",
        *SIZE,
        "yuv420p",
    )
    assert all(
        v[k] == "bt709" for k in ("color_space", "color_transfer", "color_primaries")
    )
    assert v["color_range"] == "tv"
    assert Fraction(v["avg_frame_rate"]) == Fraction(v["r_frame_rate"]) == FPS
    assert int(v["nb_frames"]) == TOTAL
    assert (a["codec_name"], int(a["sample_rate"]), a["channels"]) == ("aac", RATE, 2)
    for stream in (v, a):
        assert int(stream["start_pts"]) == 0
        assert int(stream["duration_ts"]) * Fraction(stream["time_base"]) == Fraction(
            TOTAL, FPS
        )
    frames = probe(
        path,
        "-select_streams",
        "v",
        "-show_frames",
        "-show_entries",
        "frame=pts,key_frame",
    )["frames"]
    clock = Fraction(v["time_base"])
    assert len(frames) == TOTAL
    assert all(int(f["pts"]) * clock == Fraction(i, FPS) for i, f in enumerate(frames))
    assert all(frames[t.start]["key_frame"] for t in timeline())
    frame_bytes = SIZE[0] * SIZE[1] * 3 // 2
    seen = {}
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
        for i in range(TOTAL):
            buf = proc.stdout.read(frame_bytes)
            assert len(buf) == frame_bytes
            tag = hashlib.sha256(buf).digest()
            assert tag not in seen, (seen.get(tag), i)
            seen[tag] = i
        assert not proc.stdout.read(1) and proc.wait() == 0
    return {
        "pts_checked": len(frames),
        "distinct_decoded_frames": len(seen),
        "keyed_cuts": [t.start for t in timeline()],
        "no_graphics": True,
    }


def verify(path):
    path = Path(path).absolute().relative_to(Path.cwd())
    assert (
        doc(EDIT)["scene_sha256"] == sha(SCENE) and doc(EDIT)["mix_sha256"] == MIX_SHA
    )
    return dict(
        width=SIZE[0],
        height=SIZE[1],
        fps=FPS,
        frames=TOTAL,
        duration_s=TOTAL / FPS,
        video="H.264 · yuv420p · BT.709 · limited · CRF 14",
        **decoded_video(path),
        audio=verify_audio(path),
        scene_sha256=doc(EDIT)["scene_sha256"],
        mix_sha256=MIX_SHA,
        edl_sha256=sha(EDIT),
        sha256=sha(path),
        bytes=path.stat().st_size,
    )


def make():
    if FILM.exists() or FILM.is_symlink() or PRINT.exists():
        raise FileExistsError(FILM)
    shots = decision_list()["shots"]
    with tempfile.TemporaryDirectory(dir=FILM.parent) as d:
        stage = Path(d)
        path = stage / FILM.name
        with conform(stage, shots) as pattern:
            encode(pattern, path)
        result = verify(path)
        os.link(path, FILM)
    save_new(PRINT, result)
    return result


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == Path(__file__).resolve().parents[1]
    if sys.argv[1:] == ["encode"]:
        print(make())
    elif sys.argv[1:] == ["verify"]:
        report = verify(FILM)
        assert report == doc(PRINT)
        print("DAYBREAK VERIFIED", report["frames"], report["sha256"])
    else:
        raise SystemExit("encode | verify")
