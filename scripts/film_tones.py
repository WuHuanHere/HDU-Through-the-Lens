"""Trace deep shadows and highlights on every decoded, unscaled 8-bit Y plane.

Patch tests locate detail worth inspecting. They deliberately do not classify
a dark night sky, an unlit ceiling, or a white road marking as rendering bugs.
This module never changes a movie, a pixel, or the renderer.
"""

import subprocess
from statistics import median

import numpy as np
from PIL import Image

METHOD = (
    "BT.709 8-bit video range, full precision (Y-16)*255/219, no clipping. "
    "Full native frame histograms for level, under 6 and above 249. "
    "A 32 by 18 grid of cells with 15 by 15 centre samples each locates flat "
    "areas for visual review. Cells whose 23rd and 203rd ranked samples differ "
    "by <=5 stored Y codes, and with the latter below 24 expanded levels or "
    "the former above 231 expanded levels, are counted as flat dark or light. "
    "Patch counts are screening indicators, not lost detail estimates. "
    "A pulse is the absolute deviation of frame mean from its two adjacent "
    "means in the same shot. Motion, weather and changing geometry can contribute."
)


def planes(movie, wh, first, count):
    w, h = wh
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-xerror",
        "-threads",
        "4",
        "-i",
        str(movie),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "extractplanes=y",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            for i in range(first, first + count):
                raw = proc.stdout.read(w * h)
                if len(raw) != w * h:
                    raise ValueError(("Truncated Y plane", i, len(raw)))
                yield i, raw
            if proc.stdout.read(1) or proc.wait():
                raise ValueError("Unexpected movie duration or decode error")
        finally:
            if proc.poll() is None:
                proc.terminate()


def inspect(raw, wh, frame):
    w, h = wh
    assert len(raw) == w * h and w % 480 == h % 270 == 0
    hist = Image.frombytes("L", wh, raw).histogram()
    assert sum(hist) == w * h
    avg = sum(n * i for i, n in enumerate(hist)) / (w * h)
    sx, sy = w // 480, h // 270
    pixels = np.frombuffer(raw, "u1").reshape(h, w)
    sample = pixels[sy // 2 :: sy, sx // 2 :: sx]
    cells = sample.reshape(18, 15, 32, 15).transpose(0, 2, 1, 3).reshape(18 * 32, 225)
    cells.partition((22, 202), axis=-1)
    lo, hi = cells[:, 22], cells[:, 202]
    assert (lo <= hi).all()
    flat = hi - lo <= 5
    shade = flat & (hi <= 36)
    sun = flat & (lo >= 215)
    return {
        "frame": frame,
        "mean": round((avg - 16) * 255 / 219, 5),
        "below_6_pct": round(100 * sum(hist[:22]) / (w * h), 5),
        "above_249_pct": round(100 * sum(hist[230:]) / (w * h), 5),
        "dark_cells": int(np.count_nonzero(shade)),
        "bright_cells": int(np.count_nonzero(sun)),
    }


def summary(rows, shots):
    assert len(rows) == shots[-1]["last"] + 1 - shots[0]["first"]
    first = shots[0]["first"]
    assert all(r["frame"] == first + i for i, r in enumerate(rows))
    table = []
    for s in shots:
        part = rows[s["first"] - first : s["last"] + 1 - first]
        assert part[0]["frame"] == s["first"] and part[-1]["frame"] == s["last"]
        assert len(part) > 2
        pulse = [
            {
                "frame": b["frame"],
                "excursion": round(abs(b["mean"] - (a["mean"] + c["mean"]) / 2), 5),
            }
            for a, b, c in zip(part, part[1:], part[2:])
        ]
        entry = {
            "name": s["name"],
            "first": s["first"],
            "last": s["last"],
            "pulse": max(pulse, key=lambda p: p["excursion"]),
        }
        for key in ("below_6_pct", "above_249_pct", "dark_cells", "bright_cells"):
            peak = max(part, key=lambda r: r[key])
            entry[key] = {
                "median": round(median(r[key] for r in part), 5),
                "max": peak[key],
                "frame": peak["frame"],
            }
        table.append(entry)
    return {"method": METHOD, "frames": len(rows), "shots": table, "sequence": rows}
