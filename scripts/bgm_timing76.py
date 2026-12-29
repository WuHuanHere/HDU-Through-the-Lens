"""Measure Wind at Xiasha. Only editorial times are on the film grid.

Read the stereo performance, independently of the cuts. Time is the centre
of each 40 ms Hann window. Report nearby transients, including misses. This
cannot identify instrumentation or turn every attack into a downbeat.
"""

import argparse
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from wind_edit76 import FIRST, FPS, MIX, SCORE, SCORE_SHA, cues, timeline
from wind_foley76 import EFFECTS, sha
from wind_mix76 import RATE, SIZE

OUT = Path("data/metadata/xiasha76-wind-score.json")
HOP = RATE // 200
WINDOW = HOP * 8
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def read_music(path):
    with wave.open(str(path)) as w:
        assert w.getparams()[:4] == (2, 2, RATE, SIZE)
        return np.frombuffer(w.readframes(SIZE), "<i2").reshape(-1, 2)


def flux(audio):
    """5 ms steps, positive log-magnitude increments in the first 8 kHz."""
    length = audio.shape[0]
    assert length % RATE == 0
    hann = np.hanning(WINDOW)
    result = np.empty(length // HOP)
    prev = np.zeros((3, 320))
    for t in range(0, length, RATE):
        start = t - WINDOW // 2
        end = t + RATE + WINDOW // 2
        raw = audio[max(0, start) : min(length, end)].mean(1) / 32768
        data = np.pad(raw, (max(0, -start), max(0, end - length)))
        win = np.lib.stride_tricks.sliding_window_view(data, WINDOW)[::HOP][:200]
        mag = abs(np.fft.rfft(win * hann))[:, :320] / (WINDOW / 4)
        block = np.concatenate((prev, np.log1p(150 * mag)))
        result[t // HOP : t // HOP + 200] = np.maximum(0, block[3:] - block[:-3]).sum(1)
        prev = block[-3:]
    return np.convolve(result, [0.12, 0.22, 0.32, 0.22, 0.12], mode="same")


def attacks(signal):
    threshold = max(1e-12, np.percentile(signal, 68))
    peaks = np.flatnonzero(
        (signal >= threshold)
        & (signal > np.r_[-1, signal[:-1]])
        & (signal >= np.r_[signal[1:], -1])
    )
    # Retain only the stronger member of a local pair within 80 ms.
    return np.array(
        [i for i in peaks if signal[i] == signal[max(0, i - 16) : i + 17].max()],
        dtype=int,
    )


def nearest(peaks, signal, index):
    """Nearest salient peak in +/- 175 ms. Never invent a missing accent."""
    seconds = index / FPS
    x = np.asarray(peaks) * HOP / RATE
    if not len(x):
        return None
    k = int(np.argmin(np.abs(x - seconds)))
    if abs(x[k] - seconds) > 0.175:
        return None
    return {
        "time_s": round(float(x[k]), 3),
        "delta_ms": round(float(x[k] - seconds) * 1e3, 2),
        "flux": round(float(signal[peaks[k]]), 2),
    }


def classes(data):
    """Twelve pitch-class energies. Local spectral peaks 60–1300 Hz.

    Report a distribution rather than inferring exact chords from polyphony.
    """
    comp = np.zeros(12)
    for i in range(0, len(data) - RATE // 2 + 1, RATE // 4):
        x = data[i : i + RATE // 2].mean(1) / 32768
        mag = np.abs(np.fft.rfft(x * np.hanning(len(x)), n=65536))
        k = np.flatnonzero((mag[1:-1] > mag[:-2]) & (mag[1:-1] >= mag[2:])) + 1
        k = k[(k * RATE / 65536 >= 60) & (k * RATE / 65536 <= 1300)]
        if not len(k) or mag[k].max() < 1e-6:
            continue
        k = k[mag[k] > mag[k].max() * 0.06]
        midi = 69 + 12 * np.log2(k * RATE / 65536 / 440)
        comp += np.bincount(
            np.rint(midi).astype(int) % 12, weights=mag[k], minlength=12
        )
    return {
        key: round(float(v * 100 / max(comp.sum(), 1e-12)), 2)
        for key, v in zip(NAMES, comp, strict=True)
    }


def loudness(path, start=0, duration=96):
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-nostats",
        "-xerror",
        "-ss",
        str(start),
        "-t",
        str(duration),
        "-i",
        str(path),
        "-vn",
        "-af",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    output = subprocess.run(
        cmd, capture_output=True, text=True, check=True
    ).stderr.rsplit("Summary:", 1)[-1]

    def take(key):
        return float(re.search(key + r":\s+(-?\d+\.\d+)", output)[1])

    return {
        "integrated_lufs": take("I"),
        "true_peak_dbtp": take("Peak"),
        "lra_lu": take("LRA"),
    }


def entries(find):
    return [
        {
            "camera": t.camera,
            "section": t.origin["section"],
            "stage": [t.first, t.last],
            "edit_1based": [t.start + 1, t.stop],
            "time_s": [t.start / FPS, t.stop / FPS],
            "old_start_s": (t.origin["first"] - FIRST) / FPS,
            "attack": find(t.start),
        }
        for t in timeline()
    ]


def pcm24(f):
    x = np.frombuffer(f.readframes(RATE), np.uint8).astype("int32").reshape(-1, 2, 3)
    return ((x[:, :, 0] << 8) | (x[:, :, 1] << 16) | (x[:, :, 2] << 24)) >> 8


def mix_test(audio):
    with wave.open(str(MIX)) as w, wave.open(str(EFFECTS)) as e:
        assert e.getparams() == w.getparams() and w.getparams()[:4] == (
            2,
            3,
            RATE,
            SIZE,
        )
        energy = 0.0
        for i in range(0, SIZE, RATE):
            out = pcm24(w)
            assert np.array_equal(
                out, audio[i : i + RATE].astype("int32") * 256 + pcm24(e)
            )
            energy += out.astype("float64").T @ out
        ratio = (energy.sum() / 2) / np.trace(energy)
        return {
            "verified_stereo_samples": SIZE,
            "mono_to_stereo_mean_square_db": round(float(10 * np.log10(ratio)), 3),
            "left_right_correlation": round(
                float(energy[0, 1] / np.sqrt(energy[0, 0] * energy[1, 1])), 4
            ),
        }


def build():
    assert sha(SCORE) == SCORE_SHA
    audio = read_music(SCORE)
    signal = flux(audio)
    peaks = attacks(signal)

    def find(i):
        return nearest(peaks, signal, i)

    spans = [(0, 16), (16, 32), (32, 48), (48, 66), (66, 76), (76, 90), (90, 96)]
    return {
        "revision": "xiasha76-wind",
        "fps": FPS,
        "editorial_grid_seconds": 0.25,
        "audio": [
            dict(file=str(p), sha256=sha(p), **loudness(p))
            for p in (SCORE, MIX, EFFECTS)
        ],
        "sum_check": mix_test(audio),
        "song_blocks_16s": [
            dict(start_s=s, **loudness(SCORE, s, 16)) for s in range(0, 96, 16)
        ],
        "pitch_classes_percent": {
            f"{a}-{b}": classes(audio[a * RATE : b * RATE]) for a, b in spans
        },
        "window_ms": 40,
        "hop_ms": 5,
        "lag_ms": 15,
        "percentile": 68,
        "minimum_distance_ms": 80,
        "match_radius_ms": 175,
        "threshold": round(float(np.percentile(signal, 68)), 3),
        "attacks": len(peaks),
        "shots": entries(find),
        "cues": {
            name: {
                "frame": i + 1,
                "time_s": i / FPS,
                "sample": i * 2000,
                "attack": find(i),
            }
            for name, i in cues().items()
        },
        "limit": "Local peaks of smoothed spectral flux in the music alone. No score, beat tracker, chord labels or constant-tempo claim. Positive delta means sound after picture.",
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    data = build()
    if args.save:
        with OUT.open("x") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    elif OUT.exists():
        assert data == json.loads(OUT.read_bytes())
    for row in data["shots"]:
        print(row["camera"], row["time_s"], row["attack"])
    for span, pc in data["pitch_classes_percent"].items():
        print(span, sorted(pc.items(), key=lambda kv: -kv[1])[:5])
    print(data["sum_check"])
