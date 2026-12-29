"""风起下沙. A 48-bar score anchored to the native camera edit, no external audio.

The call (E, A, B, C#, B) travels from a felt piano to layered electric
plucks. A half-time reading break and a two-beat pickup at the track keep
the highlights clear. All stems are 48 kHz stereo and start at sample zero.
"""

import argparse
import hashlib
import json
import os
import subprocess
from functools import lru_cache
from math import pi, sin, tau
from pathlib import Path

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
from flight_edit import BEAT, BPM, FIRST, FPS, TOTAL, edit
from scipy.io.wavfile import read, write
from scipy.signal import fftconvolve
from score_dawn import clock, felt, hz, noise

SR = 48000
PULSE = SR * BEAT // FPS
N = TOTAL * SR // FPS
B = PULSE / SR
TRACKS = ("kit", "drive", "keys", "lead", "air", "place")
CUES = {q["name"].split()[-1]: (q["first"] - FIRST) * SR // FPS for q in edit()}
assert N == 48 * 4 * PULSE and BPM == 120 and len(CUES) == 24
# F# minor, opening out to A major. The final chord has a ninth and no third in the bass.
HARMONY = {
    "f": (30, (49, 57, 61, 68)),
    "d": (38, (50, 57, 61, 66)),
    "a": (33, (52, 57, 61, 71)),
    "e": (40, (52, 56, 59, 66)),
    "b": (35, (50, 57, 62, 66)),
    "c": (37, (52, 56, 61, 64)),
    "s": (40, (52, 57, 59, 66)),
    "g": (32, (52, 56, 59, 64)),
}
BARS = (
    "fdas"
    + "fdae"
    + "fdbe"
    + "adfs"
    + "fdbe"
    + "dade"
    + "fdae"
    + "bdef"
    + "dafs"
    + "fdae"
    + "bdas"
    + "daaa"
)
assert len(BARS) == 48
HOOK = [(0, 64, 0.72), (0.75, 69, 0.62), (1.5, 71, 0.35), (2, 73, 1.34), (3.5, 71, 0.42)]
ANS = [(0, 69, 0.88), (1, 66, 0.58), (1.75, 64, 0.38), (2.5, 61, 0.63), (3.25, 64, 0.64)]


def insert(track, sample, y, gain, pan=0.0):
    k = int(sample)
    a = max(0, -k)
    b = min(len(y), N - k)
    if b <= a:
        return
    pan = np.clip(pan, -1, 1)
    track[k + a : k + b] += y[a:b, None] * (gain * np.sqrt([0.5 - 0.5 * pan, 0.5 + 0.5 * pan]))


def play(track, beat, y, gain, pan=0.0):
    insert(track, round(beat * PULSE), y, gain, pan)


def env(t, attack, release):
    return (-np.expm1(-t / attack)) * np.minimum(1, (t[-1] - t) / release)


@lru_cache(maxsize=80)
def note(kind, key, beats):
    f = hz(key)
    t = clock(B * beats)
    a = tau * f * t
    if kind == "bass":
        phase = a + 0.35 * (1 - np.exp(-22 * t))
        wave = (
            np.sin(phase)
            + 0.37 * np.sin(2 * phase)
            + 0.18 * np.sin(3 * phase)
            + 0.076 * np.sin(4 * phase)
        )
        return np.tanh(1.24 * wave) * env(t, 0.008, 0.049) * np.exp(-t * 0.94)
    if kind == "pad":
        phase = a + 0.085 * np.sin(tau * 4.39 * t + 0.1 * key)
        y = sum(
            (np.sin(phase * j * 0.9979 + 0.41) + np.sin(phase * j * 1.0023 - 0.62)) * (0.5 / j**1.51)
            for j in (1, 2, 3, 4, 5, 6)
        )
        return y * env(t, 0.121, 0.25)
    if kind == "pick":
        phase = a + 0.133 * np.exp(-t * 35)
        return (
            np.sin(phase + 0.87 * np.sin(phase * 2.002) * np.exp(-t * 21))
            * np.exp(-t * 8.12)
            * env(t, 0.0019, 0.049)
        )
    phase = a + 0.102 * np.sin(tau * 5.08 * t) * np.minimum(1, 4.8 * t) + 0.165 * np.exp(-t * 31)
    # Low-pass a detuned saw stack with a decaying attack partial.
    body = sum(
        (
            np.sin(phase * j)
            + 0.44 * np.sin(phase * j * 1.0031 + 0.24)
            + 0.38 * np.sin(phase * j * 0.9968 - 0.34)
        )
        / j**1.26
        for j in range(1, 11)
    )
    return np.tanh(0.94 * body) * env(t, 0.009, 0.077) * (0.73 + 0.27 * np.exp(-9 * t))


def percussion(kit, rng):
    t = clock(0.49)
    kick = np.tanh(1.83 * np.sin(tau * (49 * t + 2.77 * (1 - np.exp(-39 * t)))) * np.exp(-10.11 * t))
    kick += 0.21 * noise(rng, t, 1045, 5939) * np.exp(-350 * t)
    kick *= env(t, 0.00079, 0.044)
    t = clock(0.36)
    snare = env(t, 0.0009, 0.047) * (
        0.79 * np.sin(tau * (181 * t + 0.34 * (1 - np.exp(-t * 79)))) * np.exp(-t * 22)
        + 0.61 * noise(rng, t, 652, 8533) * np.exp(-t * 16)
    )
    clap = noise(rng, t, 819, 4072) * sum(
        np.where(t > q, np.exp(-np.maximum(0, t - q) * 94), 0) for q in [0.001, 0.01, 0.022]
    )
    for k in range(192):
        if k < 8 or k >= 184 or 74 <= k < 84 or 142 <= k < 146 or 154 <= k < 164:
            continue
        open_up = 16 <= k < 74 or 98 <= k < 154 or k >= 172
        if open_up or k % 4 in (0, 3):
            play(kit, k, kick, 0.48 if open_up else 0.31)
        if (open_up and k % 2 == 1) or (not open_up and k % 4 == 2):
            play(kit, k + 0.008, snare, 0.221 if open_up else 0.172, -0.066)
            play(kit, k + 0.029, clap, 0.067, 0.24)
            play(kit, k + 0.044, clap, 0.057, -0.33)
        for u in [0.25, 0.5, 0.75] if open_up else [0.5]:
            dur = 0.149 if u == 0.5 and k % 4 in (1, 3) else 0.063
            t = clock(dur)
            hat = (
                noise(rng, t, 6971, 13738)
                * env(t, 0.00072, 0.021)
                * np.exp(-t * (18 if dur > 0.1 else 61))
            )
            play(
                kit,
                k + u + 0.012 * (u != 0.5),
                hat,
                (0.063 if u == 0.5 else 0.026) * rng.uniform(0.77, 1.091),
                0.36 if k % 2 else -0.31,
            )
    for at in (15, 49, 59, 73, 97, 113, 123, 133, 145, 153, 171, 179):
        for j in range(4):
            t = clock(0.24)
            pitch = 149 - 19 * j
            wave = (
                (
                    np.sin(tau * (t * pitch + 0.231 * (1 - np.exp(-t * 71))))
                    + 0.164 * noise(rng, t, 133, 1524)
                )
                * env(t, 0.002, 0.033)
                * np.exp(-t * 14)
            )
            play(kit, at + j / 4, wave, 0.093 + j * 0.037, -0.58 + 0.34 * j)
    for beat in (16, 50, 60, 84, 98, 124, 146, 164, 172, 180):
        t = clock(1.72)
        wash = noise(rng, t, 3750, 15341) * env(t, 0.011, 0.31) * np.exp(-t * 3.66)
        play(kit, beat, wash, 0.062, -0.36)
        play(kit, beat + 0.021, wash, 0.058, 0.36)


def music(parts, rng):
    keys, lead, bass = parts["keys"], parts["lead"], parts["drive"]
    for bar, ch in enumerate(BARS):
        start = bar * 4
        root, voicing = HARMONY[ch]
        strength = 1.0 if 4 <= bar <= 17 or 25 <= bar <= 37 or 42 <= bar <= 44 else 0.69
        for j, key in enumerate(voicing):
            play(
                keys,
                start + 0.011 * j,
                note("pad", key, 4.59),
                0.079 * strength,
                (-0.53, 0.33, -0.26, 0.57)[j],
            )
            if bar < 4 or bar in (18, 19, 20, 21, 38, 39, 40, 45, 46):
                play(keys, start + 0.126 * j, felt(rng, key, True), 0.072, -0.4 + j * 0.199)
        if bar < 2 or bar >= 46:
            continue
        if bar in (19, 20, 39, 40):
            play(bass, start, note("bass", root, 3.68), 0.133)
            continue
        for u, span, octave in [
            (0, 0.87, 0),
            (0.98, 0.46, 12),
            (1.52, 0.47, 0),
            (2, 0.69, 0),
            (2.76, 0.23, 12),
            (3.01, 0.44, 0),
            (3.51, 0.43, 0),
        ]:
            if 74 <= start + u < 84 or 142 <= start + u < 146 or 154 <= start + u < 164:
                continue
            play(
                bass,
                start + u,
                note("bass", root + octave, span),
                strength * (0.156 if octave else 0.254),
            )
        for j in range(8):
            beat = start + j * 0.5
            if 74 <= beat < 84 or 142 <= beat < 146 or 154 <= beat < 164:
                continue
            pitch = voicing[[0, 1, 2, 1, 3, 1, 2, 3][j]] + 12
            play(
                keys,
                beat + 0.016 * (j % 2),
                note("pick", pitch, 0.77),
                strength * (0.092 if j % 2 else 0.067),
                0.48 * sin(j * 2.41 + bar),
            )
    for start in [0, 16, 24, 32, 50, 60, 68, 74, 84, 98, 106, 114, 124, 134, 146, 154, 164, 172, 180]:
        quiet = start in [0, 74, 154, 180]
        line = HOOK + [(4 + u, k, d) for u, k, d in ANS]
        if start in (24, 60, 106, 134, 164):
            line = [
                (0, 76, 1.3),
                (1.5, 73, 0.43),
                (2, 71, 0.81),
                (3, 69, 0.85),
                (4, 68, 1.28),
                (5.5, 66, 0.46),
                (6, 64, 1.69),
            ]
        if start == 180:
            line = [(0, 64, 1), (1, 69, 1), (2, 71, 1), (3, 73, 1.86), (5, 76, 1.8), (7, 69, 2)]
        for u, k, d in line:
            if start + u >= min(
                [
                    s
                    for s in (
                        16,
                        24,
                        32,
                        50,
                        60,
                        68,
                        74,
                        84,
                        98,
                        106,
                        114,
                        124,
                        134,
                        142,
                        146,
                        154,
                        164,
                        172,
                        180,
                        192,
                    )
                    if s > start
                ]
            ):
                continue
            when = start + u
            if quiet:
                play(lead, when, felt(rng, k, False), 0.147, 0.17 * sin(u))
                continue
            play(lead, when, note("lead", k, d), 0.125, -0.06)
            play(lead, when + 0.009, note("pick", k + 12, 0.91), 0.075, 0.17)
            if start in (50, 124, 146, 172):
                play(lead, when + 0.019, note("lead", k - 12, d), 0.074, 0.23)
    for stem in (keys, bass, lead):
        # A small amount of rhythmic ducking, with space for the kick transient.
        phase = (np.arange(N) % PULSE) / SR
        stem *= 1 - (0.32 if stem is bass else 0.19) * np.exp(-phase[:, None] * 18)


def environment(parts, rng):
    air, place = parts["air"], parts["place"]
    for i, sample in enumerate(CUES.values()):
        if i == 0:
            continue
        dur = 0.751 if i not in (2, 7, 8, 15, 19) else 1.34
        t = clock(dur)
        shape = np.sin(pi * t / dur) ** 3.4
        sound = shape * (
            noise(rng, t, 121, 1261) * 0.82 + noise(rng, t, 982, 5001) * (0.04 + 0.2 * shape)
        )
        amp = 0.053 if dur > 1 else 0.024
        for ch in range(2):
            k = sample - int(0.54 * len(t))
            swipe = np.linspace(0.24, 1, len(t))
            air[k : k + len(t), ch] += amp * sound * (swipe if (i + ch) % 2 else swipe[::-1])
    for ch in range(2):
        t = clock(N / SR)
        air[:, ch] += noise(rng, t, 119, 2132) * 0.004 * (0.71 + 0.25 * np.sin(t * 1.83 + 0.56 * ch))
        for when, span in [("Water", 3), ("Lake", 5), ("Arbor", 5)]:
            t = clock(span)
            k = CUES[when]
            place[k : k + len(t), ch] += 0.009 * noise(rng, t, 537, 4383) * np.sin(pi * t / span) ** 1.3
    for when in ["Through", "Question", "Arbor", "Sprint"]:
        sample = CUES[when]
        t = clock(0.49)
        hit = (
            np.sin(tau * (57 * t + 0.65 * (1 - np.exp(-t * 31)))) * env(t, 0.003, 0.1) * np.exp(-t * 6)
        )
        insert(air, sample, hit, 0.174)
    for j in range(4):
        t = clock(0.22)
        page = noise(rng, t, 619, 6118) * np.sin(pi * t / 0.22) ** 3
        insert(place, CUES["Readers"] + int((0.45 + j * 1.1) * SR), page, 0.019, -0.32 + 0.12 * j)
    for j in range(10):
        t = clock(0.22)
        sole = noise(rng, t, 147, 858) * np.exp(-t * 35) * env(t, 0.00081, 0.04)
        insert(place, CUES["Surface"] + int((0.11 + j * 0.346) * SR), sole, 0.064, (-1) ** j * 0.37)
    for base in ("Approach", "Readers", "Lake"):
        for j in range(4):
            t = clock(0.19)
            insert(
                place,
                CUES[base] + int((0.271 * j + 0.197) * SR),
                np.sin(tau * ((2691 + j * 38) * t - 2540 * t * t) + 0.93 * np.sin(t * 121))
                * np.sin(pi * t / 0.19) ** 2,
                0.009,
                -0.49 + 0.185 * j,
            )
    for j in range(2):
        t = clock(1.44)
        bell = sum(np.sin(t * f * tau) * g for f, g in ((1358, 1), (2711, 0.37), (3894, 0.17)))
        insert(
            place,
            CUES["Street"] + int((0.312 + j * 0.145) * SR),
            bell * np.exp(-4.5 * t) * env(t, 0.0013, 0.25),
            0.025,
            -0.32,
        )


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def levels(wav):
    r = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(wav),
            "-af",
            "loudnorm=I=-16:LRA=11:TP=-2:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    m = json.loads(r.stderr[r.stderr.rindex("{") : r.stderr.rindex("}") + 1])
    return {key: float(m[key]) for key in ["input_i", "input_tp", "input_lra"]}


def build(out):
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(681201)
    parts = {name: np.zeros((N, 2), dtype="f") for name in TRACKS}
    percussion(parts["kit"], rng)
    music(parts, rng)
    environment(parts, rng)
    # Dotted eighth echo on the melody, distinct early reflections on each side.
    for i in range(1, 4):
        d = round(i * 0.75 * PULSE)
        parts["air"][d:] += parts["lead"][:-d, :: -1 if i % 2 else 1] * 0.283**i
    for c in range(2):
        t = clock(1.81)
        ir = noise(rng, t, 271, 5388) * np.exp(-t * 4.2) * env(t, 0.016, 0.151)
        ir = ir / np.linalg.norm(ir)
        for at, amp in [(0.015, 0.352), (0.033, -0.281), (0.056, 0.227)]:
            ir[int((at + c * 0.003) * SR)] += amp
        wet = fftconvolve(parts["keys"][:, c] + parts["lead"][:, c], ir.astype("f"))[:N]
        parts["air"][:, c] += 0.052 * wet
    t = clock(N / SR)
    fade = np.minimum(1, t / 0.23) * np.minimum(1, (t[-1] - t) / 2.161)
    for name, y in parts.items():
        y *= fade[:, None]
        assert np.isfinite(y).all() and abs(y).max() < 1
        write(out / (name + ".wav"), SR, y)
    mix = sum(parts.values())
    mix = np.tanh(1.41 * mix) * 0.87
    write(out / "mix.wav", SR, mix.astype("f"))
    pre = levels(out / "mix.wav")
    gain = min(-16.0 - pre["input_i"], -2.1 - pre["input_tp"])
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-i",
            out / "mix.wav",
            "-af",
            f"volume={gain:.4f}dB",
            "-c:a",
            "pcm_s24le",
            out / "master.wav",
        ],
        check=True,
    )
    info = dict(
        title="风起下沙",
        bpm=BPM,
        fps=FPS,
        frames=TOTAL,
        sample_rate=SR,
        samples=N,
        bars=BARS,
        cut_samples=list(CUES.values()),
        master_gain_db=round(gain, 4),
        **levels(out / "master.wav"),
        sha256={name: digest(out / (name + ".wav")) for name in (*TRACKS, "mix", "master")},
    )
    (out / "score.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")


def check(out):
    info = json.loads((out / "score.json").read_text())
    assert info["cut_samples"] == list(CUES.values()) and info["bpm"] == BPM and info["frames"] == TOTAL
    assert set(info["sha256"]) == set((*TRACKS, "mix", "master"))
    for name, h in info["sha256"].items():
        path = out / (name + ".wav")
        assert digest(path) == h
        sr, data = read(path)
        assert sr == SR and data.shape == (N, 2) and np.isfinite(data).all()
    assert -18 < info["input_i"] < -14 and info["input_tp"] <= -1.8, info
    print("SCORE", info["title"], BPM, info["input_i"], info["input_tp"], info["sha256"]["master"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", type=Path, default=Path("audio/through-rise"))
    cli.add_argument("--check-or-build", action="store_true")
    args = cli.parse_args()
    if not args.check_or_build or not (args.out / "score.json").exists():
        build(args.out)
    check(args.out)
