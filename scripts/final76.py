"""Versioned six-shot finish of 76. Leave the four-shot print intact.

Use the very same splice, measurements and VSE checks as the approved print.
The earlier modules are frozen in the production receipts. Load private module
instances with different destination paths, so the normal import, its defaults,
the source footage, tests and all signed original scripts are unaffected.
"""

import argparse
import fcntl
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
META = Path("data/metadata")
VIDEO = Path("output/xiasha76-axis/campus-master.mp4")
REPORT = META / "xiasha76-master-print.json"
PROOF = META / "xiasha76-master-delta.json"
EDIT = Path("scenes/xiasha76-cut-master.blend")
EDITOR = META / "xiasha76-master-editor.json"
FRAMES = Path("scenes/xiasha76-cut-master-frames.blend")
TIMELINE = META / "xiasha76-master-frames.json"
WORK = Path("scratch/xiasha76-master")
CHOICE = {
    5: "quarter",
    13: "quarter",
    14: "tent",
    15: "quarter",
    17: "quarter",
    18: "quarter",
}
EXTRA = (5, 17)
LABEL = "　".join(f"D{i:02}" for i in CHOICE)
TOOLS = ("detail_print", "print_edit", "frame_edit")


def sha(path):
    path = Path(path)
    if path.is_symlink() or path.resolve(strict=True) != ROOT / path:
        raise ValueError(path)
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def module(name):
    """Configure only storage addresses, never a check, model or quality setting."""
    if name not in TOOLS:
        raise ValueError(name)
    source = ROOT / "scripts" / (name + ".py")
    assert not source.is_symlink()
    spec = importlib.util.spec_from_file_location("master76_" + name, source)
    lib = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lib)
    if name == "detail_print":
        lib.VIDEO, lib.REPORT, lib.WORK = VIDEO, REPORT, WORK
    elif name == "print_edit":
        lib.BLEND, lib.MOVIE, lib.MEDIA = EDIT, VIDEO, REPORT
        lib.RECEIPT, lib.PROOFS = EDITOR, WORK / "movie-samples"
    else:
        lib.BLEND, lib.DETAIL, lib.REPORT = FRAMES, REPORT, TIMELINE
        lib.PROOFS = WORK / "frame-samples"
    return lib


def destination():
    d = WORK / "-".join(f"d{n}-{kernel}" for n, kernel in CHOICE.items())
    return d / VIDEO.name, d / REPORT.name, d / "verified.json"


def quality(result):
    """Reject an extra take if smoother images came at the expense of outlines.

    LK points chosen on each cut in turn, evaluated at those same positions in
    both versions. Bias and strong-edge ratios are in the 8-bit luma domain.
    The image and the compressed result must both be considered.
    """
    assert result["triples"] > 0
    for track in ("original", "trial"):
        flow = result["lk"][track]
        assert flow["valid"] >= 0.95 * result["triples"]
        assert flow["new"]["p95"] < flow["old"]["p95"]
    assert result["contrast"]["strong"]["pooled"] >= 0.97
    assert result["bias"]["largest"] < 2.5
    assert result["bias"]["pulse"] < 1


def comparison(movie, receipt):
    import axis_shade
    import detail_print
    import splice_detail
    from campus_edit import FIRST, TOTAL

    prior = detail_print.inspect()
    lib = module("detail_print")
    current = lib.inspect(movie, receipt)
    assert current["shots"].keys() == set(map(str, CHOICE))
    assert prior["shots"].keys() == set(map(str, CHOICE.keys() - set(EXTRA)))
    assert all(
        current[key] == prior[key]
        for key in (
            "parent_sha256",
            "scene_sha256",
            "score_sha256",
            "credits_sha256",
            "audio",
            "fps",
            "width",
            "height",
            "decoded",
            "duration_s",
            "no_graphics",
            "scripts",
        )
    )
    for n, kernel in CHOICE.items():
        row = current["shots"][str(n)]
        assert row["kernel"] == kernel
        if n in EXTRA:
            quality(row["png"]["summary"])
            quality(row["encoded"])
        else:
            assert row == prior["shots"][str(n)]
    audio = axis_shade.packets(movie, "a")
    assert audio == axis_shade.packets(detail_print.VIDEO, "a")
    original = axis_shade.packets(detail_print.VIDEO, "v")
    finish = axis_shade.packets(movie, "v")
    assert len(original) == len(finish) == TOTAL
    changed = {
        f for a, dur, k in splice_detail.cuts(EXTRA) if k for f in range(a, a + dur)
    }
    assert len(changed) == 336
    for n, (old, new) in enumerate(zip(original, finish, strict=True), FIRST):
        if n in changed:
            assert old["data_hash"] != new["data_hash"]
            assert old["pts"] == new["pts"] == (n - FIRST) * 1000
            assert old["duration"] == new["duration"] == 1000
        else:
            assert old == new, n
    return {
        "revision": "xiasha76",
        "extra": list(EXTRA),
        "video": str(VIDEO),
        "sha256": sha(movie),
        "previous": str(detail_print.VIDEO),
        "previous_sha256": prior["sha256"],
        "comparison": "Compare packets with the four-shot print. Only D05 and D17 may change.",
        "scene_sha256": current["scene_sha256"],
        "changed": len(changed),
        "unchanged_video": TOTAL - len(changed),
        "unchanged_audio": len(audio),
        "receipt_sha256": sha(receipt),
        "driver_sha256": sha("scripts/final76.py"),
    }


def inspect():
    assert comparison(VIDEO, REPORT) == json.loads(PROOF.read_bytes())
    return json.loads(REPORT.read_bytes())


def finish(action):
    lib = module("detail_print")
    if action == "check":
        print("VERIFIED", VIDEO, inspect()["sha256"])
        return
    if action in ("build", "verify"):
        lib.run(action, CHOICE)
        if action == "verify":
            movie, receipt, _ = destination()
            print("FOUR-SHOT COMPARISON", comparison(movie, receipt))
        return
    assert action == "keep"
    movie, receipt, seal = destination()
    assert movie.parent.resolve() == ROOT / movie.parent
    with (WORK / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert json.loads(seal.read_bytes()) == {
            "report": sha(receipt),
            "video": sha(movie),
        }
        delta = comparison(movie, receipt)
        assert all(
            not p.exists() and not p.is_symlink() for p in (VIDEO, REPORT, PROOF)
        )
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            stage = Path(tmp).resolve().relative_to(ROOT)
            for path in (movie, receipt):
                outgoing = stage / path.name
                shutil.copyfile(path, outgoing)
                assert sha(path) == sha(outgoing)
            (stage / PROOF.name).write_text(json.dumps(delta, indent=1) + "\n")
            for p in (VIDEO, REPORT, PROOF):
                p.hardlink_to(stage / p.name)
    print("PUBLISHED", VIDEO, inspect()["sha256"])


def editor_notes(source, frames):
    """Name this cut at the start of the text while retaining credits and cuts."""
    heading, separator, body = source.partition("\n")
    assert separator and heading.startswith("逐光　/　HDU Through the Lens")
    title = "终剪 · 无损图序列" if frames else "终剪 · 影片"
    source_note = (
        "星号表示六段重新取样的镜头。第 3 轨的两条树荫效果可以分别关闭。"
        if frames
        else "源影片为 campus-master.mp4。逐帧包中的 xiasha76-cut-master-frames.blend 可独立调整树荫效果。"
    )
    return (
        f"逐光　/　HDU Through the Lens　/　{title}\n"
        f"六镜取自原生 4K 渲染，剪辑尺寸为 1920 × 1080。\n{LABEL}\n"
        f"{source_note}\n\n" + body
    )


def design(kind, action, gallery):
    """Use a new file, saved media addresses and a different output prefix."""
    import bpy
    import cutting_room as room

    frames = kind == "frames"
    lib = module("frame_edit" if frames else "print_edit")
    if gallery and (gallery.exists() or gallery.is_symlink()):
        raise FileExistsError(gallery)
    if frames:
        rows, meta, _ = lib.inputs(action == "create")
        assert meta["shots"] == list(CHOICE)
    else:
        data = lib.media()
        assert sorted(map(int, data["shots"])) == list(CHOICE)
        room.SHOTS[:] = list(lib.axis_edit.edit())
    if action == "create":
        assert gallery is None
        for path in (lib.BLEND, TIMELINE if frames else EDITOR):
            if path.exists() or path.is_symlink():
                raise FileExistsError(path)

        @bpy.app.handlers.persistent
        def title(*_):
            scene = bpy.context.scene
            scene.name = "逐光 · 终剪" + (" · 无损图序列" if frames else " · 影片")
            scene["hdu_finish"] = LABEL
            scene.render.filepath = "//../output/xiasha76-master-" + kind + "-"
            note = bpy.data.texts["00 · 剪辑说明与署名"]
            text = editor_notes(note.as_string(), frames)
            note.clear()
            note.write(text)
            scene.sequence_editor.channels[2].name = (
                "终剪 · 原图" if frames else "终剪 · 影片"
            )

        bpy.app.handlers.save_pre.append(title)
        try:
            if frames:
                lib.create(bpy.context.scene, rows, meta)
            else:
                room.create("xiasha76", ROOT / EDIT, data, 1920, False)
        finally:
            bpy.app.handlers.save_pre.remove(title)
    else:
        assert action == "inspect"
        scene = bpy.context.scene
        assert scene["hdu_finish"] == LABEL
        note = bpy.data.texts["00 · 剪辑说明与署名"].as_string()
        assert LABEL in note and "终剪" in note.splitlines()[0]
        assert scene.sequence_editor.channels[2].name.startswith("终剪")
        assert scene.render.filepath == "//../output/xiasha76-master-" + kind + "-"
        if frames:
            lib.inspect(scene, rows, meta, gallery)
        else:
            room.inspect(scene, "xiasha76", ROOT / EDIT, data, 1920, False, gallery)


def review(kind, action, gallery=None):
    assert kind in ("movie", "frames") and action in ("verify", "check")
    if kind == "movie":
        lib = module("print_edit")
        if action == "verify":
            lib.verify(gallery or lib.PROOFS)
        return lib.check()
    lib = module("frame_edit")
    if action == "verify":
        rows, meta, _ = lib.inputs(True)
        lib.verify(rows, meta, gallery or lib.PROOFS)
    items = lib.check()
    record = json.loads(TIMELINE.read_bytes())
    assert record["shots"] == list(CHOICE) and record["changed"] == 840
    return items


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python from the project root")
    inside = "bpy" in sys.modules
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "kind", choices=("movie", "frames") if inside else ("print", "movie", "frames")
    )
    parser.add_argument(
        "action",
        choices=("create", "inspect")
        if inside
        else ("build", "verify", "keep", "check"),
    )
    parser.add_argument("--gallery", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if inside else None)
    if args.kind == "print":
        assert not args.gallery
        finish(args.action)
    elif inside:
        design(args.kind, args.action, args.gallery)
    else:
        review(args.kind, args.action, args.gallery)
        print("VERIFIED", args.kind, args.action)
