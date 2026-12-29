"""Original energetic 124 BPM score for the FPV edit.

The four stems are generated from deterministic oscillators and noise. No
sample library or recorded performance is included.
"""
import argparse
import hashlib
import json
from math import pi, sin, tau
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, sosfilt

SR = 48000
BPM = 120
BEAT = 60 / BPM
DURATION = 96.0
N = round(DURATION * SR)


def clock(seconds=DURATION):
    return np.arange(round(seconds * SR), dtype=np.float64) / SR


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


def env(t, attack=0.006, decay=0.2):
    return np.minimum(t / attack, 1) * np.exp(-t / decay)


def synth(out):
    rng = np.random.default_rng(660124)
    t = clock()
    beat = np.zeros((N, 2), dtype=np.float64)
    bass = np.zeros_like(beat)
    synths = np.zeros_like(beat)
    foley = np.zeros_like(beat)
    # Four-bar chord loop with a bright suspended upper line.
    chords = [(45, 52, 57, 60), (43, 50, 55, 59), (40, 47, 52, 57), (41, 48, 53, 60)]
    for bar in range(round(DURATION / (BEAT * 4))):
        base = bar * 4 * BEAT
        chord = chords[bar % len(chords)]
        for j, note in enumerate(chord):
            st = base + j * BEAT * 0.5
            i = round(st * SR)
            length = min(N - i, round(BEAT * 1.7 * SR))
            q = np.arange(length) / SR
            wave = (np.sin(tau * midi(note) * q) + 0.34 * np.sin(tau * midi(note + 12) * q)) * env(q, 0.03, 1.3)
            synths[i : i + length, 0] += 0.052 * wave
            synths[i : i + length, 1] += 0.046 * wave
        # octave bass on one and the offbeat, with a short pitch slide.
        for st in (base, base + 2 * BEAT):
            i = round(st * SR)
            length = min(N - i, round(BEAT * 1.4 * SR))
            q = np.arange(length) / SR
            note = midi(chord[0] - 12)
            wave = np.sin(tau * (note * q + 0.04 * np.sin(tau * 1.5 * q))) * env(q, 0.004, 0.22)
            bass[i : i + length] += 0.26 * wave[:, None]
        # syncopated arpeggio leaves a gap for campus narration.
        for j in range(8):
            st = base + (j + 0.5) * BEAT * 0.5
            i = round(st * SR)
            length = min(N - i, round(BEAT * 0.33 * SR))
            q = np.arange(length) / SR
            note = midi(chord[(j + bar) % len(chord)] + 12)
            wave = np.sin(tau * note * q + 0.6 * np.sin(tau * 4 * q)) * env(q, 0.002, 0.09)
            synths[i : i + length, 0] += 0.038 * wave
            synths[i : i + length, 1] += 0.056 * wave
    # Kick, clap and hats. The transients provide a cut rhythm without using samples.
    for k in range(round(DURATION / BEAT)):
        st = k * BEAT
        i = round(st * SR)
        length = min(N - i, round(0.24 * SR))
        q = np.arange(length) / SR
        kick = np.sin(tau * (78 - 31 * q) * q) * env(q, 0.002, 0.115)
        beat[i : i + length] += 0.48 * kick[:, None]
        if k % 2:
            n = rng.standard_normal(length)
            clap = sosfilt(butter(3, [1000, 5600], btype="bandpass", fs=SR, output="sos"), n) * env(q, 0.001, 0.045)
            beat[i : i + length, 0] += 0.11 * clap
            beat[i : i + length, 1] += 0.09 * clap
        hi = round((st + BEAT * 0.5) * SR)
        hlen = min(N - hi, round(0.08 * SR))
        if hlen > 0:
            n = rng.standard_normal(hlen) * env(np.arange(hlen) / SR, 0.001, 0.025)
            beat[hi : hi + hlen, 0] += 0.028 * n
            beat[hi : hi + hlen, 1] += 0.034 * n
    # A moving wind/cloth layer gives the fly-through a sense of speed.
    wind = sosfilt(butter(2, 410, btype="lowpass", fs=SR, output="sos"), rng.standard_normal(N))
    pan = 0.5 + 0.45 * np.sin(tau * t / 19.0)
    foley[:, 0] += wind * 0.009 * (1 - pan)
    foley[:, 1] += wind * 0.009 * pan
    fade = np.minimum(t / 1.3, 1) * np.minimum((DURATION - t) / 2.4, 1)
    parts = {"beat": beat, "bass": bass, "synth": synths, "foley": foley}
    for key, value in parts.items():
        value *= fade[:, None]
        assert np.isfinite(value).all()
        write(out / (key + ".wav"), SR, value.astype("<f4"))
    master = sum(parts.values())
    master *= 0.82 / max(1e-6, np.max(np.abs(master)))
    write(out / "master.wav", SR, master.astype("<f4"))
    info = dict(name="HDU FPV Pulse", bpm=BPM, duration_s=DURATION, sample_rate=SR, stems={})
    for key in ["beat", "bass", "synth", "foley", "master"]:
        info["stems"][key] = hashlib.sha256((out / (key + ".wav")).read_bytes()).hexdigest()
    (out / "score.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print("SCORE66", info["stems"]["master"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("audio/through-66"))
    p.add_argument("--force", action="store_true")
    o = p.parse_args()
    if o.out.exists() and any(o.out.iterdir()) and not o.force:
        raise FileExistsError(o.out)
    o.out.mkdir(parents=True, exist_ok=True)
    synth(o.out)
