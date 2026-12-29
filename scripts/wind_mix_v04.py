"""Remix Wind's existing music and Foley without regenerating either source.

The existing score stays bit-identical. The first 16 seconds gain the already
recorded campus Foley by 6 dB, then it eases to +3 dB through 34 seconds.
Later sections keep the accepted V03 level. This gives the opening more
physical presence while leaving the musical phrasing and loudness target.
"""

import hashlib
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCORE = ROOT / "output/xiasha76-wind/风起下沙.wav"
FX = ROOT / "output/xiasha76-wind/风起下沙-拟音.wav"
OUT_FX = ROOT / "output/xiasha76-wind/风起下沙-拟音-v04b.wav"
OUT_MIX = ROOT / "output/xiasha76-wind/风起下沙-放映混音-v04b.wav"
RATE = 48000
FRAMES = RATE * 96


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def gain(t):
    if t < 16:
        return 10 ** (6 / 20)
    if t < 34:
        u = (t - 16) / 18
        smooth = (1 - np.cos(np.pi * u)) / 2
        return 10 ** ((6 - 3 * smooth) / 20)
    return 10 ** (3 / 20) if t < 36 else 1.0


def read_pcm(path):
    with wave.open(str(path)) as w:
        width = w.getsampwidth()
        assert w.getparams()[:4] == (2, width, RATE, FRAMES)
        if width == 2:
            raw = w.readframes(FRAMES)
            return np.frombuffer(raw, "<i2").reshape(-1, 2).astype(np.int32) * 256
        assert width == 3
        raw = np.frombuffer(w.readframes(FRAMES), np.uint8).reshape(-1, 6)
    result = np.zeros((FRAMES, 2), dtype=np.int32)
    for c in range(2):
        x = raw[:, c * 3 : c * 3 + 3]
        v = (
            x[:, 0].astype(np.int32)
            | (x[:, 1].astype(np.int32) << 8)
            | (x[:, 2].astype(np.int32) << 16)
        )
        result[:, c] = np.where(v & (1 << 23), v - (1 << 24), v)
    return result


def pcm24(x):
    y = np.clip(np.rint(x), -(1 << 23), (1 << 23) - 1).astype(np.int32)
    out = np.empty((len(y), 6), dtype=np.uint8)
    for c in range(2):
        v = y[:, c].astype(np.uint32)
        out[:, c * 3] = v & 255
        out[:, c * 3 + 1] = (v >> 8) & 255
        out[:, c * 3 + 2] = (v >> 16) & 255
    return out.tobytes()


def write(path, data):
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 3, RATE, FRAMES, "NONE", "not compressed"))
        w.writeframes(pcm24(data))


def build():
    assert digest(SCORE) and digest(FX)
    music = read_pcm(SCORE)
    original = read_pcm(FX)
    assert len(music) == len(original) == FRAMES
    times = np.arange(FRAMES) / RATE
    effects = original.astype(np.float64) * np.array([gain(t) for t in times])[:, None]
    mix = music.astype(np.float64) + effects
    with tempfile.TemporaryDirectory(dir=OUT_FX.parent) as d:
        a, b = Path(d) / "fx.wav", Path(d) / "mix.wav"
        write(a, effects)
        write(b, mix)
        for source, dest in ((a, OUT_FX), (b, OUT_MIX)):
            if dest.exists() or dest.is_symlink():
                raise FileExistsError(dest)
            dest.hardlink_to(source)
    print("V04", digest(OUT_FX), digest(OUT_MIX))


if __name__ == "__main__":
    build()
