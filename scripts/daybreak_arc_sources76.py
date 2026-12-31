"""Validate the actual Cycles negatives and the lossless UHD post per camera.

Same campus, three editorial clocks. Never substitute the older 96-frame D15
or 72-frame D16 for the new 84-frame H15 or 102-frame W16. D14 and D17 need
their original handles in the temporal pass, before the editorial trim.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import axis_uhd
import axis_uhd_finish
import daybreak_uhd76 as shoot
import native_pass
import produce_sky as core
import rooms_study
import span_render76
import span_study76
from daybreak_arc_contract76 import CUTS, KEYS, SIZE, layout
from daybreak_assets76 import EDIT, FLIGHT, META, MIX, MIX_SHA, PRINT
from daybreak_edit76 import FILM, FPS, SCENE, TOTAL
from daybreak_sources76 import doc, sha

PRIOR = {13: "axis", 14: "d14", 17: "d17", 18: "lake"}
RETAINED = {13: axis_uhd.POST, 18: Path("renders/xiasha76-d18-3840-post")}
FEATURE = "7ab41e93401bf1f2d1824013903334f4899daff07818f5bf0881a0658cb1ebb7"
MASTER = "bbf41081a44db55b035e9c2e1915126af1d0106639af7a625c74e9e8bb0c68cc"


def check_edit():
    sheet, record = doc(EDIT), doc(PRINT)
    assert record["sha256"] == FEATURE == sha(FILM)
    assert sheet["scene_sha256"] == record["scene_sha256"] == sha(SCENE) == shoot.PROOF
    assert sha(EDIT) == record["edl_sha256"] == shoot.LOCK
    assert sha(MIX) == sheet["mix_sha256"] == record["mix_sha256"] == MIX_SHA
    assert sha(FLIGHT) == sheet["flight_sha256"] and not doc(FLIGHT)["issues"]
    assert record["fps"] == FPS and record["frames"] == TOTAL
    assert len(sheet["shots"]) == 22
    for expected, prior in zip(layout(), sheet["shots"][12:19], strict=True):
        for k, v in expected.items():
            if k != "excerpt_1based":
                assert prior[k] == v, (k, expected)
        assert sha(Path(prior["receipt"])) == prior["receipt_sha256"]


def extent(t):
    if t not in CUTS:
        raise ValueError(t)
    if t.key in shoot.TAKES:
        return t.first, t.last
    return t.origin["first"], t.origin["last"]


def folder(t):
    if t.key in shoot.TAKES:
        return shoot.target(t.key)
    return {
        "D12": span_render76.folder(12),
        "D13": axis_uhd.RAW,
        "D14": rooms_study.BASE,
        "D17": native_pass.folder(17),
        "D18": native_pass.folder(18),
    }[t.key]


def validate_prior(t, raw, spec):
    proof = META / f"xiasha76-{PRIOR[t.number]}-uhd.json"
    prev = doc(proof)
    assert prev["range"] == list(extent(t)) and prev["samples"] == 72
    assert prev["scene_sha256"] == spec["sha256"] == MASTER
    assert prev["frames_sha256"] == sha(raw / "frames.json")
    if t.number == 13:
        assert prev["spec"] == spec
        return prev["post"][0]["receipt_sha256"]
    assert prev["source_sha256"] == sha(raw / "source.json")
    assert prev["shot"] == t.camera
    return prev["post_sha256"]


def negatives(t):
    """Checking a job must never import images from a failed or partial exposure."""
    raw = folder(t)
    assert t.key in KEYS and raw.resolve(strict=True) == core.ROOT / raw
    a, b = extent(t)
    assert a <= t.first <= t.last <= b
    print("Opening original photography", t.camera, a, b, flush=True)
    if t.key in shoot.TAKES:
        spec = shoot.recipe(t.key)
        assert spec["sha256"] == shoot.PROOF and (raw / "study.json").is_file()
        rows = shoot.verify(raw, spec, images=True, complete=True)
        shoot.study(spec, rows)
        shot = spec["shots"][0]
    else:
        if t.number == 12:
            spec = span_render76.recipe(12)
            rows = span_render76.validate(12, spec, raw, complete=True)
            span_study76.check(12, rows)
        elif t.number == 13:
            spec = axis_uhd.plan(False)
            assert spec == doc(raw / "source.json")
            axis_uhd_finish.validate(spec)
            with axis_uhd.cpu_logs(core):
                rows = core.load_records(raw, spec, True)
        elif t.number == 14:
            spec = rooms_study.recipe()
            with axis_uhd.cpu_logs(core):
                rows = rooms_study.validate(raw, spec, False)
        else:
            spec = native_pass.recipe(t.number)
            rows = native_pass.validate(t.number, spec, False)
            native_pass.check_trial(t.number, rows)
        shot = spec["shots"][t.number - 1]
        assert spec["sha256"] == MASTER
    assert sha(Path(spec["scene"])) == spec["sha256"]
    assert all(
        sha(Path("scripts") / (s + ".py")) == h for s, h in spec["scripts"].items()
    )
    assert (shot["first"], shot["last"], shot["name"], shot["light"]) == (
        a,
        b,
        t.camera,
        t.light,
    )
    assert (spec["width"], spec["height"]) == SIZE and spec["fps"] == FPS
    assert spec["shutter"] == 0.44 and spec["seed"] == 70070
    assert spec["sampling"] == "BLUE_NOISE" and spec["backend"] == "OPTIX"
    assert spec["denoise_device"] == "CPU" and spec["oidn_budget"]["maxMemoryMB"] == 300
    assert shot["samples"] == 72
    assert set(rows) == set(map(str, range(a, b + 1)))
    for key, row in rows.items():
        path = raw / f"{key}.png"
        assert row["samples"] == 72 and path.resolve(strict=True) == core.ROOT / path
    expected = validate_prior(t, raw, spec) if t.number in PRIOR else None
    batches = [
        doc(raw / "batches" / p / "status.json")
        for p in sorted({r["batch"] for r in rows.values()})
    ]
    assert all(r["exit"] == 0 for r in batches)
    return {
        "source": str(raw),
        "range": [a, b],
        "scene_sha256": spec["sha256"],
        "source_sha256": sha(raw / "source.json"),
        "frames_sha256": sha(raw / "frames.json"),
        "samples": shot["samples"],
        "batches": len(batches),
        "accepted_seconds": round(sum(r["elapsed"] for r in batches), 3),
        "historical_post_receipt_sha256": expected,
    }, rows


def check_receipt(t, receipt, rows):
    a, b = extent(t)
    info = receipt["input"]
    assert info["range"] == [a, b] and info["shot"] == t.camera
    assert (info["strength"], info["flow_width"]) == (0.59, 1280)
    assert info["code"] == [
        sha(Path(f"scripts/{key}.py")) for key in ("stabilize_light", "temporal")
    ]
    assert info["source"] == [rows[str(i)]["sha256"] for i in range(a, b + 1)]
    images = receipt["frames"]
    assert [v["frame"] for v in images] == list(range(a, b + 1))
    assert all(images[i]["sha256"] == info["source"][i] for i in (0, -1))
    assert max(x.get("max_change", 0) for x in images) <= 7
    part = images[t.first - a : t.last - a + 1]
    assert [r["frame"] for r in part] == list(range(t.first, t.last + 1))
    return hashlib.sha256(
        b"".join(bytes.fromhex(r["sha256"]) for r in part)
    ).hexdigest()


def post(t, tmp):
    import cv2 as cv
    import stabilize_light

    cv.setNumThreads(3)
    proof, rows = negatives(t)
    a, b = extent(t)
    dest = RETAINED.get(t.number, tmp / "post")
    file = dest / f"{a}-{b}.json"
    if t.number not in RETAINED:
        assert not dest.exists() and dest.parent == tmp
        if shutil.disk_usage(tmp).free < 15 * 2**30 + (b - a + 1) * 28 * 2**20:
            raise OSError("Check available scratch space for this shot")
        stabilize_light.filter_shot(folder(t), dest, a, b, tag=t.camera)
    report = doc(file)
    if t.number in RETAINED:
        assert sha(file) == proof["historical_post_receipt_sha256"], file
    # Elapsed wall time is part of the old file. Only the two retained files
    # can be checked byte for byte. For regenerated takes, bind all inputs
    # and all output pixels, and independently compare the old edge metrics.
    proof["post_content_sha256"] = hashlib.sha256(
        json.dumps(
            {k: report[k] for k in ("input", "frames")},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    proof["used_rgb_sha256"] = check_receipt(t, report, rows)
    proof["filter"] = {k: v for k, v in report["input"].items() if k != "source"}
    assert len(list(dest.glob("*.png"))) == b - a + 1
    for r in report["frames"]:
        p = dest / f"{r['frame']}.png"
        assert not p.is_symlink() and sha(p) == r["sha256"]
    if t.number in RETAINED:
        reference = doc(META / f"xiasha76-{PRIOR[t.number]}-uhd.json")
        proof["quality"] = reference["quality"]
    else:
        import compare_light
        import verify_detail

        source = folder(t)
        shot = {"name": t.camera, "first": a, "last": b}
        params = doc(source / "source.json")
        for name in ("matched", "detail"):
            (tmp / name).mkdir()
        detail = verify_detail.check(shot, source, dest, tmp / "detail", params, rows)
        matched = compare_light.measure(
            source, dest, tmp / "matched", params, shot, a, b, rows
        )
        proof["quality"] = {}
        for key, item, module in [
            ("detail", detail, verify_detail),
            ("matched", matched, compare_light),
        ]:
            assert len(item["rows"]) == b - a - 1
            proof["quality"][key] = {
                "method": module.METHOD,
                **{k: v for k, v in item["inputs"].items() if k != "receipt_sha256"},
                **item["summary"],
            }
        if t.number in PRIOR:
            old = doc(META / f"xiasha76-{PRIOR[t.number]}-uhd.json")["quality"]
            for key in ("detail", "matched"):
                assert (
                    old[key]["receipt_sha256"]
                    == proof["historical_post_receipt_sha256"]
                )
                assert all(
                    old[key][k] == v for k, v in proof["quality"][key].items()
                ), (t.key, key)
        print(
            t.key,
            "native RGB contrast",
            detail["summary"]["strong"],
            "motion",
            matched["summary"]["medians"],
            flush=True,
        )
    return dest, proof
