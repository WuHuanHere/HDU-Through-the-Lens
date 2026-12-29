"""Fit this project's three dry Foley tracks to Wind at Xiasha.

Work on samples, never on the tempo of the recorded score. Export a separate
editable stereo effects track and a lossless sum of music and effects.
"""

import hashlib
import json
import tempfile
import wave
from contextlib import ExitStack
from pathlib import Path

import numpy as np
from wind_edit76 import MIX, SCORE, SCORE_SHA, TITLE, cues
from wind_mix76 import RATE, SIZE

EFFECTS = SCORE.with_name("风起下沙-拟音.wav")
CREDITS = SCORE.with_name("CREDITS.txt")
DIR = Path("audio/through-sky")
# (centre of crossfade in the new film, old time minus new time, duration).
# Use two unwarped reads of decorrelated wind on either side of a splice.
AIR = (
    (0, 0, 0),
    (10.94, 2, 0.52),
    (32.96, 3, 0.46),
    (37.26, 1, 0.84),
    (43.18, 0, 0.82),
    (50, 0.75, 0.66),
    (53.49, 0, 0.74),
    (57.07, 1, 0.42),
    (63.92, -0.25, 0.78),
    (69.68, 0.426, 0.74),
    (73.92, 0, 0.7),
)
PLACE = ((0, 0, 0), (15, 2, 0.4), (43, 0, 0.4))
# Shifts before and after transients are in the silent part of this stem.
SHOES = ((0, 0, 0), (68, -0.25, 0.4), (75, 0, 0.4))
LAYERS = {"flight": (AIR, 0.78), "place": (PLACE, 1.12), "track": (SHOES, 0.94)}


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def credit_text():
    from sky_credits import credit_text as old

    art = old().split("© OpenStreetMap contributors", 1)[1]
    return (
        TITLE + "\n\n"
        "《风起下沙》为本片单独创作的纯器乐配乐，使用 OpenAI Sound 生成。\n"
        "本项目完成分句音量调整、画面编排与立体声混音。风声、水声、翻页、\n"
        "鸟鸣、脚步和起跑器使用本项目独立制作的拟音分轨重新剪辑。\n"
        "校区为非官方三维重建，建筑局部与植被含推断。整校工程与影片供私下研究。\n\n"
        "© OpenStreetMap contributors" + art
    )


def open_layers():
    doc = json.loads((DIR / "score.json").read_bytes())
    assert doc["launch_sample"] + 12000 == cues()["蹬地"] * 2000
    stems = {}
    for key in LAYERS:
        path = DIR / (key + ".wav")
        assert sha(path) == doc["sha256"][key]
        with path.open("rb") as f:
            header = f.read(58)
        assert header[:4] == b"RIFF" and header[8:16] == b"WAVEfmt "
        assert header[20:24] == b"\x03\0\x02\0" and header[24:28] == RATE.to_bytes(
            4, "little"
        )
        assert header[34:36] == b" \x00" and header[50:54] == b"data"
        assert path.stat().st_size == 58 + SIZE * 8
        stems[key] = np.memmap(path, dtype="<f4", mode="r", offset=58, shape=(SIZE, 2))
    return stems


def conform(data, shifts, start, n):
    """Stereo-linked, equal power sine-cosine splices, zero speed changes."""
    assert shifts[0] == (0, 0, 0)
    out = data[start : start + n].astype("float64")
    for centre, delay, duration in shifts[1:]:
        a = round((centre - duration / 2) * RATE) - start
        b = round((centre + duration / 2) * RATE) - start
        if a >= n:
            break
        offset = round(delay * RATE)
        lo, hi = max(0, a), min(n, b)
        # Writes outside the source can occur only in already-replaced sections.
        if hi > lo:
            u = (np.arange(lo, hi) - a) * (np.pi / 2) / (b - a)
            out[lo:hi] = out[lo:hi] * np.cos(u[:, None]) + data[
                start + offset + lo : start + offset + hi
            ] * np.sin(u[:, None])
        i, j = max(0, b, -start - offset), min(n, SIZE - start - offset)
        if j > i:
            out[i:j] = data[start + offset + i : start + offset + j]
    return out


def pcm24(data):
    assert np.isfinite(data).all() and np.max(abs(data)) < 2**23
    return data.astype("<i4").view("uint8").reshape(-1, 4)[:, :3].tobytes()


def mix(track, master):
    assert sha(SCORE) == SCORE_SHA
    stems = open_layers()
    rng = np.random.default_rng(765172)
    with ExitStack() as ctx:
        music = ctx.enter_context(wave.open(str(SCORE), "rb"))
        assert music.getparams()[:4] == (2, 2, RATE, SIZE)
        effects, film = [
            ctx.enter_context(wave.open(str(p), "wb")) for p in (track, master)
        ]
        for writer in (effects, film):
            writer.setparams((2, 3, RATE, SIZE, "NONE", "not compressed"))
        for start in range(0, SIZE, RATE):
            foley = sum(
                level * conform(stems[key], cuts, start, RATE)
                for key, (cuts, level) in LAYERS.items()
            )
            # Preserve exact digital silence and exact music + effects sum.
            noise = rng.random(foley.shape) - rng.random(foley.shape)
            foley = np.rint(foley * 2**23 + noise * (foley != 0))
            song = (
                np.frombuffer(music.readframes(RATE), "<i2")
                .reshape(-1, 2)
                .astype("int32")
            )
            effects.writeframesraw(pcm24(foley))
            film.writeframesraw(pcm24(foley + song * 256))


def export():
    files = (EFFECTS, MIX, CREDITS)
    if any(p.exists() or p.is_symlink() for p in files):
        raise FileExistsError("Protect the accepted mix. Work in an empty directory.")
    with tempfile.TemporaryDirectory(dir=MIX.parent) as folder:
        staged = [Path(folder) / p.name for p in files]
        mix(*staged[:2])
        staged[2].write_text(credit_text(), encoding="utf-8")
        for src, dst in zip(staged, files, strict=True):
            dst.hardlink_to(src)
            print(dst, sha(dst))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    export()
