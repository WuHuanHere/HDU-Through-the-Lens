"""Separate framing changes from luminance excursions in the delivered D15.

Read back the encoded video at native resolution. Use the uninterrupted
post-production frames as a reference. No image or grade is modified here.
"""

import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np
from film_tones import planes
from produce_sky import digest

ROOT = Path(__file__).resolve().parents[1]
OUT = Path("output/xiasha73-arbor")
PROOF = Path("data/metadata/xiasha73-arbor-film.json")
TARGET = Path("data/metadata/xiasha73-encoded-signal.json")
POST = Path("renders/xiasha73-arbor-post-3840")
METHOD = (
    "BT.709, native Y expanded from 16..235. Per-frame signed mean minus average of "
    "neighbour means in 12 equal tiles (3 rows, 4 columns). Centre: two tiles in "
    "middle row, sides: outer two columns. Positive indicates brighter. "
    "On independent tracks from post-production PNG luma (raw) compare the same "
    "points in the compressed film (post). Motion, partial occlusion, true changes "
    "of light, compression and tracking error can all affect these statistics. "
    "Not a flicker score for the entire field. Distinct from the raw render study."
)


def spatial(means, start):
    levels = np.asarray(means, dtype="d")
    assert levels.shape == (96, 3, 4)
    values = levels[1:-1] - (levels[:-2] + levels[2:]) * 0.5
    result = []
    for frame, d in enumerate(values, start + 1):
        result.append(
            {
                "frame": frame,
                "field": round(float(d.mean()), 6),
                "centre": round(float(d[1, 1:3].mean()), 6),
                "sides": round(float(d[:, (0, 3)].mean()), 6),
                "signed": d.round(5).tolist(),
            }
        )
    return result


def report():
    import cv2 as cv
    from compare_light import METHOD as MATCH
    from compare_light import layout, summary, triple

    cv.setNumThreads(2)
    delivery = json.loads(PROOF.read_text())
    (name,) = [n for n, info in delivery["files"].items() if info["height"] == 2160]
    movie = OUT / name
    assert digest(movie) == delivery["files"][name]["sha256"]
    png = OUT / "provenance/73-post.json"
    assert digest(png) == delivery["evidence"][png.name]
    records = json.loads(png.read_text())["frames"]
    current = delivery["summary"]["signal"]["shots"][0]
    a = current["first"]
    assert len(records) == current["last"] - a + 1 == 96
    # Keep fractional precision through the large-area mean. Match both
    # native signals at 8-bit precision using the same quantization.
    lookup = np.clip(np.rint((np.arange(256) - 16) * 255 / 219), 0, 255).astype("u1")
    xy = layout((2160, 3840))
    rec = deque(maxlen=3)
    rows, means = [], []
    for i, y in planes(movie, (3840, 2160), a, len(records)):
        r = records[i - a]
        f = POST / f"{i}.png"
        assert r["frame"] == i and digest(f) == r["sha256"]
        bgr = cv.imread(str(f), cv.IMREAD_COLOR)
        assert bgr.shape == (2160, 3840, 3)
        luma = cv.transform(bgr, np.array([[0.0722, 0.7152, 0.2126]], "f"))
        plane = np.frombuffer(y, "u1").reshape(2160, 3840)
        means.append((plane.reshape(3, 720, 4, 960).mean((1, 3)) - 16) * 255 / 219)
        rec.append((luma, cv.LUT(plane, lookup)))
        if len(rec) == 3:
            rows.append({"frame": i - 1, **triple(*rec, xy)})
    assert len(rows) == 94 and all(r["matched"] > 0 for r in rows)
    tiles = spatial(means, a)
    peak = max(tiles, key=lambda t: abs(t["field"]))
    assert peak["frame"] == current["pulse"]["frame"]
    assert abs(abs(peak["field"]) - current["pulse"]["excursion"]) < 2e-5
    return {
        "revision": "xiasha73",
        "source": {
            str(p): digest(p)
            for p in (
                movie,
                PROOF,
                png,
                Path("scripts/arbor_signal.py"),
                Path("scripts/compare_light.py"),
            )
        },
        "method": METHOD,
        "tracking": MATCH[MATCH.index("One grid") :],
        "opencv": cv.__version__,
        "peak": peak,
        "motion": summary(rows),
        "tiles": tiles,
        "rows": rows,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--save", type=Path, help="new JSON report, will not replace a file"
    )
    opts = cli.parse_args()
    if (
        not __debug__
        or Path.cwd() != ROOT
        or (opts.save and opts.save.suffix != ".json")
    ):
        raise SystemExit("Expected checked Python at the project root and a JSON path")
    proof = report()
    if opts.save:
        with opts.save.open("x") as stream:
            json.dump(proof, stream, ensure_ascii=False, indent=1, allow_nan=False)
            stream.write("\n")
    else:
        assert proof == json.loads(TARGET.read_text())
    print("ENCODED D15", proof["peak"], proof["motion"])


if __name__ == "__main__":
    main()
