"""Check the delivered D13 excerpt at the pillar, rather than grading the cut.

An edge entering the picture can change its overall average while the central
subject stays still. Compare 12 native tiles with a second measurement that
tracks visible patches in the same 960 x 540 viewing window at either size.
Uses the music-bearing MP4 alone. No source frames, caches or GPU needed.
"""

import argparse
import json
from pathlib import Path
from statistics import median

import axis_clips
import film_tones
import numpy as np
from axis_uhd import END, LENGTH, META, START
from produce_sky import digest

SPANS = {
    "all": (START + 1, END - 1),
    "pool": (START + 1, 57216),
    "gate": (57217, 57248),
    "garden": (57249, 57299),
    "snow": (57300, END - 1),
}
METHOD = (
    "Native Y, BT.709 video range expanded to 0..255. Signed difference "
    "against the two adjacent means in three rows by four columns. Centre "
    "uses the two middle cells of the middle row. Sides use both outer columns. "
    "Flow is re-estimated per file on the area-reduced 960x540 picture, "
    "using temporal.compare. Comparisons exclude occlusions and failed matches. "
    "The gate interval is an inspection window, not a season or a cut."
)


def spatial(a, b, c):
    delta = b - (a + c) * 0.5
    assert delta.shape == (3, 4)
    return {
        "field": round(float(delta.mean()), 5),
        "centre": round(float(delta[1, 1:3].mean()), 5),
        "sides": round(float(delta[:, [0, 3]].mean()), 5),
    }


def summarize(rows):
    assert len(rows) == LENGTH - 2
    assert [row["frame"] for row in rows] == list(range(START + 1, END))
    stats = {}
    for label, (a, b) in SPANS.items():
        items = [v for v in rows if a <= v["frame"] <= b]
        valid = [v for v in items if v["p95"] is not None]
        assert valid
        stats[label] = {
            "first": a,
            "last": b,
            "valid": len(valid),
            "medians": {
                name: round(median(v[name] for v in valid), 6)
                for name in ("coverage", "p95", "hot", "signed")
            },
            "largest_pulse": max(items, key=lambda v: abs(v["field"])),
            "largest_tracked_p95": max(valid, key=lambda v: v["p95"]),
        }
    return stats


def measure(movie, size):
    import cv2 as cv
    from temporal import compare, grid, pair

    cv.setNumThreads(1)
    w, h = size
    assert (w, h) in ((1920, 1080), (3840, 2160))
    rows = []
    left = centre = flow = old = current = xy = None
    lut = np.rint(np.clip((np.arange(256) - 16) * (255 / 219), 0, 255)).astype("u1")
    for f, packet in film_tones.planes(movie, size, START, LENGTH):
        y = np.frombuffer(packet, "u1").reshape(h, w)
        tiles = y.reshape(3, h // 3, 4, w // 4).mean(axis=(1, 3))
        new = (tiles - 16) * (255 / 219)
        right = lut[cv.resize(y, (960, 540), interpolation=cv.INTER_AREA)]
        if xy is None:
            xy = grid(right)
        nxt = None if centre is None else pair(centre, right)
        if left is not None:
            rows.append(
                {
                    "frame": f - 1,
                    **spatial(old, current, new),
                    **compare(left, centre, right, flow, nxt, xy),
                }
            )
        left, centre, flow = centre, right, nxt
        old, current = current, new
    return rows, cv.__version__


def report(width):
    if width == 1920:
        path = axis_clips.OUT / axis_clips.CASES["seasons"][2]
        doc = axis_clips.inspect(path, "seasons")
    else:
        from axis_uhd_finish import CLIP, inspect

        path, doc = CLIP, inspect()
    assert doc["width"] == width and doc["range"] == [START, END]
    assert doc["decoded"] == doc["pts_checked"] == LENGTH
    rows, version = measure(path, (width, doc["height"]))
    return {
        "revision": doc["revision"],
        "width": width,
        "scene_sha256": doc["scene_sha256"],
        "video_sha256": doc["sha256"],
        "method": METHOD,
        "opencv": version,
        "numpy": np.__version__,
        "code": {
            f: digest(Path("scripts") / (f + ".py"))
            for f in ("axis_pulse", "temporal", "film_tones")
        },
        "summary": summarize(rows),
        "rows": rows,
    }


def check(width, clip):
    """Read-only verification with the standard Python environment."""
    path = META / f"xiasha76-pulse-{width}.json"
    data = json.loads(path.read_bytes())
    assert data["width"] == clip["width"] == width
    assert data["video_sha256"] == clip["sha256"]
    assert data["scene_sha256"] == clip["scene_sha256"]
    assert data["method"] == METHOD and data["summary"] == summarize(data["rows"])
    for name, sig in data["code"].items():
        assert digest(Path("scripts") / (name + ".py")) == sig
    return path


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("width", type=int, choices=(1920, 3840))
    cli.add_argument("--save", type=Path, help="write a new record, never overwrite")
    opts = cli.parse_args()
    result = report(opts.width)
    if opts.save:
        with opts.save.open("x") as dst:
            json.dump(result, dst, indent=1, allow_nan=False)
            dst.write("\n")
    else:
        expected = META / f"xiasha76-pulse-{opts.width}.json"
        assert result == json.loads(expected.read_bytes())
    for name, entry in result["summary"].items():
        print(name, entry["medians"], entry["largest_pulse"], flush=True)
