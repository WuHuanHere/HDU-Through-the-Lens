"""Optional timeline for the selected, full-length 76 detail print.

Blender: create, or reopen with inspect. External Python: verify the new
readback and write a receipt, or check the receipt without a local gallery.
Keep both original cut files unchanged. No additional rendering of the campus.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import axis_edit
from campus_edit import FIRST, LAST, TOTAL

V = "xiasha76"
BLEND = Path("scenes/xiasha76-cut-detail.blend")
MOVIE = Path("output/xiasha76-axis/campus-detail.mp4")
MEDIA = Path("data/metadata/xiasha76-detail-print.json")
RECEIPT = Path("data/metadata/xiasha76-detail-editor.json")
PROOFS = Path("scratch/xiasha76-validation/vse-detail")
NOTE = "Compare every VSE head, middle and tail to the same and adjacent decoded movie frames at RGB 480x270. No motion interpolation."


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sample_ids():
    return [
        i
        for shot in axis_edit.edit()
        for i in (shot["first"], (shot["first"] + shot["last"]) // 2, shot["last"])
    ]


def media():
    data = json.loads(MEDIA.read_bytes())
    assert data["revision"] == V and data["video"] == str(MOVIE)
    assert data["sha256"] == sha(MOVIE) and not MOVIE.is_symlink()
    assert data["decoded"] == data["pts_checked"] == TOTAL and data["no_graphics"]
    assert data["score_sha256"] == sha("audio/through-sky/master.wav")
    # FFprobe receipts may preserve the exact rational frame-rate spelling.
    # Accept both the integer form used by older receipts and the equivalent
    # ``24/1`` form emitted by the detail-print probe.
    fps = data["fps"]
    assert (data["width"], data["height"], fps) == (1920, 1080, 24) or (
        data["width"], data["height"], fps
    ) == (1920, 1080, "24/1")
    return data


def blender(action, folder):
    import bpy
    import cutting_room as room

    room.SHOTS[:] = list(axis_edit.edit())
    data = media()
    target = ROOT / BLEND
    keys = sorted(int(k) for k in data["shots"])
    label = "　".join(f"D{n:02d}" for n in keys)
    if action == "create":
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)

        # cutting_room opens the Video Editing factory template before saving.
        # Keep this in-memory hook across that single reset and remove it below.
        @bpy.app.handlers.persistent
        def note(*_):
            s = bpy.context.scene
            s["hdu_print"] = "campus-detail"
            s.name = "逐光 · 校内穿越 · 精细版"
            s.sequence_editor.channels[2].name = "逐光 · 精细版"
            t = bpy.data.texts["00 · 剪辑说明与署名"]
            t.write("\n精细版 · 以树荫版为底，" + label + " 由原生 4K 重新取样。\n")
            t.write(
                "这份时间线读取精细版 MP4。另存后即可增删片段和添加字幕。需要从无损原图调色时，可打开逐帧包中的 xiasha76-cut-detail-frames.blend。\n"
            )

        bpy.app.handlers.save_pre.append(note)
        try:
            room.create(V, target, data, 1920, False)
        finally:
            bpy.app.handlers.save_pre.remove(note)
        assert bpy.context.scene["hdu_print"] == "campus-detail"
    else:
        s = bpy.context.scene
        assert (
            s["hdu_print"] == "campus-detail"
            and label in bpy.data.texts["00 · 剪辑说明与署名"].as_string()
        )
        assert s.sequence_editor.channels[2].name == "逐光 · 精细版"
        if folder and (folder.exists() or folder.is_symlink()):
            raise FileExistsError(folder)
        room.inspect(s, V, target, data, 1920, False, folder)


def align(path, folder, files):
    """FFmpeg and Blender decode independently. Measure the nearest neighbour margin."""
    import inspect_edit
    import numpy as np

    points = sample_ids()
    assert len(set(points)) == 63 and set(map(int, files)) == set(points)
    wanted = {j for i in points for j in range(max(i - 1, FIRST), min(i + 1, LAST) + 1)}
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-v",
        "error",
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
        "scale=480:270:flags=area:in_color_matrix=bt709:in_range=limited:out_range=full,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    total = 480 * 270 * 3
    rows = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            decoded = {}
            for f in range(FIRST, LAST + 1):
                raw = proc.stdout.read(total)
                if len(raw) != total:
                    raise ValueError(f"short decode {f}")
                if f in wanted:
                    decoded[f] = np.frombuffer(raw, "u1").reshape(270, 480, 3)
                for i in (f - 1, f) if f == LAST else (f - 1,):
                    if i not in points:
                        continue
                    image = folder / f"{i}.png"
                    inspect_edit.native(image, (1920, 1080))
                    ref = inspect_edit.sample(image, files[str(i)])
                    distances = {
                        k: inspect_edit.difference(ref, decoded[k])
                        for k in range(max(i - 1, FIRST), min(i + 1, LAST) + 1)
                    }
                    error = distances.pop(i)
                    second = min(distances.values())
                    if not error < min(5.0, second):
                        raise ValueError(("out of sync", i, error, distances))
                    rows.append({"frame": i, "mae": error, "nearest_other": second})
                decoded.pop(f - 2, None)
            assert not proc.stdout.read(1) and proc.wait() == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
    assert [r["frame"] for r in rows] == points
    return rows


def metadata():
    data = media()
    return {
        "revision": V,
        "method": "movie",
        "note": NOTE,
        "readback_size": [1920, 1080],
        "frames": TOTAL,
        "strips": 22,
        "markers": 22,
        "blend_sha256": sha(BLEND),
        "source_sha256": data["sha256"],
        "scene_sha256": data["scene_sha256"],
        "score_sha256": data["score_sha256"],
        "scripts": {
            p: sha(f"scripts/{p}.py")
            for p in ("cutting_room", "print_edit", "inspect_edit", "axis_edit")
        },
    }


def verify(folder):
    readback = folder / "readback.json"
    report = json.loads(readback.read_bytes())
    files = report.pop("gallery")
    meta = metadata()
    assert report == {k: v for k, v in meta.items() if k not in ("scripts", "note")}
    rows = align(MOVIE, folder, files)
    data = {**meta, "readback_sha256": sha(readback), "samples": rows}
    if RECEIPT.exists():
        assert data == json.loads(RECEIPT.read_bytes())
    else:
        with RECEIPT.open("x") as f:
            json.dump(data, f, indent=1, allow_nan=False)
            f.write("\n")
    return check()


def check():
    data = json.loads(RECEIPT.read_bytes())
    assert not RECEIPT.is_symlink() and not BLEND.is_symlink()
    for k, value in metadata().items():
        assert data[k] == value, k
    rows = data["samples"]
    assert [x["frame"] for x in rows] == sample_ids()
    assert all(0 <= x["mae"] < min(5.0, x["nearest_other"]) for x in rows)
    print(
        "VERIFIED TIMELINE",
        BLEND,
        len(rows),
        "MAE",
        round(mean(x["mae"] for x in rows), 6),
        flush=True,
    )
    return data


if __name__ == "__main__":
    if Path.cwd() != ROOT or not __debug__:
        raise SystemExit("Use the project root and keep assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    inside = "bpy" in sys.modules
    parser.add_argument(
        "action", choices=("create", "inspect") if inside else ("verify", "check")
    )
    parser.add_argument("--gallery", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if inside else None)
    if inside:
        blender(args.action, args.gallery)
    elif args.action == "verify":
        verify(args.gallery or PROOFS)
    else:
        check()
