"""Conform the project's existing daybreak recording and dry effects at 48 kHz.

No pitch shift, synthesis, tempo processing or sample insertion. The 24-bit
music stem plus the 24-bit effects stem is exactly the lossless cinema mix.
"""

import subprocess
import tempfile
import wave
from contextlib import ExitStack
from pathlib import Path

import numpy as np
from band_score76 import RATE, ROOT, SIZE, envelope, sha
from daybreak_assets76 import CREDITS, EFFECTS, MIX, MUSIC, MUSIC_SHA
from daybreak_edit76 import FPS, TITLE
from daybreak_score76 import OUT, SCORE
from scipy import signal
from scipy.ndimage import gaussian_filter1d
from wind_foley76 import conform, open_layers, pcm24

ORIGINAL = "0336bfb79d24b47546ab6d976080d5ba1220fac811896077daf8c858359df282"


# 2 ms detector. Zero phase envelopes on the sum of the two channels' energy.
# A short symmetric average keeps the leading edge, with a slower reference.
def attack(audio, fast, slow, threshold):
    rms = np.mean(audio.reshape(-1, 96, 2) ** 2, axis=(1, 2))
    front = gaussian_filter1d(rms, fast / 2)
    bed = gaussian_filter1d(rms, slow / 2)
    # Tail / near-silence should never trigger.
    alpha = np.clip((front - threshold * bed) / (bed * 1.9 + 0.00009), 0, 1)
    controls = gaussian_filter1d(alpha, 2.5)
    return np.interp(
        np.arange(len(audio)) / 96, np.arange(len(controls)) + 0.5, controls
    )


def ride(a, t):
    def band(freq, kind):
        return signal.sosfiltfilt(
            signal.butter(2, freq, kind, fs=RATE, output="sos"), a, axis=0
        )

    lows = band(147, "lowpass")
    highs = band(3100, "highpass")
    warm = band((165, 367), "bandpass")
    # Weight transients in the two outer bands independently. Keep the middle
    # of the strings and melody intact and relax smoothly at the reprise.
    w = np.interp(
        t,
        [0, 30, 32, 37, 44, 48, 64, 68, 76, 79, 80, 96],
        [0.70, 0.76, 0.28, 0.23, 0.42, 0.93, 1, 1, 1, 0.66, 0, 0],
    )
    low_db = 1.08 + 3.65 * attack(lows, 12, 93, 1.03)
    high_db = 0.12 + 3.15 * attack(highs, 5, 64, 1.03)
    a = a + lows * np.expm1(w * low_db * np.log(10) / 20)[:, None]
    a += highs * np.expm1(w * high_db * np.log(10) / 20)[:, None]
    a += warm * np.expm1(-1.32 * w * np.log(10) / 20)[:, None]
    shape = (
        (0, 0.02),
        (12, -0.04),
        (21, 0.10),
        (28, 0.14),
        (32.4, -0.54),
        (39, -0.45),
        (42, 0.06),
        (46.72, -0.45),
        (48.15, 0.23),
        (54, 0.10),
        (61, 0.03),
        (65, 0.15),
        (68.25, 0.33),
        (70.55, 0.45),
        (73, 0.36),
        (74, 0.51),
        (75.1, 0.19),
        (76.91, -0.65),
        (78.93, -0.77),
        (80, 0),
        (96, 0),
    )
    return a * envelope(shape, t)[:, None]


def music_blocks():
    assert sha(SCORE) == ORIGINAL
    with wave.open(str(SCORE)) as src:
        assert src.getparams()[:4] == (2, 2, RATE, SIZE)
        rng = np.random.default_rng(7612290701)
        # Overlap-save. 0.5 s exceeds all detector and filter supports.
        for start in range(0, SIZE, RATE):
            a = max(start - RATE // 2, 0)
            b = min(start + RATE * 3 // 2, SIZE)
            src.setpos(a)
            track = np.frombuffer(src.readframes(b - a), "<i2").reshape(-1, 2) / 32768
            stereo = ride(track, np.arange(a, b) / RATE)[start - a : start - a + RATE]
            if start >= 80 * RATE:
                assert np.array_equal(stereo, track[start - a : start - a + RATE])
                yield np.rint(stereo * 2**23).astype(np.int32)
            else:
                noise = rng.random(stereo.shape) - rng.random(stereo.shape)
                yield np.rint(stereo * 2**23 + noise * (stereo != 0)).astype(np.int32)


def distribute(paths):
    for src, dst in paths:
        if dst.exists() or dst.is_symlink():
            assert dst.is_file() and not dst.is_symlink() and sha(src) == sha(dst), dst
    for src, dst in paths:
        if not dst.exists():
            dst.hardlink_to(src)
        print(dst, sha(dst))


def print_music(out):
    with tempfile.TemporaryDirectory(dir=out) as d:
        dst = Path(d) / MUSIC.name
        with wave.open(str(dst), "wb") as w:
            w.setparams((2, 3, RATE, SIZE, "NONE", "not compressed"))
            for block in music_blocks():
                w.writeframesraw(pcm24(block))
        mp3 = dst.with_suffix(".mp3")
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-xerror",
                "-n",
                "-i",
                dst,
                "-metadata",
                "title=向光跑去 · 演奏版",
                "-metadata",
                "album=HDU Through the Lens",
                "-q:a",
                "1",
                "-c:a",
                "libmp3lame",
                mp3,
            ],
            check=True,
        )
        distribute([(p, out / p.name) for p in (dst, mp3)])


def effects_plan():
    from daybreak_edit76 import cues

    marks = cues()
    # Retain the direction of the stereo pass-bys. Offsets in seconds refer to
    # the old *dry* sound, never to a previous release or its music.
    kick = marks["蹬地"] / FPS
    assert round((70.5 - kick) * RATE) == -14000
    air = (
        (0, 0, 0),
        (3.14, 0.93, 0.69),
        (6.82, 0.15, 0.89),
        (12.92, 1.45, 0.54),
        (16.73, 1.14, 0.66),
        (22.22, 0.17, 0.71),
        (24.82, -0.38, 0.48),
        (27.94, 2.25, 0.64),
        (31.69, 1.22, 0.56),
        (35.54, 0.26, 0.87),
        (39.11, 0.86, 0.72),
        (42.49, -1 / 24, 0.94),
        (50, 0.717, 0.76),
        (53.37, 0.04, 0.56),
        # Match seven existing short wind passes to the new column spacing.
        # Crossfade in between the accents. No stretching of the ambience.
        (57.45, 59.139 - marks["藤廊"] / FPS, 0.61),
        *(
            (
                marks["藤廊"] / FPS + 0.5 * j - 0.24,
                59.139 - marks["藤廊"] / FPS - 0.074 * j,
                0.154,
            )
            for j in range(1, 8)
        ),
        (62.82, -0.23, 0.82),
        (69.81, 72.426 - marks["越肩"] / FPS, 0.62),
        (73.46, -0.13, 0.74),
        (81.14, 0, 0.6),
    )
    # Start the first water wash 0.27 s before the low canal shot, and
    # let the lake surface arrive under the last straight of the running track.
    place = (
        (0, 0, 0),
        (16, 2.87, 0.56),
        (24.78, 0.29, 0.68),
        (33, 0.04, 0.52),
        (43, 0, 0.51),
    )
    shoes = ((0, 0, 0), (68, 70.5 - kick, 0.49), (75, 0, 0.4))
    return {
        "flight": (
            air,
            (
                (0, 3.5),
                (3, 4.25),
                (7, 1.7),
                (10, 3.6),
                (16, 1.8),
                (19, -0.9),
                (23, -0.3),
                (27, 1.2),
                (29, 1.38),
                (31.1, -0.45),
                (32.28, -4.9),
                (36, -5.2),
                (39, -8.5),
                (41, -1.5),
                (45, -2.2),
                (48, 0.85),
                (52, 2.05),
                (56, -0.18),
                (58, 1.4),
                (62, 1.11),
                (64, -1.45),
                (67, 0.89),
                (70, -4.36),
                (72, 0.69),
                (74, -0.36),
                (75.97, -2.95),
                (78.07, -8.15),
                (81, -7.84),
                (83, -3.58),
                (86, -6.23),
                (90, -7.6),
                (93, -10.5),
                (95.97, -60),
            ),
        ),
        "place": (
            place,
            (
                (0, 5.7),
                (5, 4.5),
                (17, 5.8),
                (21, 5.85),
                (27, 3.44),
                (29.5, 1.5),
                (36, 4.6),
                (38, 6.25),
                (40, 4.24),
                (47, 2.2),
                (50, 2.83),
                (53, 4.52),
                (58, 2.53),
                (75, 4.1),
                (77, 5.15),
                (79, 3.88),
                (81, 1.23),
                (90, 1.12),
                (93, -0.5),
                (95.99, -17),
            ),
        ),
        "track": (
            shoes,
            (
                (0, 2.95),
                (70.72, 6.75),
                (71.1, 4.85),
                (72.02, 5.95),
                (73.75, 2.45),
                (96, 0),
            ),
        ),
    }


def credit_text():
    from sky_credits import credit_text as old

    art = old().split("© OpenStreetMap contributors", 1)[1]
    return (
        TITLE + "\n\n"
        "《向光跑去》为本片制作的纯器乐配乐，原录音由 OpenAI Sound 生成。\n"
        "演奏版对这份录音做分句、电平与瞬态处理。风声、水声、翻页、鸟鸣、\n"
        "脚步和起跑器沿用本项目自行制作的干声，按这份剪辑重新定位和混合。\n"
        "校区为非官方三维重建，建筑局部与植被含推断。整校工程与影片供私下研究。\n\n"
        "© OpenStreetMap contributors" + art
    )


def read24(raw):
    b = np.frombuffer(raw, np.uint8).reshape(-1, 2, 3).astype(np.int32)
    return (b[:, :, 0] << 8 | b[:, :, 1] << 16 | b[:, :, 2] << 24) >> 8


def print_foley(out):
    assert sha(MUSIC) == MUSIC_SHA
    parts = open_layers()
    layers = effects_plan()
    rng = np.random.default_rng(7612290702)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        fx, mix, credit = (Path(tmp) / p.name for p in (EFFECTS, MIX, CREDITS))
        with ExitStack() as ctx:
            music = ctx.enter_context(wave.open(str(MUSIC), "rb"))
            assert music.getparams()[:4] == (2, 3, RATE, SIZE)
            writers = [ctx.enter_context(wave.open(str(p), "wb")) for p in (fx, mix)]
            for w in writers:
                w.setparams(music.getparams())
            for start in range(0, SIZE, RATE):
                u = (np.arange(RATE) + start) / RATE
                effects = sum(
                    conform(parts[name], splices, start, RATE)
                    * envelope(db, u)[:, None]
                    for name, (splices, db) in layers.items()
                )
                dither = rng.random(effects.shape) - rng.random(effects.shape)
                samples = np.rint(effects * 2**23 + dither * (effects != 0)).astype(
                    np.int32
                )
                pure = read24(music.readframes(RATE))
                writers[0].writeframesraw(pcm24(samples))
                writers[1].writeframesraw(pcm24(samples + pure))
        credit.write_text(credit_text())
        distribute([(p, out / p.name) for p in (fx, mix, credit)])


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    print_music(OUT)
    print_foley(OUT)
