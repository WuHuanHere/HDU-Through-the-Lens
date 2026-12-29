"""Compare the encoded Rec.709 luma directly against the RGB PNGs feeding x264.

Reading the stored Y plane avoids bias from 8-bit RGB conversion in some
decoders. No rescaling, no grading. Use the full-size master and its source.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from campus_edit import FIRST, LAUNCH, TOTAL, edit, samples
from film_tones import inspect, planes
from film_tones import summary as tones_summary
from PIL import Image
from produce_sky import digest, save


def percent(data, flag):
    return round(100 * np.count_nonzero(flag) / data.size, 5)


def describe(y):
    return {
        "mean": round(float(y.mean(dtype=np.float64)), 4),
        "p01_05_50_95_99": np.percentile(y, [1, 5, 50, 95, 99]).round(4).tolist(),
        "below_6_pct": percent(y, y < 6),
        "above_249_pct": percent(y, y > 249),
    }


def compare(movie, source, wh, indices, records):
    w, h = wh
    observations = []
    plan = list(edit())
    tones = []
    selected = set(indices)
    assert len(selected) == len(indices)
    for i, raw in planes(movie, wh, FIRST, TOTAL):
        whole = inspect(raw, wh, i)
        tones.append(whole)
        if i not in selected:
            continue
        shot = next(s for s in plan if s["first"] <= i <= s["last"])
        path = source / f"{i:05d}.png"
        assert records[i] == digest(path), path
        y = np.frombuffer(raw, "u1").reshape(h, w).astype("f")
        y -= 16
        y *= 255 / 219
        with Image.open(path) as p:
            assert p.size == (w, h) and p.mode == "RGB"
            pixels = np.asarray(p)
            original = pixels[:, :, 0] * np.float32(0.2126)
            original += pixels[:, :, 1] * np.float32(0.7152)
            original += pixels[:, :, 2] * np.float32(0.0722)
        error = y - original
        bias = float(error.mean(dtype=np.float64))
        mae = float(np.abs(error).mean(dtype=np.float64))
        row = {
            "frame": i,
            "shot": shot["name"],
            "bias": round(bias, 5),
            "mae": round(mae, 5),
            "reference": describe(original),
            "native_Y": describe(y),
        }
        print(
            i,
            shot["name"],
            row["bias"],
            row["mae"],
            row["native_Y"]["below_6_pct"],
            flush=True,
        )
        observations.append(row)
        del error, original, y, pixels
        assert abs(row["native_Y"]["mean"] - whole["mean"]) < 0.0001
        for key in ("below_6_pct", "above_249_pct"):
            assert row["native_Y"][key] == whole[key]
    assert [r["frame"] for r in observations] == sorted(selected)
    return observations, tones_summary(tones, plan)


def run(v, width):
    meta = Path("data/metadata")
    info = json.loads((meta / f"film-{v}-{width}.json").read_text())
    assert info["width"] == width == info["original_width"] and info["no_graphics"]
    movie = Path(info["video"])
    assert digest(movie) == info["sha256"]
    source = Path(info["post_source"])
    records = {}
    for shot, entry in zip(edit(), info["post"], strict=True):
        a, b = shot["first"], shot["last"]
        receipt = source / f"{a}-{b}.json"
        assert digest(receipt) == entry["receipt_sha256"]
        data = json.loads(receipt.read_text())
        records.update({q["frame"]: q["sha256"] for q in data["frames"]})
    indices = sorted(
        set(samples())
        | {
            56747,
            56782,
            56791,
            56905,
            56916,
            56969,
            57178,
            57220,
            57274,
            57338,
            57428,
            57430,
            57436,
            57489,
            LAUNCH,
            57708,
            57718,
            57727,
            57894,
        }
    )
    rows, levels = compare(movie, source, (width, info["height"]), indices, records)
    summary = {
        "revision": v,
        "film": str(movie),
        "sha256": info["sha256"],
        "count": len(rows),
        "method": "Native H.264 Y plane (Y-16)*255/219 compared directly to input RGB PNG, luma weights 0.2126,0.7152,0.0722. All values in 8-bit levels. No RGB decoder, resizing or clipping. Three frames per cut plus selected shadows, daylight, race, water and snow.",
        "mean_bias": round(float(np.mean([s["bias"] for s in rows])), 6),
        "max_abs_bias": max(abs(s["bias"]) for s in rows),
        "max_mae": max(s["mae"] for s in rows),
        "observations": rows,
        "levels": levels,
    }
    print({k: q for k, q in summary.items() if k not in ("observations", "levels")})
    assert summary["max_abs_bias"] < 1 and summary["max_mae"] < 4
    print("Native Y checked across", levels["frames"], "frames")
    save(meta / f"{v}-signal.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("width", type=int)
    args = parser.parse_args()
    run(args.revision, args.width)
