"""Verify the PCM sum, attack timing, and stem alignment of the live scene."""

import json
import wave
from contextlib import ExitStack
from pathlib import Path

import bgm_timing76 as metering
import numpy as np
from daybreak_assets76 import CREDITS, EFFECTS, META, MIX, MIX_SHA, MUSIC, STEMS
from daybreak_edit76 import FPS, TOTAL, cues, pickups, timeline
from daybreak_mix76 import ORIGINAL, credit_text, effects_plan
from daybreak_score76 import SCORE
from wind_foley76 import conform, open_layers, sha

RATE = 48000
SAMPLES = RATE * TOTAL // FPS
REPORT = META / "xiasha76-daybreak-score.json"


def pcm():
    assert SAMPLES == 4608000 and RATE // FPS == 2000
    files = (*STEMS, ("film", MIX, MIX_SHA))
    assert all(sha(p) == h for _, p, h in files) and sha(SCORE) == ORIGINAL
    assert credit_text() == CREDITS.read_text()
    audio = np.empty((SAMPLES, 2), "f")
    with ExitStack() as exits:
        inputs = [exits.enter_context(wave.open(str(p), "rb")) for _, p, _ in files]
        assert all(w.getparams()[:4] == (2, 3, RATE, SAMPLES) for w in inputs)
        raw = exits.enter_context(wave.open(str(SCORE), "rb"))
        energy = np.zeros((2, 2))
        for i in range(0, SAMPLES, RATE):
            song, fx, result = [metering.pcm24(w) for w in inputs]
            assert np.array_equal(song + fx, result) and abs(result).max() < 2**23 - 1
            energy += result.astype("d").T @ result
            audio[i : i + RATE] = song / 256
            old = np.frombuffer(raw.readframes(RATE), "<i2").reshape(-1, 2)
            if i >= RATE * 80:
                assert np.array_equal(old, audio[i : i + RATE])
    signal = metering.flux(audio)
    attacks = metering.attacks(signal)

    # Timing of a measured attack minus first displayed frame. No forced grid.
    def point(label, index):
        return {
            "name": label,
            "frame": index + 1,
            "time_s": round(index / FPS, 6),
            "attack": metering.nearest(attacks, signal, index),
        }

    cuts = [point(t.key, t.start) for t in timeline()]
    action = [point(k, cues()[k]) for k in ("穿柱", "蹬地", "越肩")]
    for cue in action:
        assert abs(cue["attack"]["delta_ms"]) <= 1000 / FPS
    transients = [abs(c["attack"]["delta_ms"]) for c in cuts[1:] if c["attack"]]
    return {
        "samples_per_channel": SAMPLES,
        "exact_addition": True,
        "original_tail_samples": 16 * RATE,
        "mono_energy_db": round(
            float(10 * np.log10(energy.sum() / (2 * np.trace(energy)))), 3
        ),
        "correlation": round(
            float(energy[0, 1] / np.sqrt(energy[0, 0] * energy[1, 1])), 5
        ),
        "cuts": cuts,
        "actions": action,
        "within_a_frame": sum(v <= 1000 / FPS for v in transients),
        "median_absolute_ms": round(float(np.median(transients)), 3),
        "matched": len(transients),
    }


def movement():
    from sprint_poses import FIRST, HALF

    assert (FIRST, HALF) == (9 / FPS, 6 / FPS)
    marks = cues()
    launch = marks["蹬地"] * 2000
    plan = effects_plan()
    dry = open_layers()["track"]
    shoes = conform(dry, plan["track"][0], launch - RATE, 5 * RATE)
    first = int(np.flatnonzero(abs(shoes).max(axis=1) > 1e-6)[0]) - RATE
    assert 0 <= first <= 4
    hits = []
    for i in range(13):
        at = round((FIRST + i * HALF) * RATE)
        # Test the actual dry source, not the sound of the drums.
        onset = abs(shoes[RATE + at : RATE + at + 780])
        assert onset.max() > 0.00002
        hits.append(
            {
                "frame": (launch + at) // 2000 + 1,
                "sample": launch + at,
                "peak_dbfs": round(float(20 * np.log10(onset.max())), 2),
            }
        )
    vine = next(t for t in pickups() if t.key == "H15")
    assert marks["藤廊"] == vine.start and vine.size == 84
    return {
        "launch_sample": launch,
        "launch_offset": first,
        "footsteps": hits,
        "bay_centres_at_edit_seconds": [
            round((vine.start + 12 * j) / FPS, 6) for j in range(7)
        ],
    }


def record():
    levels = []
    for p in (SCORE, MUSIC, EFFECTS, MIX):
        levels.append({"file": str(p), "sha256": sha(p), **metering.loudness(p)})
    assert abs(levels[0]["integrated_lufs"] - levels[1]["integrated_lufs"]) < 0.25
    assert levels[-1]["true_peak_dbtp"] < -1.6
    return {
        "fps": FPS,
        "rate": RATE,
        "levels": levels,
        "segments": [
            dict(start=t, end=t + 16, **metering.loudness(MIX, t, 16))
            for t in range(0, 96, 16)
        ],
        "timing": pcm(),
        "foley": movement(),
        "credits_sha256": sha(CREDITS),
        "note": "5 ms log-flux peaks. Nearest salient attack within 175 ms. Positive values come after the picture. This measures onsets, not chord labels, downbeats or subjective synchrony.",
    }


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == Path(__file__).resolve().parents[1]
    result = record()
    if REPORT.exists():
        assert json.loads(REPORT.read_bytes()) == result
    else:
        with REPORT.open("x") as f:
            f.write(
                json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            )
    print(
        REPORT,
        sha(REPORT),
        result["timing"]["within_a_frame"],
        result["timing"]["actions"],
    )
