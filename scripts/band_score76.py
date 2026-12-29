"""Print the original instrumental for After Class, independent of any cut."""

import hashlib
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = Path("output/xiasha76-band")
RAW = Path("audio/generated/hdu76-band-v05.wav")
ORIGINAL = "1975e955ea057f76ca4d002def7daca143e19f246005c3b8388e8caa5f15f464"
SCORE = OUT / "下课以后.wav"
MP3 = SCORE.with_suffix(".mp3")
RATE, SECONDS = 48000, 96
SIZE = RATE * SECONDS
# Stereo linked, in dB. Keep the rests before the track and before the reprise.
# Leave extra headroom on the ringing high note. No time-stretch or limiting.
LEVELS = (
    (0, 3.65),
    (7.5, 3.5),
    (14, 3.45),
    (24, 3.45),
    (31, 3.55),
    (34, 3.85),
    (44, 3.85),
    (47.96, 3.55),
    (56, 3.55),
    (61, 3.85),
    (65.85, 3.6),
    (67.25, 3.4),
    (70, 3.4),
    (71.4, 2.85),
    (73.4, 3.1),
    (74.66, 1.28),
    (75.8, 0.78),
    (77.55, 4.85),
    (81, 4.95),
    (86.8, 5.6),
    (88.05, 3.65),
    (92.2, 3.92),
    (96, 3.92),
)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def envelope(knots, t):
    """Continuous gain with zero slope between neighbouring phrase rides."""
    ts, db = (np.asarray(v) for v in zip(*knots, strict=True))
    assert np.all(np.diff(ts) > 0)
    j = np.clip(np.searchsorted(ts, t, side="right") - 1, 0, len(ts) - 2)
    u = np.clip((t - ts[j]) / (ts[j + 1] - ts[j]), 0, 1)
    w = (1 - np.cos(np.pi * u)) * 0.5
    return 10 ** ((db[j] * (1 - w) + db[j + 1] * w) / 20)


def master(path, original, digest, levels, seed):
    assert sha(original) == digest
    rng = np.random.default_rng(seed)
    with wave.open(str(original)) as src, wave.open(str(path), "wb") as dst:
        assert src.getparams()[:4] == (2, 2, RATE, SIZE)
        dst.setparams(src.getparams())
        for start in range(0, SIZE, RATE):
            pcm = np.frombuffer(src.readframes(RATE), "<i2").reshape(-1, 2)
            gain = envelope(levels, (start + np.arange(RATE)) / RATE)
            dither = (rng.random(pcm.shape) - rng.random(pcm.shape)) * (pcm != 0)
            q = np.rint(pcm * gain[:, None] + dither)
            assert np.max(np.abs(q)) < 32767
            dst.writeframesraw(q.astype("<i2").tobytes())


def export(score=SCORE, original=RAW, digest=ORIGINAL, levels=LEVELS, seed=76122505):
    out = score.parent
    out.mkdir(mode=0o700, exist_ok=True)
    ff = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-n"]
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        wav, mp3 = Path(tmp) / score.name, Path(tmp) / score.with_suffix(".mp3").name
        master(wav, original, digest, levels, seed)
        subprocess.run(
            [
                *ff,
                "-i",
                wav,
                "-c:a",
                "libmp3lame",
                "-q:a",
                "1",
                "-metadata",
                "title=" + score.stem,
                "-metadata",
                "album=HDU Through the Lens",
                mp3,
            ],
            check=True,
        )
        for p in wav, mp3:
            assert (
                len(subprocess.check_output([*ff, "-i", p, "-f", "s16le", "-"]))
                == SIZE * 4
            )
            to = out / p.name
            if to.exists():
                assert sha(to) == sha(p)
        for p in wav, mp3:
            to = out / p.name
            if not to.exists():
                to.hardlink_to(p)
            print(to, sha(to))


if __name__ == "__main__":
    assert __debug__ and ROOT == Path.cwd()
    export()
