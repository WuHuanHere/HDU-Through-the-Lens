"""Build an edit decision list from the signed PNG receipts, never the old movie."""

import hashlib
import json
import sys
from pathlib import Path

import frame_edit
from wind_edit76 import FPS, FRESH, SHA, TOTAL, source_time, timeline

# Keep the two original curves. W06 adds a gentle lift confined to Y codes 17–54.
GAINS = {**frame_edit.GAIN, 6: 0.64}
META = Path("data/metadata")
POST = Path("renders/xiasha76-wind-post-1920")
NEW = Path("renders/xiasha76-wind-1920")
EDIT = META / "xiasha76-wind-edl.json"
MASTER = META / "xiasha76-master-print.json"
BASIS = META / "xiasha76-master-frames.json"
RELEASE = "4d133455d430361fda796d9aa477983ebbaa4dfdcdcdeb3de2ba3767ab06d9b9"


def doc(path):
    return json.loads(path.read_bytes())


def old():
    original = doc(BASIS)
    assert original["film_sha256"] == RELEASE
    assert original["scene_sha256"] == SHA
    for path, h in original["receipts"].items():
        assert frame_edit.sha(path) == h
    rows = frame_edit.selection(doc(frame_edit.BASE), doc(MASTER))
    assert len(rows) == 21 and original["changed"] == 840
    return {n: (file, expected) for n, _, _, file, expected in rows}


def row(t, receipt, h, deep=False):
    assert receipt == receipt.parent / (
        f"{t.first}-{t.last}.json"
        if t.number in FRESH
        else f"{t.origin['first']}-{t.origin['last']}.json"
    )
    assert frame_edit.sha(receipt) == h
    report = doc(receipt)
    info = report["input"]
    assert (
        info["shot"] == t.camera
        and info["range"][0] <= t.first <= t.last <= info["range"][1]
    )
    frames = report["frames"]
    assert [r["frame"] for r in frames] == list(
        range(info["range"][0], info["range"][1] + 1)
    )
    filtered = [r for r in frames if t.first <= r["frame"] <= t.last]
    assert len(filtered) == t.size
    hashes = hashlib.sha256()
    for rec in filtered:
        rel = receipt.parent / (str(rec["frame"]) + ".png")
        if deep:
            assert frame_edit.sha(rel) == rec["sha256"], rel
        hashes.update(bytes.fromhex(rec["sha256"]))
    return {
        "number": t.number,
        "camera": t.camera,
        "section": t.origin["section"],
        "weather": t.origin["weather"],
        "stage": [t.first, t.last],
        "frames": t.size,
        "edit_1based": [t.start + 1, t.stop],
        "audio_samples_half_open": [2000 * t.start, 2000 * t.stop],
        "source_clock_midpoint": round(source_time(t, (t.first + t.last) / 2), 5),
        "receipt": str(receipt),
        "receipt_sha256": h,
        "images_digest": hashes.hexdigest(),
        "shadow_gain": GAINS.get(t.number),
    }


def inputs(deep=False, exclude_new=False):
    supporting = old()
    records = []
    for t in timeline():
        if t.number in FRESH:
            if exclude_new:
                continue
            p = POST / f"{t.first}-{t.last}.json"
            h = frame_edit.sha(p)
        else:
            p, h = supporting[t.number]
        records.append(row(t, p, h, deep))
    return records


def run_post(numbers):
    import cv2 as cv
    import stabilize_light
    import wind_capture76 as capture

    cv.setNumThreads(3)
    spec = doc(NEW / "source.json")
    assert spec == capture.profile(False, spec["denoise_device"])
    frames = capture.validate(NEW, spec, False)
    for n in numbers:
        assert n in FRESH
        t = timeline()[n - 1]
        assert all(str(f) in frames for f in range(t.first, t.last + 1))
        data = stabilize_light.filter_shot(
            NEW, POST, t.first, t.last, strength=0.59, limit=1280, tag=t.camera
        )
        assert data["input"]["source"] == [
            frames[str(f)]["sha256"] for f in range(t.first, t.last + 1)
        ]
        assert all(
            data["frames"][i]["sha256"] == data["input"]["source"][i] for i in (0, -1)
        )


def decision_list():
    proof = doc(META / "xiasha76-wind-flight.json")
    assert proof["base_sha256"] == SHA and not proof["issues"]
    raw = doc(NEW / "source.json")
    frames = doc(NEW / "frames.json")
    assert (
        raw["sha256"] == proof["scene_sha256"]
        and raw["width"] == 1920
        and raw["fps"] == FPS
    )
    assert len(frames) == 486 and raw["samples"] == 72
    result = inputs(True)
    for pos in result:
        if pos["number"] not in FRESH:
            continue
        a, b = pos["stage"]
        params = doc(Path(pos["receipt"]))["input"]
        assert (
            params["range"] == [a, b]
            and params["strength"] == 0.59
            and params["flow_width"] == 1280
        )
        assert params["source"] == [frames[str(i)]["sha256"] for i in range(a, b + 1)]
    assert sum(s["frames"] for s in result) == TOTAL
    assert [
        i for s in result for i in range(s["edit_1based"][0], s["edit_1based"][1] + 1)
    ] == list(range(1, TOTAL + 1))
    info = {
        "revision": "xiasha76-wind",
        "base_sha256": SHA,
        "scene_sha256": proof["scene_sha256"],
        "fps": FPS,
        "frames": TOTAL,
        "new_frames": 486,
        "reused_frames": 1818,
        "source_sha256": frame_edit.sha(NEW / "source.json"),
        "renders_sha256": frame_edit.sha(NEW / "frames.json"),
        "old_manifest_sha256": frame_edit.sha(BASIS),
        "score_record_sha256": frame_edit.sha(META / "xiasha76-wind-score.json"),
        "shots": result,
    }
    if EDIT.exists():
        assert doc(EDIT) == info
    else:
        with EDIT.open("x") as f:
            f.write(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    return info


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == frame_edit.ROOT
    task, *args = sys.argv[1:]
    if task == "original":
        rows = inputs(True, True)
        assert len(rows) == 17 and sum(s["frames"] for s in rows) == 1818
        print("VERIFIED 17 ORIGINAL SHOTS, 1818 lossless frames")
    elif task == "post":
        run_post([int(i) for i in args] or list(FRESH))
    elif task == "edl":
        decision_list()
        print("WIND 2304 frames", frame_edit.sha(EDIT))
    else:
        raise ValueError(task)
