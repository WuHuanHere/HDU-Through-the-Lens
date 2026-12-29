"""Independent time alignment of the 76 feature and native-resolution exports.

Read every presentation frame of the feature and of each selected UHD file.
Compare to the same and adjacent timestamps at 480x270. Subtract a constant
luminance difference in each comparison to limit sensitivity to the canopy
curve. Never match or borrow frames across a cut. No raw render cache needed.
"""

import argparse
import itertools
import json
import subprocess
from pathlib import Path
from statistics import median

import axis_desk
import final76
import numpy as np
from campus_edit import FIRST, TOTAL
from produce_sky import ROOT, digest

REPORT = Path("data/metadata/xiasha76-playback.json")
SHAPE = (270, 480)


def frames(path, count):
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "scale=480:270:flags=area,format=yuv420p,extractplanes=y",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    size = SHAPE[0] * SHAPE[1]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        try:
            previous = None
            for offset in range(count):
                plane = proc.stdout.read(size)
                if len(plane) != size:
                    raise ValueError((path, "Truncated at", offset))
                if plane == previous:
                    raise ValueError((path, "Repeated frame", offset))
                previous = plane
                yield np.frombuffer(plane, np.uint8).reshape(SHAPE)
            assert not proc.stdout.read(1), ("Extra frames", path)
            assert proc.wait() == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()


def error(a, b):
    delta = np.subtract(a, b, dtype=np.float32)
    delta -= delta.mean(dtype=np.float64)
    return float(np.abs(delta).mean(dtype=np.float64))


def compare(feature, native, start):
    assert len(feature) == len(native) >= 2
    matches = []
    for i, render in enumerate(native):
        centre = error(feature[i], render)
        neighbour, at = min(
            (error(feature[j], render), start + j)
            for j in (i - 1, i + 1)
            if 0 <= j < len(feature)
        )
        matches.append((centre, neighbour, start + i, at))
    misses = [t for t in matches if t[1] <= t[0]]
    if misses:
        raise ValueError(("Inspect native alignment", len(misses), misses[:8]))
    worst = max(matches, key=lambda x: x[0])
    closest = min(matches, key=lambda x: x[1] - x[0])
    return {
        "range": [start, start + len(feature) - 1],
        "frames": len(feature),
        "median_centered_mae": round(median(t[0] for t in matches), 6),
        "maximum_centered_mae": [round(worst[0], 6), worst[2]],
        "smallest_margin": [round(closest[1] - closest[0], 6), closest[2], closest[3]],
    }


def measure(movie, selection):
    pairs = axis_desk.native_files()
    assert set(selection) <= pairs.keys()
    source = frames(movie, TOTAL)
    position = FIRST
    results = {}
    try:
        for n in sorted(selection):
            shot = axis_desk.axis_shade.SHOTS[n - 1]
            start, last = shot["first"], shot["last"]
            assert start >= position
            for _ in range(start - position):
                next(source)
            count = last - start + 1
            aligned = list(itertools.islice(source, count))
            take, receipt = pairs[n]
            proof = json.loads(receipt.read_bytes())
            assert proof["range"] == [start, last] and proof["sha256"] == digest(take)
            assert proof["decoded"] == proof["pts_checked"] == count
            match = compare(aligned, list(frames(take, count)), start)
            match["source"] = str(take)
            match["sha256"] = proof["sha256"]
            results[str(n)] = match
            print(
                f"D{n:02}",
                match["median_centered_mae"],
                match["smallest_margin"],
                flush=True,
            )
            position = last + 1
        assert sum(1 for _ in source) == FIRST + TOTAL - position
    finally:
        source.close()
    return {
        "movie": str(movie),
        "sha256": digest(movie),
        "code": digest("scripts/playback76.py"),
        "revision": "xiasha76",
        "method": "Compare 480x270 area-filtered limited-range luma. Each native frame must match its own HD frame more closely than either in-shot neighbour after subtracting a constant difference.",
        "total_decoded_hd": TOTAL,
        "total_decoded_uhd": sum(q["frames"] for q in results.values()),
        "shots": results,
    }


def receipt():
    """Validate the recorded measurements against the portable media."""
    assert not REPORT.is_symlink()
    r = json.loads(REPORT.read_bytes())
    assert r["revision"] == "xiasha76" and r["movie"] == str(final76.VIDEO)
    assert r["sha256"] == digest(final76.VIDEO)
    assert r["code"] == digest("scripts/playback76.py")
    assert r["total_decoded_hd"] == TOTAL and r["total_decoded_uhd"] == 840
    pairs = axis_desk.native_files()
    assert set(r["shots"]) == set(map(str, final76.CHOICE))
    for k, item in r["shots"].items():
        take, record = pairs[int(k)]
        info = json.loads(record.read_bytes())
        assert item["source"] == str(take)
        assert item["sha256"] == info["sha256"] == digest(take)
        a, b = item["range"]
        assert [a, b] == info["range"]
        assert b - a + 1 == item["frames"] == info["decoded"]
        margin, n, other = item["smallest_margin"]
        assert margin > 0 and a <= n <= b and a <= other <= b and abs(n - other) == 1
        peak, m = item["maximum_centered_mae"]
        assert a <= m <= b and 0 <= item["median_centered_mae"] <= peak
    return r


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python at the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group()
    action.add_argument(
        "--control",
        action="store_true",
        help="Read the existing four-shot print at D13 and D18 only",
    )
    action.add_argument("--save", action="store_true")
    opts = cli.parse_args()
    if opts.control:
        import detail_print

        assert (
            digest(detail_print.VIDEO)
            == json.loads(detail_print.REPORT.read_bytes())["sha256"]
        )
        proof = measure(detail_print.VIDEO, [13, 18])
        assert proof["total_decoded_uhd"] == 336
    else:
        record = final76.inspect()
        proof = measure(final76.VIDEO, list(final76.CHOICE))
        assert proof["sha256"] == record["sha256"] and proof["total_decoded_uhd"] == 840
        if opts.save:
            with REPORT.open("x") as f:
                json.dump(proof, f, indent=1, allow_nan=False)
                f.write("\n")
        assert proof == receipt()
    print("ALIGNED", proof["total_decoded_hd"], proof["total_decoded_uhd"], flush=True)
