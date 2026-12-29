"""Read back a rehearsal and compare it to the independent explore track and mix.

Run after preview_cut.py and the location export. No GPU, Blender or decoder
cache needed. Durations come from presentation timestamps, including cuts.
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from campus_edit import FIRST, FPS, LAST, edit
from preview_cut import CODE, plan, video_check
from produce_sky import ROOT, digest

MIX = Path("audio/through-sky/master.wav")
RATE = 48000
SAMPLES = RATE // FPS


def read(path):
    return json.loads(path.read_text())


def pcm(file):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "1",
            "-i",
            str(file),
            "-map",
            "0:a:0",
            "-c:a",
            "pcm_f32le",
            "-f",
            "f32le",
            "-",
        ]
    )
    return np.frombuffer(raw, "<f4").reshape(-1, 2)


def music(file, first, last):
    """Compare decoded samples with the same offset in the stereo programme."""
    if not FIRST <= first <= last <= LAST:
        raise ValueError("unknown edit range")
    master = pcm(MIX)
    assert len(master) == (LAST - FIRST + 1) * SAMPLES
    reference = master[(first - FIRST) * SAMPLES : (last + 1 - FIRST) * SAMPLES]
    actual = pcm(file)
    pad = len(actual) - len(reference)
    # AAC stores packets of 1024 samples. Container duration is checked separately.
    if not 0 <= pad < 1024 or not np.isfinite(actual).all():
        raise ValueError(("decoded length or non-finite audio", pad))
    checks = []
    n = 2 * RATE
    for start in range(0, len(reference), n):
        ref = reference[start : start + n].astype("f8")
        measured = actual[start : min(len(reference), start + n)].astype("f8")
        power = np.sum(ref * ref)
        if power < len(ref) * 1e-10:
            if np.max(np.abs(ref - measured)) > 0.01:
                raise ValueError("non-silent programme start or end")
            continue
        level = np.sum(measured * measured)
        if level == 0:
            raise ValueError("silent rehearsal")
        checks.append(float(np.sum(ref * measured) / math.sqrt(power * level)))
    if checks and min(checks) < 0.96:
        raise ValueError(("rehearsal differs from programme", min(checks)))
    return {
        "sample_count": len(reference),
        "padding": pad,
        "min_zero_lag": round(min(checks), 7) if checks else None,
    }


def track(rows, reference):
    if len(reference) != LAST - FIRST + 1:
        raise ValueError("missing explore track")
    shots = tuple(edit())
    position = yaw = 0
    unique = set()
    for f, name, axis, image in rows:
        shot = next(s for s in shots if s["first"] <= f <= s["last"])
        frame, x, y, z, heading, _ = reference[f - FIRST]
        if frame != f or name != shot["name"] or len(axis) != 16 or len(image) != 64:
            raise ValueError((f, name))
        if not all(math.isfinite(t) for t in axis):
            raise ValueError(("invalid camera", f))
        if not math.isclose(math.hypot(*axis[3:6]), 1, abs_tol=2e-6):
            raise ValueError(("invalid viewing direction", f))
        bearing = math.degrees(math.atan2(axis[3], axis[4]))
        delta = abs((heading - bearing + 180) % 360 - 180)
        error = math.dist(axis[:3], (x, y, z))
        if not (delta < 0.005 and error < 0.001):
            raise ValueError((f, "track mismatch", delta, error))
        position = max(position, error)
        yaw = max(yaw, delta)
        unique.add(name)
    return {
        "shots": len(unique),
        "max_error_m": round(position, 8),
        "max_heading_deg": round(yaw, 8),
    }


def check(folder):
    folder = folder.resolve(strict=True)
    if folder.parent != ROOT / "scratch":
        raise ValueError("expected the PRIVATE LAYOUT directory under scratch")
    proof = read(folder / "receipt.json")
    for key, file in (("source", "source.json"), ("timing", "view.json")):
        assert digest(folder / file) == proof[key]
    meta = read(folder / "source.json")
    view = read(folder / "view.json")
    version = view["revision"]
    rows = view["frames"]
    numbers = [r[0] for r in rows]
    sheet = "frames" not in proof["output"]
    if sheet:
        assert numbers == plan(version, FIRST, LAST, numbers)
    else:
        assert numbers == plan(version, numbers[0], numbers[-1], None)
    assert view["fps"] == FPS and view["height"] * 16 == view["width"] * 9
    assert meta["blend"] == f"scenes/{version}.blend"
    assert digest(meta["blend"]) == meta["scene_sha256"]
    assert digest(MIX) == meta["mix_sha256"]
    assert meta["code"] == {file: digest(Path("scripts") / file) for file in CODE}
    path = Path("data/metadata") / (version + "-positions.json")
    other = read(path)
    assert other["revision"] == version + "-explore" and other["fps"] == FPS
    assert (
        digest(Path("scenes") / (version + "-explore.blend")) == other["scene_sha256"]
    )
    result = {
        "revision": version,
        "scene_sha256": meta["scene_sha256"],
        "positions_sha256": digest(path),
        "receipt_sha256": digest(folder / "receipt.json"),
        "frame_count": len(numbers),
        "first": numbers[0],
        "last": numbers[-1],
        "width": view["width"],
        "samples": view["camera_samples"],
        "seconds": proof["seconds"],
        **track(rows, other["flight"]),
    }
    if sheet:
        assert {str(i): digest(folder / f"{i}.png") for i in numbers} == proof["output"]
    else:
        movie = folder / "layout.mp4"
        assert video_check(movie, view["width"], len(numbers)) == proof["output"]
        result["music"] = music(movie, numbers[0], numbers[-1])
        result["video_sha256"] = digest(movie)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folders", type=Path, nargs="+")
    args = p.parse_args()
    if not __debug__ or Path.cwd() != ROOT:
        sys.exit("run at the project root with Python checks enabled")
    print(json.dumps([check(folder) for folder in args.folders], indent=2))
