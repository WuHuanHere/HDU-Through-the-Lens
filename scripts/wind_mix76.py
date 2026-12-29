"""Make a separate 96 second audition from the original Sound recording.
The source is a private local recording, not the licensed film soundtrack.
No tempo processing, compression, cut, loop, or synthesis.
"""

import hashlib
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

RAW = Path("audio/generated/hdu76-wind-v03.wav")
WAV = Path("output/xiasha76-wind/风起下沙.wav")
MP3 = WAV.with_suffix(".mp3")
SHA = "10ee854bc964973bc73fc61cb41c2bf72c0a973057adf167f843d852ad4276b0"
RATE = 48_000
SIZE = RATE * 96
# Stereo-linked phrase rides, time in seconds, gain in dB.
RIDES = (
    (0, -2.4),
    (8, -2.6),
    (15.5, -2.9),
    (20, -3.1),
    (30, -3.2),
    (34, -3.9),
    (39, -4.0),
    (44, -3.2),
    (46, -3.3),
    (47.96, -1.35),
    (53, -1.5),
    (56, -2.4),
    (60, -2.6),
    (65.8, -1.9),
    (69.9, -2.4),
    (70.55, -1.4),
    (73.9, -0.4),
    (75.9, -0.4),
    (78.0, -2.05),
    (84, -2.25),
    (92, -2.4),
    (96, -2.4),
)


def gain(times):
    knots, levels = map(np.array, zip(*RIDES))
    i = np.clip(np.searchsorted(knots, times, side="right") - 1, 0, len(knots) - 2)
    u = (times - knots[i]) / (knots[i + 1] - knots[i])
    f = (1 - np.cos(np.clip(u, 0, 1) * math.pi)) * 0.5
    return 10.0 ** ((levels[i] + f * (levels[i + 1] - levels[i])) / 20)


def master(out):
    assert hashlib.sha256(RAW.read_bytes()).hexdigest() == SHA
    with wave.open(str(RAW), "rb") as source, wave.open(str(out), "wb") as dest:
        assert source.getparams()[:4] == (2, 2, RATE, SIZE)
        dest.setparams(source.getparams())
        rng = np.random.default_rng(76120)
        for start in range(0, SIZE, RATE):
            data = np.frombuffer(source.readframes(RATE), "<i2").reshape(-1, 2)
            level = gain((np.arange(RATE) + start) / RATE)
            raw = data * level[:, None]
            dither = rng.random(raw.shape) - rng.random(raw.shape)
            pcm = np.rint(raw + dither * (data != 0))
            assert np.max(np.abs(pcm)) < 32767
            dest.writeframesraw(pcm.astype("<i2").tobytes())


def export():
    WAV.parent.mkdir(exist_ok=True)
    if WAV.exists() or MP3.exists() or WAV.is_symlink() or MP3.is_symlink():
        raise FileExistsError("Use a fresh staging directory")
    with tempfile.TemporaryDirectory(dir=WAV.parent) as stage:
        dest = Path(stage) / WAV.name
        master(dest)
        mp3 = dest.with_suffix(".mp3")
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-xerror"]
        subprocess.run(
            [
                *cmd,
                "-i",
                dest,
                "-codec:a",
                "libmp3lame",
                "-q:a",
                "2",
                "-metadata",
                "title=风起下沙",
                mp3,
            ],
            check=True,
        )
        for local, out in ((dest, WAV), (mp3, MP3)):
            data = subprocess.check_output([*cmd, "-i", local, "-f", "s16le", "-"])
            assert len(data) == SIZE * 4
            out.hardlink_to(local)
            print(out, hashlib.sha256(local.read_bytes()).hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    export()
