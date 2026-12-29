"""Resolve a complete Cycles shot to HD in isolation, then compare it to the cut.

Run with the post (OpenCV) environment, from the project root. Never read
encoded frames as input. Both the pilot and this test use one centred kernel
for the entire take. Both versions use the same temporal operation at HD.
No camera, grain, tone curve or timing changes. The output is a study until
verified and deliberately included in an independent print.
"""

import argparse
import fcntl
import json
import os
from collections import deque
from pathlib import Path
from statistics import median

import axis_shade
import axis_uhd
import axis_uhd_finish
import compare_light
import cv2 as cv
import native_compare
import native_pass
import numpy as np
import rooms_detail as detail
import rooms_study as study
import stabilize_light
import temporal
import verify_detail
from axis_uhd import doc
from produce_sky import ROOT, digest, save

ROOT_OUT = Path("renders/xiasha76-resolve-1920")
SHOTS = tuple(sorted((13, 14, *native_pass.CENTRES)))
METHOD = (
    "Compare original and supersampled HD post PNGs. Adjacent same-cut triples only. "
    "Symmetric test: compute bidirectional Lucas-Kanade tracks on each version in turn, "
    "then measure both versions at identical positions on those tracks. Medians of "
    "95th percentiles of absolute 9x9 mean luma excursion in levels, 0 to 255. "
    "Independent DIS flows at 640x360, 5x5 luma. Valid pixels change with each "
    "measurement. Paired Sobel RMS ratios use masks on the original post image. "
    "Slight brightness changes and occlusion errors may contribute to the scores. "
    "None of these statistics determines perceptual fidelity by itself."
)


def paths(shot, kernel):
    if shot not in SHOTS or kernel not in detail.FILTERS:
        raise ValueError((shot, kernel))
    root = ROOT_OUT / f"d{shot}-{kernel}"
    if root.resolve() != ROOT / root:
        raise ValueError("Expected a local, separate work directory")
    return root


def sources(shot):
    original = axis_shade.feature()
    item = axis_shade.SHOTS[shot - 1]
    start, stop = item["first"], item["last"]
    post = detail.HD / f"{start}-{stop}.json"
    assert original["post"][shot - 1]["receipt_sha256"] == digest(post)
    old = doc(post)
    assert old["input"]["shot"] == item["name"]
    assert old["input"]["range"] == [start, stop]
    assert old["input"]["code"] == [
        digest(Path(p.__file__)) for p in (stabilize_light, temporal)
    ]
    assert old["input"]["strength"] == 0.59 and old["input"]["flow_width"] == 1280
    if shot == 14:
        folder = study.BASE
        proof = doc(detail.REPORT)
        assert proof == doc(native_pass.report(14))
        assert proof["recipe_sha256"] == digest(folder / "source.json")
        for script, hash_ in proof["scripts"].items():
            assert digest(f"scripts/{script}.py") == hash_
        data = detail.sources(False)
        assert proof["frames"] == {str(n): data[n] for n in study.PILOT}
    elif shot == 13:
        folder = axis_uhd.RAW
        proof = axis_uhd_finish.inspect()
        assert proof["frames_sha256"] == digest(folder / "frames.json")
        assert proof["spec"] == doc(folder / "source.json")
        assert proof["range"] == [start, stop]
    elif shot in native_pass.CENTRES:
        folder = native_pass.folder(shot)
        samples = native_compare.sources(shot, False)
        proof = doc(native_pass.report(shot))
        assert proof["frames"] == {
            str(n): samples[n] for n in native_pass.pilot_frames(shot)
        }
    else:
        raise ValueError(shot)
    spec = doc(folder / "source.json")
    rows = doc(folder / "frames.json")
    assert spec["sha256"] == original["scene_sha256"]
    assert (spec["width"], spec["height"], spec["fps"]) == (3840, 2160, 24)
    assert set(rows) == set(map(str, range(start, stop + 1)))
    assert all(r["samples"] == 72 for r in rows.values())
    frames = {}
    for n, r in zip(range(start, stop + 1), old["frames"], strict=True):
        assert n == r["frame"]
        frames[n] = {"post": r["sha256"], "native": rows[str(n)]["sha256"]}
    return folder, item, frames


def freeze(path, record):
    if path.exists():
        if path.is_symlink() or doc(path) != record:
            raise ValueError(f"Mixed inputs or changed script at {path}")
    else:
        save(path, record)


def resolve(base, folder, item, inputs, kernel):
    start, stop = item["first"], item["last"]
    assert list(inputs) == list(range(start, stop + 1))
    raw, graded = base / "direct", base / "post"
    assert not raw.is_symlink() and not graded.is_symlink()
    raw.mkdir(exist_ok=True)
    stamp = base / "resolve.json"
    freeze(
        stamp,
        {
            "shot": item["name"],
            "range": [start, stop],
            "kernel": kernel,
            "inputs": {str(i): r for i, r in inputs.items()},
            "source": str(folder),
            "code": digest(detail.__file__),
            "versions": [cv.__version__, np.__version__],
        },
    )
    for n, src in zip(
        range(start, stop + 1),
        detail.read_frames(folder, inputs, "native", start, stop),
        strict=True,
    ):
        out = raw / f"{n}.png"
        picture = detail.reduce_frame(src, kernel)
        assert picture.shape == (1080, 1920, 3)
        if out.exists():
            if out.is_symlink() or not np.array_equal(
                cv.imread(str(out), cv.IMREAD_UNCHANGED), picture
            ):
                raise ValueError(f"Refusing to overwrite {out}")
        else:
            # Stage each frame locally. A lost process cannot publish a partial PNG.
            tmp = raw / f".{n}-{os.getpid()}.png"
            if not cv.imwrite(str(tmp), picture, [cv.IMWRITE_PNG_COMPRESSION, 1]):
                raise OSError(tmp)
            tmp.rename(out)
    report = stabilize_light.filter_shot(raw, graded, start, stop, tag=item["name"])
    assert len(report["frames"]) == stop - start + 1
    assert max(r.get("max_change", 0) for r in report["frames"]) <= 7
    assert report["frames"][0]["sha256"] == report["input"]["source"][0]
    assert report["frames"][-1]["sha256"] == report["input"]["source"][-1]
    return report


def measurements(stream, start, stop):
    """Operate on one chronological window. Never concatenate across a cut."""
    triples = []
    contrasts = []
    luma = []
    recent = deque(maxlen=3)
    grid = None
    for i, (a, b) in zip(range(start, stop + 1), stream, strict=True):
        assert a.shape == b.shape == (1080, 1920, 3) and a.dtype == b.dtype == np.uint8
        contrasts.append({"frame": i, **verify_detail.measure(a, b)})
        old, new = temporal.luma(a), temporal.luma(b)
        luma.append(float(new.mean() - old.mean()))
        recent.append((old, new))
        if grid is None:
            grid = compare_light.layout(old.shape)
        if len(recent) != 3:
            continue
        f = compare_light.triple(*recent, grid)
        r = compare_light.triple(*((y, x) for x, y in recent), grid)
        triples.append(
            {
                "frame": i - 1,
                "original": f,
                "trial": r,
                "dis": [detail.motion(t) for t in zip(*recent, strict=True)],
            }
        )
        if (i - start) % 24 == 0:
            print("TRACKED", i - 1, flush=True)
    if len(triples) != stop - start - 1 or not triples:
        raise ValueError("no complete sequence")
    return triples, contrasts, luma


def summary(triples, contrasts, luma):
    tracks = {}
    for key, old, new in (("original", "raw", "post"), ("trial", "post", "raw")):
        series = compare_light.summary([r[key] for r in triples])
        tracks[key] = {
            "valid": series["valid_triples"],
            "matched": series["matched"],
            "old": series["medians"][old],
            "new": series["medians"][new],
        }
    flows = {}
    for index, kind in enumerate(("old", "new")):
        valid = [r["dis"][index] for r in triples if r["dis"][index]["p95"] is not None]
        flows[kind] = {
            "valid": len(valid),
            **{
                k: round(median(row[k] for row in valid), 6)
                for k in ("coverage", "p95", "hot")
            },
        }
    # Summaries explicitly exclude cut endpoints for Sobel, and retain them for luma.
    return {
        "triples": len(triples),
        "lk": tracks,
        "dis": flows,
        "contrast": verify_detail.report(contrasts[1:-1]),
        "bias": {
            "mean": round(float(np.mean(luma)), 6),
            "largest": round(float(np.max(np.abs(luma))), 6),
            "pulse": round(float(np.max(np.abs(np.diff(luma, n=2)))) / 2, 6),
        },
    }


def evaluate(base, item, inputs, post):
    a, b = item["first"], item["last"]
    for i, row in zip(range(a, b + 1), post["frames"], strict=True):
        assert i == row["frame"]
        inputs[i]["trial"] = row["sha256"]
    stream = zip(
        detail.read_frames(detail.HD, inputs, "post", a, b),
        detail.read_frames(base / "post", inputs, "trial", a, b),
        strict=True,
    )
    result = measurements(stream, a, b)
    stats = summary(*result)
    freeze(
        base / "rows.json",
        {"triples": result[0], "contrasts": result[1], "luma": result[2]},
    )
    record = {
        "shot": item["name"],
        "range": [a, b],
        "method": METHOD,
        "checks": {
            k: digest(base / k)
            for k in ("resolve.json", f"post/{a}-{b}.json", "rows.json")
        },
        "code": {
            name: digest(f"scripts/{name}.py")
            for name in (
                "resolve_shot",
                "rooms_detail",
                "native_compare",
                "native_pass",
                "temporal",
                "compare_light",
                "stabilize_light",
                "verify_detail",
            )
        },
        "summary": stats,
    }
    freeze(base / "quality.json", record)
    print(json.dumps(stats, ensure_ascii=False), flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("shot", type=int, choices=SHOTS)
    cli.add_argument("kernel", choices=detail.FILTERS)
    opts = cli.parse_args()
    if not __debug__ or ROOT != Path.cwd():
        raise SystemExit("Keep Python assertions enabled and use the project root")
    cv.setNumThreads(3)
    base = paths(opts.shot, opts.kernel)
    base.mkdir(parents=True, exist_ok=True)
    with (base / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        folder, item, inputs = sources(opts.shot)
        graded = resolve(base, folder, item, inputs, opts.kernel)
        evaluate(base, item, inputs, graded)


if __name__ == "__main__":
    main()
