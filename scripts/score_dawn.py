"""《湖面的一天》 • 24 bars of original music, sound design and location cues.
All sources are synthesized here. Stems sum to the premix, without libraries
of pre-recorded music, sounds or impulse responses.
"""

import argparse
import hashlib
import json
import os
import subprocess
from math import tau
from pathlib import Path

# Keep impulse-response normalisation reproducible across BLAS thread pools.
# Set only on direct invocation, before numpy initialises its native libraries.
if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
from feature import BEAT, FIRST, FPS, TOTAL, edit
from scipy.io.wavfile import write
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
LEN = TOTAL / FPS
N = round(SR * LEN)
B = BEAT / FPS
MARKS = {s["name"].split()[-1]: (s["first"] - FIRST) / FPS for s in edit()}
# bass, open inner voicing, top answer (onset in quarter beats, MIDI pitch)
# Theme: A / D / E – F# / B / A. Open the intervals at the gate,
# invert them in the library, then play just the fifth over the water.
LEAD = [
    (38, (57, 62, 66), [(0.375, 69), (1.625, 74), (2.375, 76)]),
    (35, (54, 61, 62), [(0.375, 78), (2, 71), (3.125, 69)]),
    (43, (55, 62, 66), [(1, 67), (2, 69), (2.75, 74), (3.25, 76)]),
    (45, (52, 59, 62), [(0, 81), (1.5, 78), (2, 76), (3.5, 74)]),
    (42, (57, 61, 64), [(1.375, 69), (2, 73), (2.75, 74)]),
    (43, (55, 59, 62), [(0, 71), (1, 67), (2.375, 69), (3.25, 71)]),
    (40, (55, 59, 64), [(0, 76), (1, 71), (2, 74), (3.5, 78)]),
    (45, (57, 61, 64), [(0, 76), (0.875, 73), (2, 69)]),
    (38, (54, 57, 64), [(0, 69), (1.25, 74), (2, 76), (3.25, 81)]),
    (47, (54, 59, 62), [(0, 83), (1, 81), (1.625, 78), (3, 74)]),
    (43, (55, 62, 66), [(0.625, 71), (1, 74), (2.5, 78), (3, 76)]),
    (45, (55, 59, 64), [(0.5, 76), (1.375, 73), (2, 69)]),
    (42, (57, 61, 66), [(0, 78), (1.5, 76), (2, 74), (3.5, 69)]),
    (35, (54, 59, 62), [(0.5, 71), (2, 78), (3, 74)]),
    (40, (55, 62, 64), [(0, 76), (1, 79), (2, 78), (2.75, 74), (3.5, 76)]),
    (45, (52, 59, 61), [(0, 81), (1.5, 76), (2.375, 73), (3, 69)]),
    (43, (59, 62, 67), [(0.25, 71), (1, 74), (1.75, 79), (3, 78)]),
    (42, (54, 57, 62), [(0.5, 76), (1.25, 74), (2, 69), (3.375, 66)]),
    (40, (55, 59, 62), [(0, 67), (1.5, 71), (2, 76), (3, 74)]),
    (45, (52, 57, 62), [(0, 69), (2, 64), (3, 69)]),
    (35, (54, 59, 62), [(1, 71), (2.5, 74)]),
    (43, (55, 59, 66), [(0, 78), (1.5, 74), (3.125, 71)]),
    (45, (52, 57, 61), [(0, 69), (1.5, 73), (2.375, 76)]),
    (38, (54, 57, 64), [(0, 74), (0.75, 69), (1.25, 62)]),
]
assert len(LEAD) * 4 * B == LEN


def hz(p):
    return 440 * 2 ** ((p - 69) / 12)


def clock(d):
    return np.arange(round(d * SR), dtype=float) / SR


def wet(d):
    return np.linspace(0, 1, round(d * SR))


def noise(rng, t, lo, hi):
    y = sosfilt(butter(3, (lo, hi), "bandpass", fs=SR, output="sos"), rng.standard_normal(len(t)))
    return y / (y.std() + 1e-12)


def add(out, at, y, volume, pan):
    p = round(at * SR)
    assert p >= 0 and abs(pan) <= 1
    m = min(N - p, len(y))
    if m > 0:
        out[p : p + m] += y[:m, None] * (volume * np.sqrt([0.5 - 0.5 * pan, 0.5 + 0.5 * pan]))


def felt(rng, note, short=False):
    f = hz(note)
    t = clock(1.39 if short else 4.833)
    phase = tau * t * f
    decay = (0.482 if short else 1.491) * (232 / f) ** 0.31
    result = np.zeros_like(t)
    for i, v in enumerate((1, 0.353, 0.18, 0.062, 0.039, 0.013), 1):
        p = phase * i * (1 + 0.000112 * i * i)
        result += (
            v
            * (
                0.62 * np.sin(p)
                + 0.24 * np.sin(p * 0.99893 - 0.109)
                + 0.14 * np.sin(p * 1.00173 + 0.197)
            )
            * np.exp(-t * (1 + 0.761 * (i - 1)) / decay)
        )
    result += 0.074 * noise(rng, t, 620, 2610) * np.exp(-t * 75)
    return result * (-np.expm1(-t * 372)) * np.minimum(1, (t[-1] - t) * 3.5)


def string(pitch, d):
    t = clock(d)
    phase = tau * hz(pitch) * t + 0.083 * np.sin(tau * 4.61 * t + 0.63)
    sound = np.zeros_like(t)
    for k, a in enumerate((1, 0.283, 0.136, 0.071, 0.024, 0.011), 1):
        u = k * phase
        sound += a * (
            0.49 * np.sin(u) + 0.286 * np.sin(0.9973 * u + 0.711) + 0.224 * np.sin(1.00217 * u - 0.318)
        )
    return sound * (-np.expm1(-t * 2.843)) * np.clip((d - t) / 1.3, 0, 1) ** 1.46


def reed(rng, pitch):
    t = clock(2.227)
    f = hz(pitch)
    p = tau * f * t - 0.923 * (1 - np.exp(-t * 25)) + 0.118 * np.sin(tau * 4.83 * t)
    y = np.sin(p) + 0.226 * np.sin(2 * p) + 0.094 * np.sin(3 * p) + 0.047 * noise(rng, t, 811, 3760)
    return y * (1 - np.exp(-t * 17)) * np.exp(-t * 1.447) * np.minimum(1, (t[-1] - t) * 4)


def music(parts, rng):
    keys, bows = parts["felt"], parts["strings"]
    for i, (bass, inside, lead) in enumerate(LEAD):
        e = 0.082 + i * 4 * B
        q = (
            0.58,
            0.55,
            0.714,
            0.732,
            0.716,
            0.788,
            0.773,
            0.929,
            0.863,
            0.851,
            0.847,
            0.73,
            0.685,
            0.87,
            0.957,
            1,
            0.92,
            0.839,
            0.937,
            0.812,
            0.614,
            0.74,
            0.719,
            0.513,
        )[i]
        add(keys, e, felt(rng, bass), q * 0.157, -0.063)
        for j, pitch in enumerate((bass, *inside)):
            if i < 2 and j > 1:
                continue
            if i >= 19 and j == 2:
                continue
            add(
                bows,
                e + 0.0284 * j,
                string(pitch, 3.885),
                q * [0.092, 0.037, 0.026, 0.034][j],
                [-0.11, -0.628, 0.11, 0.549][j],
            )
        pattern = [(0, 0.462), (1, 1.41), (2, 2.451), (1, 3.458)]
        if i in (0, 1, 3, 6, 12, 19, 20, 22):
            pattern = pattern[::2]
        if i == 23:
            pattern = [(1, 0.366)]
        if i in (7, 8, 9, 14, 15, 16, 17):
            pattern += [(0, 1.936), (1, 3.01)]
        for j, t in pattern:
            add(
                keys,
                e + t * B + rng.uniform(-0.018, 0.023),
                felt(rng, inside[j], True),
                rng.uniform(0.049, 0.08) * q,
                (-0.48, -0.233, 0.315)[j],
            )
        for j, (on, pitch) in enumerate(lead):
            at = e + on * B + rng.uniform(-0.012, 0.012)
            amp = 0.161 if j == 0 else 0.126
            add(keys, at, felt(rng, pitch), q * amp, 0.176 + 0.011 * (pitch - 72))
            if i in (7, 8, 12, 13, 14, 15, 16, 18, 20, 21) and (j == 0 or j == len(lead) - 1):
                add(bows, at + 0.041, reed(rng, pitch - 12), 0.067 * q, -0.378)
        # Knocks and muted bass on the return of the motif.
        if i in range(7, 19):
            for k in (0, 1.5, 3):
                if i in (11, 12, 13) and k:
                    continue
                t = clock(0.269)
                y = np.sin(tau * (hz(bass) * t + 0.457 * (1 - np.exp(-t * 46)))) + 0.118 * noise(
                    rng, t, 354, 1183
                )
                add(bows, e + B * k, y * np.exp(-21 * t) * (-np.expm1(-t * 501)), 0.073 * q, 0)
    for ch in range(2):
        t = clock(2.847)
        ir = noise(rng, t, 181, 5260) * np.exp(-2.968 * t) * np.minimum(1, t * 21)
        ir[:1524] = 0
        ir /= np.linalg.norm(ir)
        for at, g in [(0.043, 0.413), (0.062, 0.286), (0.124, 0.218)]:
            ir[round((at + 0.0041 * ch) * SR)] += g
        for part, level in ((keys, 0.398), (bows, 0.244)):
            parts["hall"][:, ch] += (
                level * fftconvolve(0.62 * part[:, ch] + 0.38 * part[:, 1 - ch], ir)[:N]
            )


def life(parts, rng):
    air, steps = parts["ambience"], parts["foley"]
    t = clock(LEN)
    a = MARKS

    def window(on, off, f=0.82):
        return np.clip((t - on) / f, 0, 1) * np.clip((off - t) / f, 0, 1)

    for ch in range(2):
        wind = 0.619 + 0.13 * np.sin(t * 1.15 + ch * 0.724) + 0.117 * np.sin(t * 0.428)
        road = window(0, a["Garden"]) + window(a["Home"] - 1, LEN)
        leaves = window(a["Crossing"] - 0.5, a["Brick"]) + window(a["Arbor"] - 1, a["Return"] + 0.4)
        shore = window(a["Rill"] - 1, a["Sill"] + 0.42, 0.572) + window(
            a["Reflections"] - 0.8, a["Halo"] + 0.49
        )
        hiss = window(a["Question"] - 0.458, a["Arena"] + 0.156)
        air[:, ch] += wind * (0.00381 * noise(rng, t, 122, 1280) + 0.00091 * noise(rng, t, 2100, 7243))
        air[:, ch] += road * 0.002491 * noise(rng, t, 52, 264)
        air[:, ch] += leaves * wind * 0.00343 * noise(rng, t, 761, 4600)
        air[:, ch] += (hiss * 0.00181 + shore * 0.002439) * noise(rng, t, 1651, 5300)
    for time, pan in [
        (1.218, 0.592),
        (2.937, -0.443),
        (a["Crossing"] + 0.483, -0.624),
        (a["Rill"] + 0.081, 0.57),
        (a["Arbor"] + 0.322, 0.383),
    ]:
        for j in range(rng.integers(2, 5)):
            t = clock(0.154)
            f = rng.uniform(1971, 3158)
            y = np.sin(tau * (f * t - 2916 * t * t) + 2.71 * np.sin(109 * t)) + 0.221 * np.sin(
                tau * (1.97 * f * t - 3492 * t * t)
            )
            add(steps, time + j * 0.211, y * np.sin(np.pi * wet(0.154)) ** 2, 0.0067, pan)
    # Heel strike at alternating low points of the F04 height curve.
    for i in range(13):
        at = a["Crossing"] + (6.32 + 12.64 * i) / FPS
        if at >= a["Stone"]:
            break
        t = clock(0.267)
        y = noise(rng, t, 86, 357) * np.exp(-t * 29) + 0.331 * noise(rng, t, 889, 2862) * np.exp(
            -np.abs(t - 0.051) * 35
        )
        add(steps, at, y * (-np.expm1(-t * 727)), rng.uniform(0.027, 0.033), 0.121 * (-1) ** i)
    for i in range(82):
        t = clock(0.156)
        when = rng.uniform(0.019, 1.791)
        f = rng.uniform(512, 2037)
        y = np.sin(tau * f * (t + t * t * 1.52)) * (-np.expm1(-t * 611)) * np.exp(-t * 48)
        add(steps, a["Rill" if i % 2 else "Reflections"] + when, y, 0.00418, rng.uniform(-0.773, 0.773))
    for j in range(4):
        t = clock(0.383)
        y = (
            (0.26 * noise(rng, t, 72, 884) + np.sin(tau * (126 * t - 63 * t * t)))
            * np.exp(-t * 23)
            * (-np.expm1(-t * 729))
        )
        add(
            steps,
            a["Field"] + 0.063 + 0.518 * j - 0.041 * j * j,
            y,
            0.038 - 0.004 * j,
            -0.513 + 0.238 * j,
        )
    for j in range(2):
        t = clock(1.581)
        y = sum(np.sin(t * f * tau) * q for f, q in [(1298, 1), (2606, 0.422), (3806, 0.14)])
        add(
            steps,
            a["Rooms"] + 0.132 + 0.176 * j,
            y * np.exp(-4.442 * t) * (-np.expm1(-t * 287)),
            0.013,
            0.528,
        )
    for j in range(46):
        t = clock(0.131)
        y = np.sin(tau * rng.uniform(3631, 4381) * t) * (0.5 + 0.5 * np.sin(t * 160)) ** 3
        add(
            air,
            a["Reflections"] + j * 0.194,
            y * np.sin(np.pi * wet(0.131)) ** 2,
            0.00274,
            0.61 if j % 6 else -0.54,
        )


def main(folder):
    rng = np.random.default_rng(31690)
    parts = {
        k: np.zeros((N, 2), dtype=np.float64) for k in ("felt", "strings", "hall", "ambience", "foley")
    }
    music(parts, rng)
    life(parts, rng)
    t = clock(LEN)
    fade = (np.minimum(t / 0.218, 1) * np.minimum((LEN - t) / 1.689, 1))[:, None]
    for part in parts.values():
        part *= fade
    parts["premix"] = sum(parts.values())
    folder.mkdir(parents=True, exist_ok=True)
    for name, y in parts.items():
        assert np.isfinite(y).all() and np.max(np.abs(y)) < 0.995
        write(folder / (name + ".wav"), SR, y.astype("<f4"))
        print(name, round(float(np.abs(y).max()), 5), len(y), flush=True)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            folder / "premix.wav",
            "-af",
            "volume=4.00dB",
            "-ar",
            str(SR),
            "-c:a",
            "pcm_s24le",
            folder / "master.wav",
        ],
        check=True,
    )
    files = {
        k: hashlib.sha256((folder / (k + ".wav")).read_bytes()).hexdigest() for k in [*parts, "master"]
    }
    (folder / "score.json").write_text(
        json.dumps(
            dict(
                name="湖面的一天",
                samples=N,
                sample_rate=SR,
                bpm=60 / B,
                sha256=files,
                cues=MARKS,
                theme=LEAD,
            ),
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("audio/through-02"))
    parser.add_argument("--check-or-build", action="store_true")
    args = parser.parse_args()
    record = args.out / "score.json"
    if not args.check_or_build or not record.exists():
        if args.out.exists() and any(args.out.iterdir()):
            raise FileExistsError(f"Select a new --out for your mix. Kept {args.out} intact")
        main(args.out)
    info = json.loads(record.read_text())
    assert info["cues"] == MARKS and info["samples"] == N and info["sample_rate"] == SR
    assert info["theme"] == json.loads(json.dumps(LEAD))
    assert set(info["sha256"]) == {"felt", "strings", "hall", "ambience", "foley", "premix", "master"}
    for stem, h in info["sha256"].items():
        assert hashlib.sha256((args.out / (stem + ".wav")).read_bytes()).hexdigest() == h, stem
    print("SCORE", info["name"], N, SR, info["sha256"]["master"])
