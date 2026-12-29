"""Conform the exact PNG spans, including two cameras at overlapping stage times.

The Daybreak EDL is an edit of three signed sets of stage photography. Do
not flatten them to a single filename keyed by stage frame. Use shot IDs
and editorial time throughout. Edits are frame accurate with no retiming.
"""

import hashlib
import json
import sys
from pathlib import Path

import frame_edit
import wind_sources76 as wind
from daybreak_assets76 import EDIT, FLIGHT, META, MIX, MIX_SHA, POST, RAW
from daybreak_edit76 import FPS, SCENE, SHA, TOTAL, pickups, timeline
from frame_edit import sha
from wind_sources76 import doc

WIND_EDL = "87652f20f98cf0e34528ab494fda26398fc8ea189eaa99ff5ce8a94d52b5323e"
MASTER = "d70d282b63ccb219ca9d8260e1c66ccf98bad000567887797a08a61168d889ec"
SCORE = META / "xiasha76-daybreak-score.json"
COUNT = sum(t.size for t in pickups())


def save_new(path, doc_data):
    if path.exists():
        assert doc(path) == doc_data, path
    else:
        with path.open("x") as stream:
            stream.write(json.dumps(doc_data, ensure_ascii=False, indent=2) + "\n")


def previous():
    assert sha(wind.EDIT) == WIND_EDL and sha(wind.BASIS) == MASTER
    old = wind.old()
    proof = doc(wind.EDIT)
    assert proof["scene_sha256"] == SHA and proof["old_manifest_sha256"] == MASTER
    other = {r["camera"]: r for r in proof["shots"]}
    assert len(other) == 21
    for t in timeline():
        if t.key.startswith("W"):
            r = other[t.camera]
            assert r["stage"][0] <= t.first <= t.last <= r["stage"][1]
            assert r["number"] == t.number and r["weather"] == t.light
            assert Path(r["receipt"]).parent == wind.POST
            yield t, Path(r["receipt"]), r["receipt_sha256"]
        elif t.key.startswith("D"):
            yield t, *old[t.number]


def row(t, path, expected, deep):
    assert path.is_file() and not path.is_symlink() and sha(path) == expected
    receipt = doc(path)
    info, frames = receipt["input"], receipt["frames"]
    a, b = info["range"]
    assert info["shot"] == t.camera and a <= t.first <= t.last <= b
    assert path.name == f"{a}-{b}.json"
    assert [r["frame"] for r in frames] == list(range(a, b + 1))
    assert len(info["source"]) == len(frames)
    selection = frames[t.first - a : t.last - a + 1]
    assert len(selection) == t.size
    digest = hashlib.sha256()
    for r in selection:
        f = path.parent / f"{r['frame']:05d}.png"
        if deep:
            assert not f.is_symlink() and sha(f) == r["sha256"], f
        digest.update(bytes.fromhex(r["sha256"]))
    return {
        "key": t.key,
        "number": t.number,
        "camera": t.camera,
        "section": t.section,
        "weather": t.light,
        "stage": [t.first, t.last],
        "edit_1based": [t.start + 1, t.stop],
        "frames": t.size,
        "audio_samples_half_open": [t.start * 2000, t.stop * 2000],
        "shadow_gain": wind.GAINS.get(t.number),
        "receipt": str(path),
        "receipt_sha256": expected,
        "images_digest": digest.hexdigest(),
    }


def originals(deep=True):
    results = {t.key: row(t, p, h, deep) for t, p, h in previous()}
    assert (
        len(results) == 16
        and sum(r["frames"] for r in results.values()) == TOTAL - COUNT == 1729
    )
    return results


def sources(full):
    import daybreak_capture76 as capture

    recipe = doc(RAW / "source.json")
    assert recipe == capture.profile(False, recipe["denoise_device"])
    return capture.validate(RAW, recipe, full)


def check_shot(t, records, processed):
    info = processed["input"]
    assert info["shot"] == t.camera and info["range"] == [t.first, t.last]
    assert info["source"] == [
        records[str(i)]["sha256"] for i in range(t.first, t.last + 1)
    ]
    assert info["flow_width"] == 1280 and info["strength"] == 0.59
    assert all(processed["frames"][k]["sha256"] == info["source"][k] for k in (0, -1))


def run_post(only):
    import cv2 as cv
    import stabilize_light

    cv.setNumThreads(3)
    selected = {t.key: t for t in pickups()}
    assert set(only) <= selected.keys()
    records = sources(False)
    for key in only or selected:
        t = selected[key]
        assert all(str(j) in records for j in range(t.first, t.last + 1))
        data = stabilize_light.filter_shot(
            RAW, POST, t.first, t.last, strength=0.59, limit=1280, tag=t.camera
        )
        check_shot(t, records, data)


def decision_list():
    proof = doc(FLIGHT)
    assert proof["scene_sha256"] == sha(SCENE) and proof["base_sha256"] == SHA
    assert not proof["issues"] and proof["checks"]["camera"] == TOTAL
    assert sha(MIX) == MIX_SHA and any(
        level["sha256"] == MIX_SHA for level in doc(SCORE)["levels"]
    )
    results = originals()
    records = sources(True)
    assert len(records) == COUNT == 575
    for t in pickups():
        path = POST / f"{t.first}-{t.last}.json"
        check_shot(t, records, doc(path))
        results[t.key] = row(t, path, sha(path), True)
    shots = [results[t.key] for t in timeline()]
    assert len(shots) == len(results) == 22
    assert [
        i for r in shots for i in range(r["edit_1based"][0], r["edit_1based"][1] + 1)
    ] == list(range(1, TOTAL + 1))
    assert [r["key"] for r in shots if r["shadow_gain"]] == ["W06", "D08", "H15"]
    report = {
        "revision": "xiasha76-daybreak-b",
        "scene_sha256": proof["scene_sha256"],
        "base_sha256": SHA,
        "flight_sha256": sha(FLIGHT),
        "fps": FPS,
        "frames": TOTAL,
        "new_frames": COUNT,
        "reused_frames": TOTAL - COUNT,
        "source_sha256": sha(RAW / "source.json"),
        "renders_sha256": sha(RAW / "frames.json"),
        "old_manifest_sha256": MASTER,
        "wind_manifest_sha256": WIND_EDL,
        "score_record_sha256": sha(SCORE),
        "mix_sha256": MIX_SHA,
        "shots": shots,
    }
    save_new(EDIT, report)
    return report


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == frame_edit.ROOT
    command, *args = sys.argv[1:]
    if command == "original":
        print("VERIFIED", len(originals()), "shots", TOTAL - COUNT, "frames")
    elif command == "post":
        run_post(args)
    elif command == "edl":
        decision_list()
        print("DAYBREAK", TOTAL, "frames", sha(EDIT))
    else:
        raise ValueError(command)
