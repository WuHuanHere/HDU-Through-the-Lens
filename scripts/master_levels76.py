"""Read every unscaled Y plane of the two 76 prints, including the canopy.

This check is portable. It reads only the delivered movies and their reports
and does not need raw frame caches, OpenCV or a Blender installation.
"""

import argparse
import json
from pathlib import Path

import axis_shade
import film_tones
import final76
from campus_edit import FIRST, TOTAL
from produce_sky import ROOT, digest

SHAPE = (1920, 1080)
OUTPUT = final76.META / "xiasha76-master-levels.json"
BASE = final76.META / "xiasha76-signal.json"
DARK = "below_6_pct"
LIGHT = "above_249_pct"


def comparisons(rows, shots, original):
    """Use both the old peak position and the new peak, even if it moves."""
    decoded = film_tones.summary(rows, shots)
    assert original["method"] == decoded["method"]
    assert original["frames"] == decoded["frames"]
    old = original["sequence"]
    assert film_tones.summary(old, shots) == original
    result = []
    first = shots[0]["first"]
    for a, b in zip(original["shots"], decoded["shots"], strict=True):
        assert a["name"] == b["name"]
        frames = []
        for key in (DARK, LIGHT):
            for f in sorted({a[key]["frame"], b[key]["frame"]}):
                i = f - first
                assert old[i]["frame"] == rows[i]["frame"] == f
                frames.append(
                    {
                        "measure": key,
                        "frame": f,
                        "original": old[i][key],
                        "master": rows[i][key],
                    }
                )
        result.append({"master": b, "extrema": frames})
    return result


def measure():
    reference = json.loads(BASE.read_bytes())
    finish = json.loads(final76.REPORT.read_bytes())
    movies = (axis_shade.ORIGINAL, final76.VIDEO)
    assert reference["sha256"] == digest(movies[0])
    assert finish["sha256"] == digest(movies[1])
    assert finish["no_graphics"] and finish["decoded"] == TOTAL
    changed = set(final76.CHOICE) | set(axis_shade.GAINS)
    affected = {
        f
        for n, shot in enumerate(axis_shade.SHOTS, 1)
        if n in changed
        for f in range(shot["first"], shot["last"] + 1)
    }
    assert len(affected) == 936
    data = []
    different = 0
    stream = [film_tones.planes(path, SHAPE, FIRST, TOTAL) for path in movies]
    for (f, raw), (g, now) in zip(*stream, strict=True):
        assert f == g == FIRST + len(data)
        if raw != now:
            assert f in affected, ("changed outside declared shots", f)
            different += 1
        assert reference["levels"]["sequence"][len(data)] == film_tones.inspect(
            raw, SHAPE, f
        )
        data.append(film_tones.inspect(now, SHAPE, f))
    assert len(data) == TOTAL
    shots = comparisons(data, axis_shade.SHOTS, reference["levels"])
    for n in axis_shade.GAINS:
        peak = reference["levels"]["shots"][n - 1][DARK]
        assert shots[n - 1]["master"][DARK]["max"] < peak["max"]
    return {
        "revision": "xiasha76",
        "files": {str(path): digest(path) for path in (*movies, BASE, final76.REPORT)},
        "method": film_tones.METHOD,
        "planes_each": len(data),
        "changed_y_planes": different,
        "unaltered_outside_changes": TOTAL - len(affected),
        "affected_shots": sorted(changed),
        "analysis": {
            p.name: digest(p) for p in (Path(__file__), Path(film_tones.__file__))
        },
        "shots": shots,
    }


if __name__ == "__main__":
    if Path.cwd() != ROOT or not __debug__:
        raise SystemExit("Run with assertions enabled in the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", action="store_true")
    options = cli.parse_args()
    if options.save and OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    report = measure()
    if options.save:
        with OUTPUT.open("x", encoding="utf8") as out:
            json.dump(report, out, ensure_ascii=False, allow_nan=False, indent=1)
            out.write("\n")
    assert json.loads(OUTPUT.read_bytes()) == report
    for n in (8, 11, 12, 13, 15, 17, 20, 21):
        item = report["shots"][n - 1]["master"]
        print(item["name"], item[DARK], item[LIGHT])
    print("MATCHING READBACK", report["planes_each"], report["changed_y_planes"])
