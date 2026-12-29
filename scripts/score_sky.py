"""HDU Through the Lens • 96 seconds. Stereo 48 kHz, 2,000 samples per frame.

An attributed cut of Scott Buckley's 120 BPM recording with new location
sound design. No commercial sound-effect packs, speeches or dialogue.
"""

import os

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"

import argparse
from math import pi, tau
from pathlib import Path
import hashlib, json, subprocess
from tempfile import TemporaryDirectory
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.io.wavfile import write
from campus_edit import BPM, BEAT, FIRST, FPS, LAUNCH, TOTAL, edit
from score_rise import levels

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/cache/music/BornOfTheSky.mp3"
WEB = "https://www.scottbuckley.com.au/library/born-of-the-sky/"
MP3 = "https://www.scottbuckley.com.au/library/wp-content/uploads/2025/08/BornOfTheSky.mp3"
SHA = "0d2f6a8b048a0f1ae366933de17da1b8c2e1d219eb5fbb8d4b00b9d930e89b26"
ATTRIBUTION = "'Born Of The Sky' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
RATE = 48000
PER = RATE // FPS
N = PER * TOTAL
OUT = ROOT / "audio/through-sky"
JOIN = 56
ANCHOR = 56.464
SKIP = 32
CUES = {r["name"].split()[1]: (r["first"] - FIRST) / FPS for r in edit()}
CREDITS = f"""HDU Through the Lens · 逐光

{ATTRIBUTION}
{WEB}
{LICENSE}

Music by Scott Buckley © 2025. Adapted for the film with an edit,
crossfade, automation, new sound effects and loudness mastering.
音乐按 96 秒画面重新剪辑，加入交叉淡化、音量包络及原创拟音。
拟音为程序合成，包括风、鸟鸣、水波、翻页、脚步和起跑器。
公开发布时请保留曲名、作者、署名原文、来源和许可链接。
发布到 YouTube 时请将上述署名写入视频简介。请勿将音乐登记为自己的指纹。

© OpenStreetMap contributors · https://www.openstreetmap.org/copyright
3D-GloBFP v3 · Che et al. · CC BY 4.0 · https://doi.org/10.6084/m9.figshare.28906499.v3
用于若干校外楼群的高度参考，已筛选、取整并融合其他来源。
The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
MakeHuman, MPFB hm08 and Poly Haven · CC0. Full material credits and limitations are in SOURCES.md and LICENSES.md.
杭州电子科技大学的名称和标识权利归原权利人。独立三维研究作品，非校方实拍。
"""
assert N == 4608000 and CUES["Street"] == 48 and CUES["Rooms"] == JOIN
assert (LAUNCH - FIRST) * PER == 3384000 and CUES["Lake"] == 76


def sha(path):
    with open(path, "rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def obtain():
    if not SOURCE.is_file():
        import requests

        r = requests.get(
            MP3,
            headers={"User-Agent": "HDU Through the Lens/1.0 (attributed student film)"},
            timeout=(12, 90),
        )
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest() != SHA:
            raise ValueError("Music edition changed. Check the license and timing.")
        SOURCE.parent.mkdir(exist_ok=True, parents=True)
        with open(SOURCE, "xb") as dst:
            dst.write(r.content)
    assert sha(SOURCE) == SHA
    return SOURCE


def clock(duration):
    return np.arange(round(duration * RATE), dtype="d") / RATE


def ease(v):
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3.0 - 2.0 * v)


def env(t, a=0.018, b=0.031):
    return ease(t / a) * ease((t[-1] - t) / b)


def record(path):
    assert sha(path) == SHA
    raw = np.frombuffer(
        subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"]
        ),
        dtype="<f",
    ).reshape(-1, 2)
    assert len(raw) > RATE * 185
    # The middle 16 bars have compatible harmony. Skip them without
    # resampling the tempo or altering the pitch of the performance.
    start = round(RATE * ANCHOR)
    cut = JOIN * RATE
    skip = SKIP * RATE
    start2 = start + cut + skip
    result = np.concatenate((raw[start : start + cut], raw[start2 : start2 + N - cut]))
    a, b = cut - round(0.105 * RATE), cut + round(0.15 * RATE)
    left, right = raw[start + a : start + b], raw[start + skip + a : start + skip + b]
    correlation = float((left * right).sum() / np.sqrt((left * left).sum() * (right * right).sum()))
    t = ease(np.linspace(0.0, 1.0, b - a))[:, None]
    # Phase-aware overlap. Reduce gain in the middle for correlated bass.
    divisor = np.sqrt((1.0 - t) ** 2 + t * t + 2.0 * t * (1.0 - t) * np.clip(correlation, 0.0, 1.0))
    result[a:b] = ((1.0 - t) * left + t * right) / divisor
    arrange = [
        (0, -2.7),
        (2.3, -0.8),
        (8, 0.0),
        (17, 0.12),
        (24, -0.23),
        (30, -0.07),
        (35, -0.27),
        (37, -1.27),
        (39, -1.57),
        (41, -0.43),
        (46, -0.37),
        (48, -0.65),
        (52, -0.13),
        (55.37, -1.16),
        (56, 0.11),
        (59, -0.15),
        (63, 0.13),
        (66, 0.26),
        (69.83, -0.24),
        (70.29, -1.81),
        (70.65, -1.93),
        (71.67, -0.86),
        (72.56, 0.16),
        (75.79, 0.14),
        (76.44, -0.94),
        (80, -0.07),
        (84, 0.16),
        (90, 0.0),
        (96, -1.0),
    ]
    t = clock(N / RATE)
    gain = 10 ** (np.interp(t, *zip(*arrange)) / 20.0)
    gain *= env(t, 0.385, 1.31)
    result *= gain[:, None]
    return result, dict(
        source=WEB,
        url=MP3,
        source_sha256=SHA,
        credit=ATTRIBUTION,
        license=LICENSE,
        ranges_s=[[ANCHOR, ANCHOR + JOIN], [ANCHOR + JOIN + SKIP, ANCHOR + SKIP + N / RATE]],
        overlap_samples=[a, b],
        overlap_correlation=correlation,
        mix_db=arrange,
    )


def noise(rng, t, low, high):
    band = butter(3, [low, high], btype="bandpass", fs=RATE, output="sos")
    x = sosfilt(band, rng.standard_normal(len(t)))
    return x / max(1.0e-6, np.sqrt(np.mean(x * x)))


def put(dst, start, x, level, p=-0.05):
    n = int(round(start * RATE))
    k = min(len(dst) - n, len(x))
    assert n >= 0 and k > 0
    y = x[:k] * level
    p = np.asarray(p)
    if p.ndim:
        p = p[:k]
    for c, sgn in enumerate((-1, 1)):
        dst[n : n + k, c] += y * np.sqrt(0.5 * (1 + sgn * p))


def envelope(t, middle, before, after):
    return np.exp(-np.square((t - middle) / np.where(t < middle, before, after)))


def wind(dst, rng):
    # Broad diffuse air. Independent stereo layers, plus a mono low end.
    for j in range(8):
        t = clock(12.5)
        bed = (0.0028 + 0.00136 * np.sin(t * 0.979 + j) + 0.00069 * np.sin(t * 6.31)) * env(
            t, 0.47, 0.49
        )
        for pan in (-0.771, 0.771):
            put(dst, 12 * j, noise(rng, t, 122, 1281) * bed, 1.0, pan)
    for at, span, amp, direction in [
        (1.614, 1.557, 0.009, -1),
        (5.01, 0.819, 0.009, 1),
        (9.82, 0.514, 0.016, 1),
        (12.074, 0.823, 0.011, -1),
        (14.05, 0.895, 0.008, -1),
        (18.12, 0.918, 0.01, -1),
        (23.28, 1.301, 0.009, 1),
        (25.97, 1.417, 0.015, 1),
        (31.914, 0.719, 0.024, 1),
        (33.714, 0.551, 0.021, -1),
        (36.91, 0.993, 0.009, 1),
        (41.13, 0.916, 0.018, -1),
        (48.048, 1.047, 0.012, 1),
        (52.25, 0.827, 0.009, -1),
        (55.97, 1.47, 0.021, 1),
        (59.021, 0.835, 0.014, 1),
        (63.09, 0.921, 0.014, -1),
        (65.92, 1.277, 0.019, -1),
        (68.119, 1.306, 0.016, 1),
        (72.426, 0.886, 0.023, -1),
        (75.87, 1.641, 0.017, -1),
        (81.988, 1.58, 0.009, 1),
        (86.11, 1.031, 0.007, -1),
        (90.35, 1.243, 0.006, -1),
    ]:
        t = clock(span * 2.0)
        gain = envelope(t, span, 0.541 * span, 0.287 * span) * env(t)
        air = (
            noise(rng, t, 77, 326) * 0.823
            + noise(rng, t, 356, 1544) * 0.374
            + noise(rng, t, 2130, 6180) * 0.112
        )
        pan = direction * 0.694 * np.tanh((t - span) * 3.96 / span)
        put(dst, at - span, air * gain, amp, pan)
    # The period follows the regular overhead beams on the pergola run.
    for i in range(9):
        t = clock(0.313)
        put(
            dst,
            59.064 + i * 0.426,
            noise(rng, t, 256, 1477) * env(t, 0.091, 0.209),
            0.0037,
            (-1) ** i * 0.61,
        )


def campus(dst, rng):
    # Double chirps, each with continuously varying instantaneous frequency.
    for start, pan in [
        (0.15, 0.54),
        (1.539, -0.34),
        (38.348, -0.743),
        (48.026, 0.594),
        (48.723, 0.516),
        (79.153, -0.51),
    ]:
        root = rng.uniform(1810, 2410)
        for j in range(2 + (start < 1)):
            t = clock(rng.uniform(0.123, 0.182))
            u = t / t[-1]
            frequency = root * (
                1.0 + 0.34 * np.sin(u * 3.583) + 0.073 * np.sin(19.0 * u + 1.117 * j) - 0.027 * j
            )
            p = tau * np.cumsum(frequency) / RATE
            tone = np.sin(p) + 0.142 * np.sin(p * 2.007) + 0.061 * noise(rng, t, 3330, 7982)
            put(
                dst,
                start + j * 0.207,
                tone * np.sin(pi * u) ** 1.5,
                0.0113 if start > 2 else 0.008,
                pan,
            )
    # Bell, a faint freewheel and pages. Decays through the adjacent cuts.
    for j in (0, 1):
        t = clock(1.409)
        freq = (1421.5, 1420.79)[j]
        bell = sum(
            a * np.sin(tau * freq * n * t) * np.exp(-t * d)
            for n, a, d in [
                (1.0, 0.91, 4.87),
                (1.009, 0.42, 4.15),
                (2.613, 0.64, 8.7),
                (4.192, 0.174, 13.7),
            ]
        )
        put(dst, 29.771 + j * 0.138, bell * env(t, 0.0029, 0.085), 0.0124, -0.528)
    for i in range(21):
        t = clock(0.039)
        put(
            dst,
            29.83 + i * (0.011 + 0.000291 * i),
            noise(rng, t, 2220, 6871) * env(t, 0.001, 0.034),
            0.0029,
            0.11,
        )
    for at in (37.971, 38.029, 39.627, 39.665, 39.731):
        t = clock(0.206)
        y = noise(rng, t, 1186, 5948) * env(t, 0.027, 0.158)
        put(dst, at, y, 0.00582, -0.62)
    # Low liquid wash with brief cavity resonances near the water.
    for at, duration, amp in [
        (21.641, 3.614, 0.0091),
        (75.742, 6.854, 0.0121),
        (89.751, 6.249, 0.0045),
    ]:
        t = clock(duration)
        for p in (-0.71, 0.71):
            waves = 0.59 + 0.193 * np.sin(t * 7.422) + 0.157 * np.cos(t * 4.31 + p)
            wash = noise(rng, t, 286, 1157) * 0.763 + noise(rng, t, 1917, 6889) * 0.416
            put(dst, at, wash * env(t, 0.496, 1.341) * waves, amp, p)
        for j in range(round(16 * duration)):
            t = clock(0.097)
            f = rng.uniform(332, 2936)
            tap = np.sin(tau * f * (t + 1.77 * t * t)) * np.exp(-t * 74) * env(t, 0.001, 0.023)
            put(dst, at + rng.uniform(0.315, duration - 0.39), tap, 0.0056, rng.uniform(-0.84, 0.84))
    # Leaf scatter followed by a quieter snow bed.
    t = clock(4.9)
    for p in [-0.81, 0.76]:
        leaves = noise(rng, t, 1766, 7035) * (
            0.51 + 0.14 * np.sin(23 * t) + 0.23 * np.cos(8.56 * t + p)
        )
        put(dst, 50.779, leaves * env(t, 1.19, 1.954), 0.0053, p)


def run(dst, rng):
    start = (LAUNCH - FIRST) / FPS
    # Worn aluminium footplates, a rubber contact and a short outdoor echo.
    for moment, scale_ in [(0, 0.71), (0.126, 0.59), (0.316, 0.78)]:
        t = clock(0.317)
        p = noise(rng, t, 541, 3287) * np.exp(-t * 64.0) + sum(
            0.661 * np.sin(tau * f * t) * np.exp(-t * 27.4) for f in (552.0, 936.0, 1279.0)
        )
        put(dst, start + moment, p * env(t, 0.0013, 0.091), 0.033 * scale_, -0.223)
    for i in range(13):
        t = clock(0.296)
        dist = np.exp(-0.11 * i - 0.41 * max(0.0, i - 6))
        tone = np.sin(tau * (123.0 * t + 2.85 * (1.0 - np.exp(-35.0 * t)))) * np.exp(-t * 20.19)
        strike = noise(rng, t, 310, 1338) * np.exp(-t * 49.3)
        grit = noise(rng, t, 1862, 6651) * np.exp(-t * 67)
        step = (1.19 * tone + 0.803 * strike + 0.47 * grit) * env(t, 0.00194, 0.062)
        at = start + 0.375 + i * 0.25
        pan = -0.267 + 0.131 * (-1) ** i - 0.021 * i
        put(dst, at, step, 0.069 * dist, pan)
        put(dst, at + 0.071, step, 0.009 * dist, -pan)


def limit(x):
    # Static loudness correction except for individual peaks. Keep stereo
    # linked. No pumping or independently normalized shot boundaries.
    top = np.max(abs(x), axis=1)
    high = maximum_filter1d(top, size=1681, mode="nearest")
    gain = np.minimum(1.0, 0.764 / np.maximum(high, 0.01))
    gain = uniform_filter1d(gain, size=887, mode="nearest")
    return (x * gain[:, None]).astype("f"), float(gain.min()), float((gain < 0.999).mean())


def output(dst, source):
    if dst.exists() and any(dst.iterdir()):
        raise FileExistsError(dst)
    dst.mkdir(exist_ok=True, parents=True)
    rng = np.random.default_rng(317009)
    music, info = record(source)
    parts = {}
    for name, func in (("flight", wind), ("place", campus), ("track", run)):
        part = np.zeros((N, 2), dtype=np.float32)
        func(part, rng)
        part *= env(clock(N / RATE), 0.34, 2.0)[:, None]
        write(dst / (name + ".wav"), RATE, part)
        parts[name] = dict(peak=float(abs(part).max()), rms=float(np.mean(part**2) ** 0.5))
        music += part
        del part
    assert np.isfinite(music).all()
    with TemporaryDirectory(dir=dst) as stage:
        raw = Path(stage) / "premix.wav"
        write(raw, RATE, music)
        pre = levels(raw)
        gain = -15.85 - pre["input_i"]
        result, minimum, fraction = limit(music * 10 ** (gain / 20))
        write(raw, RATE, result)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-i",
                raw,
                "-map_metadata",
                "-1",
                "-metadata",
                "title=HDU Through the Lens · 逐光",
                "-metadata",
                "comment=" + ATTRIBUTION + " " + LICENSE,
                "-c:a",
                "pcm_s24le",
                dst / "master.wav",
            ],
            check=True,
        )
    final = levels(dst / "master.wav")
    print("SOUND", pre, gain, minimum, fraction, final, flush=True)
    (dst / "CREDITS.txt").write_text(CREDITS)
    report = dict(
        title="HDU Through the Lens · 逐光",
        bpm=BPM,
        beats=TOTAL // BEAT,
        frames=TOTAL,
        rate=RATE,
        samples=N,
        source=info,
        stems=parts,
        premix=pre,
        levels=final,
        makeup_db=gain,
        minimum_peak_gain=minimum,
        limited_fraction=fraction,
        launch_sample=(LAUNCH - FIRST) * PER,
        cut_samples=[(s["first"] - FIRST) * PER for s in edit()],
        shots=CUES,
        sha256={p.stem: sha(p) for p in sorted(dst.glob("*.wav"))},
    )
    (dst / "score.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")


def check(path):
    from scipy.io.wavfile import read
    import warnings

    info = json.loads((path / "score.json").read_text())
    assert info["source"]["source_sha256"] == SHA and info["bpm"] == BPM
    assert info["shots"] == CUES and info["frames"] == TOTAL
    assert info["cut_samples"] == [(s["first"] - FIRST) * PER for s in edit()]
    assert ATTRIBUTION in (path / "CREDITS.txt").read_text()
    for stem, digest in info["sha256"].items():
        f = path / (stem + ".wav")
        assert sha(f) == digest
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            rate, y = read(f)
        assert y.shape == (N, 2) and rate == RATE and np.isfinite(y).all()
    final = info["levels"]
    assert -16.38 < final["input_i"] < -15.43 and final["input_tp"] <= -1.52, final
    assert info["limited_fraction"] < 0.03
    print("MIX", N, "samples", final, info["sha256"]["master"])


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--check-or-build", action="store_true")
    cmd.add_argument("--out", type=Path, default=OUT)
    cmd.add_argument("--source", type=Path)
    args = cmd.parse_args()
    if not args.check_or_build or not (args.out / "score.json").is_file():
        output(args.out, args.source or obtain())
    check(args.out)
