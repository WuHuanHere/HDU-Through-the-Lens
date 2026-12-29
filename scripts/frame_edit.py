"""Assemble the precision print from its pre-encode RGB frames in Blender.

Start from a verified original PNG timeline and save to a *new* .blend.
Channel 2 references the selected sources directly. Channel 3 contains two
native, editable, one-input effects. No data or executable code is embedded
other than the original packed soundtrack, editable nodes and readme.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import axis_edit
import shadow_track
from campus_edit import FIRST, LAUNCH, TOTAL
from sky_credits import credit_text

ORIGINAL = Path("scenes/xiasha76-cut-frames.blend")
BLEND = ORIGINAL.with_name("xiasha76-cut-detail-frames.blend")
BASE = Path("data/metadata/film-xiasha76-1920.json")
EDITOR = BASE.with_name("xiasha76-editor.json")
SHADE = BASE.with_name("xiasha76-shade.json")
DETAIL = BASE.with_name("xiasha76-detail-print.json")
REPORT = BASE.with_name("xiasha76-detail-frames.json")
PROOFS = Path("scratch/xiasha76-validation/vse-detail-frames")
GAIN = {8: 1.18, 15: 0.51}
SHOTS = list(axis_edit.edit())
TOOLS = ("cutting_room", "shadow_track", "frame_edit", "axis_edit", "sky_credits")
NOTE = (
    "21 full cuts from the 1080p RGB sources used before H.264 encoding. "
    "Continuous BT.709 shadow taper on D08 and D15 in the VSE, evaluated in "
    "sRGB display space. Release used rounded 8-bit TV codes instead. "
    "Inspect at least head, middle and tail per shot. Compare those two "
    "effects again with the FX channel muted, requiring exact original RGB."
)


def sha(path):
    p = Path(path)
    if p.is_absolute() or p.is_symlink() or not p.is_file() or p.resolve() != ROOT / p:
        raise ValueError(p)
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def selection(base, detail):
    """Only complete, contiguous shot receipts. Cache addresses are constrained."""
    assert base["post_source"] == "renders/xiasha76-post-1920"
    assert detail["shots"] and set(detail["shots"]) <= {
        "5",
        "13",
        "14",
        "15",
        "17",
        "18",
    }
    rows, count = [], 0
    for n, (item, old) in enumerate(zip(SHOTS, base["post"], strict=True), 1):
        a, b = item["first"], item["last"]
        assert item["name"] == old["name"] and old["frames"] == b - a + 1
        filename = f"{a}-{b}.json"
        if str(n) in detail["shots"]:
            new = detail["shots"][str(n)]
            assert new["frames"] == [a, b] and new["shot"] == old["name"]
            assert new["fixed_shadow_gain"] == GAIN.get(n)
            kernel = new["kernel"]
            assert kernel in ("quarter", "tent", "area", "lanczos")
            folder = f"renders/xiasha76-resolve-1920/d{n}-{kernel}/post"
            assert new["post"] == folder
            stamp = new["png"]["checks"]["post/" + filename]
            count += b - a + 1
        else:
            folder, stamp = base["post_source"], old["receipt_sha256"]
        rows.append((n, a, b, Path(folder) / filename, stamp))
    assert count == detail["packets"]["changed"]
    assert [i for _, a, b, _, _ in rows for i in range(a, b + 1)] == list(
        range(FIRST, FIRST + TOTAL)
    )
    return rows


def anchors(rows):
    regular, controls = {}, {}
    for n, a, b, path, _ in rows:
        for frame in (a, (a + b) // 2, b):
            regular[frame] = (n, path.parent)
        if n in GAIN:
            for frame in (a, (a + b) // 2, b, {8: 56816, 15: 57437}[n]):
                assert a <= frame <= b
                controls[frame] = regular[frame] = (n, path.parent)
    return regular, controls


def inputs(deep):
    base, edit, shade, detail = (
        read(BASE),
        read(EDITOR)["frames"],
        read(SHADE),
        read(DETAIL),
    )
    assert sha(ORIGINAL) == edit["blend_sha256"]
    assert base["scene_sha256"] == edit["scene_sha256"] == detail["scene_sha256"]
    assert (
        detail["parent_sha256"] == shade["sha256"]
        and shade["original_sha256"] == base["sha256"]
    )
    assert (
        sha("audio/through-sky/master.wav")
        == base["score_sha256"]
        == detail["score_sha256"]
    )
    assert detail["scripts"]["axis_shade"] == shade["recipe"]
    assert {int(n): x["gain"] for n, x in shade["levels"].items()} == GAIN
    assert detail["no_graphics"] and detail["decoded"] == detail["pts_checked"] == TOTAL
    rows = selection(base, detail)
    assert all(x["old_darkest"] in anchors(rows)[1] for x in shade["levels"].values())
    extra = []
    for n, a, b, path, stamp in rows:
        assert sha(path) == stamp
        receipt = read(path)
        assert receipt["input"]["range"] == [a, b]
        assert receipt["input"]["shot"] == SHOTS[n - 1]["name"]
        switched = str(n) in detail["shots"]
        if switched:
            extra.append(path)
        for i, row in zip(range(a, b + 1), receipt["frames"], strict=True):
            png = path.with_name(f"{i}.png")
            assert row["frame"] == i and png.is_file() and not png.is_symlink()
            if deep:
                assert sha(png) == row["sha256"], png
            if switched:
                extra.append(png)
    meta = {
        "revision": "xiasha76",
        "source_sha256": hashlib.sha256(
            b"".join(bytes.fromhex(row[-1]) for row in rows)
        ).hexdigest(),
        "code": {name: sha(f"scripts/{name}.py") for name in TOOLS},
        "scene_sha256": base["scene_sha256"],
        "audio_sha256": base["score_sha256"],
        "film_sha256": detail["sha256"],
        "original_timeline_sha256": edit["blend_sha256"],
        "receipts": {str(p): sha(p) for p in (BASE, EDITOR, SHADE, DETAIL)},
        "shots": sorted(map(int, detail["shots"])),
        "changed": detail["packets"]["changed"],
        "gains": {str(i): v for i, v in GAIN.items()},
        "method": NOTE,
    }
    return rows, meta, extra


def create(scene, rows, meta):
    import bpy
    import cutting_room as room

    if BLEND.exists() or BLEND.is_symlink() or REPORT.exists():
        raise FileExistsError(BLEND)
    room.SHOTS[:] = SHOTS
    room.inspect(scene, "xiasha76", ROOT / ORIGINAL, read(BASE), 1920, True, None)
    scene.name = "逐光 · 精细版 · 无损剪辑"
    scene["sky_method"] = "detail-frames"
    scene["sky_source_sha256"] = meta["source_sha256"]
    scene.render.dither_intensity = 0
    scene.render.compositor_device = "CPU"
    scene.render.compositor_precision = "FULL"
    scene.render.filepath = "//../output/xiasha76-detail-edit-"
    seq = scene.sequence_editor
    for i, name in enumerate(
        ("无损画面 · 21 镜", "树荫 · 可关闭", "字幕 · 留空", "图形 · 留空"), 2
    ):
        seq.channels[i].name = name
    notes = bpy.data.texts["00 · 剪辑说明与署名"]
    notes.clear()
    notes.write(
        "逐光　/　HDU Through the Lens　/　精细版无损剪辑\n"
        "24 fps · 96 秒 · 120 BPM。剪辑帧号加 56000 得三维场景帧号。按 Home 显示整片。\n"
        "第 1 轨为内嵌立体声 WAV。第 2 轨为剪辑前的 RGB 原图，带星号的镜头使用原生 4K 缩回的高清画面。\n"
        "第 3 轨仅调整第 8 和 15 镜深处的树荫。关闭本轨可还原两段原图。单独关闭一条效果可只保留另一条。\n"
        "调整节点组中标绿的「树荫强度」，设为零可回到原光比。视频版在压制时计算整数亮度，逐帧版保留连续曲线。\n"
        "第 4、5 轨留给标题和图形。先另存副本再剪辑。保留 renders 的相对目录，导出时另选文件名。\n\n"
        + credit_text()
        + "\n"
    )
    for n, a, b, path, _ in rows:
        prefix = f"D{n:02}"
        (strip,) = [
            s for s in seq.strips if s.channel == 2 and s.name.startswith(prefix)
        ]
        assert strip.type == "IMAGE"
        if n in meta["shots"]:
            strip.directory = (
                room.relative(ROOT / path.parent, (ROOT / BLEND).parent) + "/"
            )
            strip.name = prefix + "  ★ " + SHOTS[n - 1]["section"]
            strip.color_tag = "COLOR_03"
        if n in GAIN:
            shadow_track.grade(
                seq, strip, prefix + (" · 林荫" if n == 8 else " · 藤廊"), GAIN[n]
            )
        notes.write(f"{a - FIRST + 1:04}–{b - FIRST + 1:04}　{a}–{b}　{strip.name}\n")
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(ROOT / BLEND), compress=True, relative_remap=False
    )
    print("SAVED", BLEND, sha(BLEND), flush=True)


def inspect(scene, rows, meta, gallery):
    import bpy

    assert Path(bpy.data.filepath).resolve() == ROOT / BLEND
    assert (
        scene["sky_method"] == "detail-frames" and scene["revision"] == meta["revision"]
    )
    assert scene["sky_source_sha256"] == meta["source_sha256"]
    assert scene["sky_scene_sha256"] == meta["scene_sha256"]
    assert scene.frame_start == 1 and scene.frame_end == TOTAL
    render, seq = scene.render, scene.sequence_editor
    assert (render.resolution_x, render.resolution_y, render.resolution_percentage) == (
        1920,
        1080,
        100,
    )
    assert (render.fps, render.fps_base) == (24, 1) and render.dither_intensity == 0
    assert render.use_sequencer and not render.use_compositing and not render.use_stamp
    assert (
        not render.use_overwrite
        and render.compositor_device == "CPU"
        and render.compositor_precision == "FULL"
    )
    assert (
        scene.view_settings.view_transform == "Standard"
        and scene.sequencer_colorspace_settings.name == "sRGB"
    )
    assert not any(t.use_module for t in bpy.data.texts)
    assert credit_text() in bpy.data.texts["00 · 剪辑说明与署名"].as_string()
    assert len(seq.strips) == 24 and not any(s.mute for s in seq.strips)
    assert not any(seq.channels[i].mute for i in range(1, 4))
    assert sorted(m.frame for m in scene.timeline_markers) == sorted(
        [a - FIRST + 1 for _, a, _, _, _ in rows] + [LAUNCH - FIRST + 1]
    )
    (mix,) = [s for s in seq.strips if s.channel == 1]
    assert mix.type == "SOUND" and mix.volume == 1 and mix.content_start == 1
    assert mix.duration == TOTAL and not mix.left_handle_offset
    assert (
        hashlib.sha256(mix.sound.packed_file.data).hexdigest() == meta["audio_sha256"]
    )
    for n, a, b, path, _ in rows:
        (strip,) = [
            s for s in seq.strips if s.channel == 2 and s.name.startswith(f"D{n:02}")
        ]
        assert strip.type == "IMAGE" and strip.blend_type == "REPLACE"
        assert strip.content_start == a - FIRST + 1 and strip.duration == b - a + 1
        assert strip.left_handle_offset == strip.right_handle_offset == 0
        assert strip.colorspace_settings.name == "sRGB" and strip.directory.startswith(
            "//"
        )
        assert Path(bpy.path.abspath(strip.directory)).resolve() == ROOT / path.parent
        assert [el.filename for el in strip.elements] == [
            f"{i}.png" for i in range(a, b + 1)
        ]
        if n in GAIN:
            (effect,) = [s for s in seq.strips if s.channel == 3 and s.input_1 == strip]
            assert effect.type == "COMPOSITOR" and effect.duration == strip.duration
            assert (
                effect.content_start == strip.content_start and effect.input_count == 1
            )
            assert not effect.use_default_fade and effect.effect_fader == 1
            gain = effect.node_group.nodes[shadow_track.CONTROL].inputs[1].default_value
            assert abs(gain - GAIN[n]) < 1e-6
    print(
        "INSPECTED 2304 frames, 22 markers, 21 cuts, 2 editable grades, 1 packed mix",
        flush=True,
    )
    if not gallery:
        return
    gallery.mkdir(parents=True, exist_ok=False)
    # The gallery visits each source only once. Discard decoded frames here,
    # without changing the saved timeline or the user's Blender preferences.
    bpy.context.preferences.system.memory_cache_limit = 48
    seq.use_cache_raw = False
    seq.use_cache_final = False
    render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = "8"
    render.image_settings.compression = 12
    for off, points in enumerate(anchors(rows)):
        seq.channels[3].mute = bool(off)
        for i in sorted(points):
            scene.frame_set(i - FIRST + 1)
            target = gallery / (("off-" if off else "") + str(i) + ".png")
            render.filepath = str(ROOT / target)
            bpy.ops.render.render(write_still=True)
            assert target.is_file()


def compare(path, source, gain):
    import numpy as np
    from PIL import Image

    def rgb(item):
        with Image.open(item) as im:
            assert im.size == (1920, 1080) and im.mode == "RGB"
            return np.asarray(im)

    a, b = rgb(source), rgb(path)
    if not gain:
        assert np.array_equal(a, b), path
        return {"exact": True}
    # Match the reference curve in display space independently of Blender.
    y = np.einsum("ijk,k->ij", a, np.array(shadow_track.COEFFICIENTS))
    lift = gain * y * np.maximum(0, 1 - y / (255 * shadow_track.KNEE)) ** 3
    expected = np.minimum(255, np.floor(a + lift[:, :, None] + 0.5)).astype("i2")
    error = np.abs(expected - b)
    actual = b.astype("i2") - a
    assert error.max() <= 1 and error.mean() < 0.01, (path, error.max(), error.mean())
    assert actual.min() >= 0 and not np.any(actual[y >= 46])
    assert actual.max() <= (6 if gain == GAIN[8] else 3)
    return {
        "max_channel_error": int(error.max()),
        "mean_channel_error": round(float(error.mean()), 8),
        "max_lift": int(actual.max()),
        "lifted_pixels": int(np.count_nonzero(actual.max(axis=2))),
    }


def verify(rows, meta, gallery):
    samples = {}
    for off, points in enumerate(anchors(rows)):
        for i, (n, folder) in sorted(points.items()):
            name = ("off-" if off else "") + str(i)
            samples[name] = compare(
                gallery / f"{name}.png", folder / f"{i}.png", 0 if off else GAIN.get(n)
            )
    assert all(samples[str(n)]["lifted_pixels"] > 0 for n in (56816, 57437))
    result = {**meta, "blend_sha256": sha(BLEND), "samples": samples}
    if REPORT.exists():
        assert result == read(REPORT)
    else:
        with REPORT.open("x") as dst:
            json.dump(result, dst, ensure_ascii=False, indent=1)
            dst.write("\n")
    print("MEASURED", len(samples), "RGB readbacks", flush=True)


def check(deep=True):
    rows, meta, extra = inputs(deep)
    proof = read(REPORT)
    assert proof["blend_sha256"] == sha(BLEND)
    assert all(proof[k] == v for k, v in meta.items())
    main, off = anchors(rows)
    assert set(proof["samples"]) == set(map(str, main)) | {f"off-{i}" for i in off}
    for i, (n, _) in main.items():
        row = proof["samples"][str(i)]
        if n in GAIN:
            assert proof["samples"][f"off-{i}"]["exact"]
            assert row["max_channel_error"] <= 1 and row["mean_channel_error"] < 0.01
        else:
            assert row["exact"]
    assert len(extra) == meta["changed"] + len(meta["shots"])
    return extra


if __name__ == "__main__":
    inside = "bpy" in sys.modules
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python from the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("create", "inspect") if inside else ("verify", "check")
    )
    parser.add_argument("--gallery", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if inside else None)
    if args.action == "check":
        print(
            "VERIFIED PRECISION TIMELINE",
            BLEND,
            len(check()),
            "additional source files",
        )
    else:
        playlist, meta, _ = inputs(args.action != "inspect")
        if inside:
            import bpy

            if args.action == "create":
                create(bpy.context.scene, playlist, meta)
            else:
                inspect(bpy.context.scene, playlist, meta, args.gallery)
        else:
            verify(playlist, meta, args.gallery or PROOFS)
