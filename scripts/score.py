"""过廊风 • 48 beats at 90 BPM. Deterministic stereo instruments and Foley, no samples."""

import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
length = 32.0
beat = length / 48
N = round(SR * length)
rng = np.random.default_rng(316)
music, room, foley = [np.zeros((N, 2), np.float64) for _ in range(3)]


def time(n):
    return np.arange(round(n * SR)) / SR


def put(dest, when, mono, gain, pan):
    i = round(when * SR)
    n = min(N - i, len(mono))
    if n <= 0:
        return
    pan = np.clip(pan, -1, 1)
    dest[i : i + n] += mono[:n, None] * gain * np.sqrt([0.5 - 0.5 * pan, 0.5 + 0.5 * pan])


def noise(t, lo, hi):
    b = butter(3, [lo, hi], fs=SR, btype="band", output="sos")
    x = sosfilt(b, rng.normal(size=len(t)))
    return x / (np.std(x) + 1e-9)


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def strike(at, pitch, volume, pan, stopped=False):
    f = hz(pitch)
    t = time(1.7 if stopped else 4.32)
    base = 2 * np.pi * t * f
    decay = (0.455 if stopped else 1.53) * (220 / f) ** 0.33
    sound = np.zeros(len(t))
    for i, weight in enumerate((1, 0.395, 0.14, 0.124, 0.038, 0.037, 0.009), 1):
        a = base * i * (1 + 0.000083 * i * i)
        partial = (
            np.sin(a) + 0.44 * np.sin(a * 1.0021 + 0.21) + 0.35 * np.sin(a * 0.9983 - 0.12)
        ) / 1.79
        sound += weight * partial * np.exp(-t * (1 + 0.77 * (i - 1)) / decay)
    sound += 0.098 * noise(t, 730, 3835) * np.exp(-t * 83)
    sound *= (-np.expm1(-t * 310)) * np.minimum(1, (t[-1] - t) * 4)
    put(music, at, sound, volume, pan)
    put(room, at, sound, volume * 0.4, pan)


def bow(at, pitch, volume, pan):
    t = time(4.39)
    f = hz(pitch)
    phase = 2 * np.pi * t * f + 0.036 * np.sin(2 * np.pi * 4.42 * t)
    env = (1 - np.exp(-t * 1.83)) * np.clip((t[-1] - t) / 1.86, 0, 1) ** 1.6
    sound = np.zeros(len(t))
    for i, w in enumerate((1, 0.25, 0.14, 0.071, 0.036, 0.019), 1):
        sound += w * (np.sin(i * phase * 0.998) + 0.77 * np.sin(i * phase * 1.0023 + 0.35))
    put(music, at, sound * env, volume, pan)
    put(room, at, sound * env, 0.36 * volume, pan)


# D major with an open fifth, successive answers in the upper register; resolve on add9.
harmony = [
    (38, 57, 61, 66),
    (45, 57, 62, 64),
    (35, 54, 62, 64),
    (43, 55, 59, 66),
    (40, 55, 59, 62),
    (45, 55, 61, 64),
    (42, 54, 57, 62),
    (43, 55, 59, 62),
    (35, 54, 57, 62),
    (40, 55, 59, 66),
    (45, 52, 59, 62),
    (38, 54, 57, 64),
]
melody = [
    [(0, 69), (0.75, 73), (1.5, 74), (3, 76)],
    [(0.04, 78), (2, 76), (2.5, 73), (3.5, 69)],
    [(0, 71), (1.5, 74), (2.25, 76), (3, 78)],
    [(0, 76), (1, 74), (2.5, 71)],
    [(0, 67), (0.75, 71), (1.5, 74), (3, 76)],
    [(0.03, 76), (0.5, 78), (1, 81), (2.5, 76)],
    [(0, 73), (1, 74), (1.5, 76), (3, 69)],
    [(0, 71), (1, 74), (2, 78), (3, 79), (3.5, 81)],
    [(0, 83), (1.5, 81), (2.25, 78), (3, 76)],
    [(0.05, 79), (1.5, 78), (2, 76), (3.5, 71)],
    [(0, 69), (1, 73), (1.5, 74), (2.5, 76), (3, 73)],
    [(0, 74), (0.5, 69), (1.5, 62)],
]
for bar, (bass, a, b, c) in enumerate(harmony):
    at = 0.125 + bar * 4 * beat
    level = (0.72, 0.77, 0.81, 0.84, 0.85, 0.93, 1, 0.98, 1, 0.86, 0.72, 0.67)[bar]
    for i, note in enumerate((bass, a, b)):
        bow(at, note, (0.044 if i == 0 else 0.016) * level, [-0.09, -0.52, 0.54][i])
    strike(at, bass, 0.156 * level, -0.07)
    for j, note in enumerate((a, b, c, b)):
        if bar == 11 and j > 1:
            break
        strike(
            at + beat * (j + 0.41) + rng.uniform(-0.022, 0.021),
            note,
            level * (0.072 if j % 2 == 0 else 0.056),
            -0.32 + j * 0.165,
            True,
        )
    for i, (offset, note) in enumerate(melody[bar]):
        strike(
            at + offset * beat + rng.uniform(-0.011, 0.011),
            note,
            level * (0.152 if i == 0 else 0.119),
            0.178,
        )
# Synthetic diffuse early reflections with asymmetric tails.
for ch in (0, 1):
    t = time(2.5)
    ir = noise(t, 136, 5900) * np.exp(-3.31 * t) * np.minimum(1, t * 29)
    ir[:1360] = 0
    ir = ir / np.linalg.norm(ir)
    for s, a in [(0.036, 0.52), (0.064, 0.27), (0.138, 0.18)]:
        ir[round((s + ch * 0.003) * SR)] += a
    music[:, ch] += fftconvolve(0.55 * room[:, ch] + 0.45 * room[:, 1 - ch], ir)[:N]
for ch in (0, 1):
    t = time(length)
    rustle = noise(t, 180, 1700) + 0.18 * noise(t, 3700, 7300)
    foley[:, ch] += (
        0.0057 * rustle * (0.84 + 0.23 * np.cos(t * 1.62 + 0.3 * ch) + 0.26 * np.sin(2.7 * t))
    )
    foley[:, ch] += 0.0067 * noise(t, 76, 330) * (0.65 + 0.3 * np.sin(0.53 * t + ch))
    foley[:, ch] += (
        0.009 * noise(t, 310, 2800) * np.exp(-(((t - 26.83) / 1.52) ** 2)) * (0.7 + 0.3 * np.sin(4 * t))
    )
for at, f, pan in [
    (1.46, 2138, -0.5),
    (1.79, 2380, -0.36),
    (5.41, 3000, 0.61),
    (6.31, 2710, 0.53),
    (20.35, 2240, -0.28),
    (20.61, 2580, -0.35),
    (23.49, 3114, 0.57),
]:
    t = time(0.227)
    sound = np.sin(2 * np.pi * f * (t + 0.98 * t * t - 4.13 * t**3)) * 0.87 + 0.13 * np.sin(
        2 * np.pi * 890 * t
    )
    put(foley, at, sound * np.sin(np.pi * t / 0.227) ** 2, 0.019, pan)
for i in range(10):
    t = time(0.36)
    shoe = (noise(t, 61, 239) + 0.22 * noise(t, 862, 2430)) * np.exp(-23 * t) * (1 - np.exp(-490 * t))
    shoe += 0.36 * noise(t, 205, 2532) * np.exp(-(((t - 0.109) / 0.046) ** 2))
    put(foley, 5.22 + i * 0.552 + rng.uniform(-0.009, 0.009), shoe, 0.037, (-1) ** i * 0.17)
for at, f, pan in [(17.17, 125, -0.32), (17.62, 142, 0.11), (17.98, 148, 0.32)]:
    t = time(0.32)
    put(
        foley,
        at,
        (0.21 * noise(t, 63, 908) + np.sin(2 * np.pi * (f * t - 62 * t * t))) * np.exp(-t * 21),
        0.054,
        pan,
    )
for at in (21.93, 22.054):
    t = time(1.36)
    sound = sum(np.sin(2 * np.pi * f * t) * w for f, w in [(1247, 1), (2510, 0.45), (3895, 0.135)])
    put(foley, at, sound * np.exp(-t * 4.42) * (1 - np.exp(-t * 415)), 0.016, 0.53)


def save():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("audio/through-01"))
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    t = time(length)
    envelope = (np.minimum(t / 0.27, 1) * np.minimum((length - t) / 1.64, 1))[:, None]
    music[:] *= envelope
    foley[:] *= envelope
    for k, track in [("music", music), ("ambience", foley), ("premix", music + foley)]:
        assert np.isfinite(track).all() and np.max(abs(track)) < 0.999
        print(k, np.max(abs(track)), len(track))
        write(args.out / (k + ".wav"), SR, track.astype(np.float32))


if __name__ == "__main__":
    save()
