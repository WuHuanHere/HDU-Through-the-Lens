"""Lightweight editing timelines from the verified film, independent of the 3D files.

blender -b --factory-startup -P scripts/cutting_room.py -- xiasha72 --width 3840
--method movie uses the same relative media shipped in the private archive.
--method frames links the untouched post PNGs. Keep that full cache alongside.
Use --verify after opening the new file in a separate background process.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from campus_edit import FIRST, FPS, LAST, LAUNCH, TOTAL, edit
from sky_credits import credit_text

AUDIO = ROOT / "audio/through-sky/master.wav"
SHOTS = list(edit())


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def relative(path, base):
    return "//" + Path(os.path.relpath(path, base)).as_posix()


def media_hash(media, using_frames):
    if not using_frames:
        return media["sha256"]
    # These are the filtered images used in the cut. The raw frame manifest
    # alone would not change if a post setting were modified.
    return hashlib.sha256(
        b"".join(bytes.fromhex(item["receipt_sha256"]) for item in media["post"])
    ).hexdigest()


def initialise(width, total):
    # Use actual Video Editing screens without executing any add-on in the
    # saved file. The UI-only view_all operator is unsafe in background mode.
    bpy.ops.wm.read_factory_settings(app_template="Video_Editing")
    s = bpy.context.scene
    s.render.fps = FPS
    s.render.fps_base = 1
    s.render.resolution_x = width
    s.render.resolution_y = width * 9 // 16
    s.render.resolution_percentage = 100
    s.render.use_sequencer = True
    s.render.use_compositing = False
    s.render.use_stamp = False
    s.render.image_settings.media_type = "VIDEO"
    s.render.image_settings.file_format = "FFMPEG"
    s.render.ffmpeg.format = "MPEG4"
    s.render.ffmpeg.codec = "H264"
    s.render.ffmpeg.constant_rate_factor = "PERC_LOSSLESS"
    s.render.ffmpeg.audio_codec = "AAC"
    s.render.ffmpeg.audio_bitrate = 320
    s.render.ffmpeg.audio_mixrate = 48000
    s.render.filepath = "//../output/workprint-"
    s.render.use_overwrite = False
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    s.view_settings.gamma = 1
    s.frame_start = 1
    s.frame_end = total
    s.sync_mode = "AUDIO_SYNC"
    seq = s.sequence_editor_create()
    assert not list(seq.strips)
    for n, name in enumerate(
        ("立体声 · 48 kHz", "逐光 · 画面", "可选 · 文字", "可选 · 图形"), 1
    ):
        seq.channels[n].name = name
    return s, seq


def picture(
    seq, first, last, total, title, base, movie=None, frames=None, original=FIRST
):
    a, b = first - original + 1, last - original + 1
    if movie:
        strip = seq.strips.new_movie(title, str(movie), 2, 1, fit_method="ORIGINAL")
        assert strip.content_duration == total, (strip.content_duration, total)
        strip.left_handle_offset = a - 1
        strip.right_handle_offset = total - b
        strip.filepath = relative(movie, base)
    else:
        src = frames / f"{first:05}.png"
        strip = seq.strips.new_image(title, str(src), 2, a, fit_method="ORIGINAL")
        for f in range(first + 1, last + 1):
            strip.elements.append(f"{f:05}.png")
        strip.directory = relative(frames, base) + "/"
    strip.colorspace_settings.name = "sRGB"
    strip.blend_type = "REPLACE"
    strip.select = False
    assert strip.duration == b - a + 1 and strip.channel == 2
    return strip


def create(v, out, media, width, using_frames):
    if out.exists():
        raise FileExistsError(out)
    s, seq = initialise(width, TOTAL)
    s.name = "逐光 · " + v
    s["revision"] = v
    s["sky_method"] = "frames" if using_frames else "movie"
    s["sky_source_sha256"] = media_hash(media, using_frames)
    s["sky_scene_sha256"] = media["scene_sha256"]
    s["sky_rate"] = 120
    s["sky_offset"] = FIRST - 1
    # Pack the master on its own before introducing external video media.
    mix = seq.strips.new_sound("逐光 · 音乐与拟音", str(AUDIO), 1, 1)
    mix.sound.name = "逐光 · 原始混音 48 kHz"
    mix.color_tag = "COLOR_04"
    mix.select = False
    bpy.ops.file.pack_all()
    assert mix.sound.packed_file and mix.sound.packed_file.data == AUDIO.read_bytes()
    mix.sound.filepath = relative(AUDIO, out.parent)
    assert mix.duration == TOTAL
    notes = bpy.data.texts.new("00 · 剪辑说明与署名")
    notes.write(
        "逐光　/　HDU Through the Lens\n24 fps　96 秒　120 BPM　起跑在第 1693 帧。\n"
    )
    notes.write(
        "本文件从第 1 帧开始。加 56000 对应三维工程时间轴。第 1 轨为独立内嵌 WAV，第 2 轨为 21 段画面。第 3、4 轨留空。导出请另选新文件名。\n"
    )
    notes.write(
        "在序列编辑器按 Home 可查看全部片段。先另存后调整，开启时间标记吸附有助于对齐剪点。\n"
    )
    notes.write(
        "请保留 renders 下逐帧 PNG 与目录结构。\n"
        if using_frames
        else "请保留 output 的相对位置及成片文件名。画面来自已压缩的发行文件。高质量二次合成可改用逐帧版。\n"
    )
    notes.write("\n" + credit_text() + "\n")
    kwargs = (
        {"frames": ROOT / media["post_source"]}
        if using_frames
        else {"movie": ROOT / media["video"]}
    )
    for k, r in enumerate(SHOTS, 1):
        title = f"{r['name'][:3]}  {r['section']}"
        strip = picture(seq, r["first"], r["last"], TOTAL, title, out.parent, **kwargs)
        strip.color_tag = "COLOR_" + (
            "02"
            if k <= 2
            else "05"
            if k <= 12
            else "04"
            if k <= 15
            else "01"
            if k <= 17
            else "06"
        )
        s.timeline_markers.new(title, frame=r["first"] - FIRST + 1)
        notes.write(
            f"{r['first'] - FIRST + 1:04}–{r['last'] - FIRST + 1:04}　{r['first']}–{r['last']}　{title}\n"
        )
    s.timeline_markers.new("起跑 · 第 142 拍", frame=LAUNCH - FIRST + 1)
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=False)
    print("EDITOR SAVED", out, digest(out), flush=True)


def inspect(s, v, out, media, width, using_frames, gallery):
    assert Path(bpy.data.filepath).resolve() == out.resolve()
    assert s["revision"] == v and s["sky_method"] == (
        "frames" if using_frames else "movie"
    )
    assert s["sky_scene_sha256"] == media["scene_sha256"]
    assert s["sky_source_sha256"] == media_hash(media, using_frames)
    assert (
        s.render.use_sequencer
        and not s.render.use_stamp
        and not s.render.use_compositing
    )
    assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (
        1,
        TOTAL,
        24,
        1,
    )
    assert (s.render.resolution_x, s.render.resolution_y) == (width, width * 9 // 16)
    assert (
        s.view_settings.view_transform == "Standard" and s.view_settings.exposure == 0
    )
    assert not any(t.use_module for t in bpy.data.texts)
    assert any(credit_text() in t.as_string() for t in bpy.data.texts)
    strips = list(s.sequence_editor.strips)
    assert len(strips) == 22 and not any(x.mute for x in strips)
    (mix,) = [x for x in strips if x.type == "SOUND"]
    assert mix.channel == 1 and mix.duration == TOTAL and mix.volume == 1
    assert mix.sound.packed_file.data == AUDIO.read_bytes()
    assert mix.sound.filepath == relative(AUDIO, out.parent)
    assert mix.content_start == 1 and not mix.left_handle_offset
    assert sorted(m.frame for m in s.timeline_markers) == sorted(
        [r["first"] - FIRST + 1 for r in SHOTS] + [LAUNCH - FIRST + 1]
    )
    shown = []
    for r in SHOTS:
        a, b = r["first"], r["last"]
        (strip,) = [
            x for x in strips if x.channel == 2 and x.name.startswith(r["name"][:3])
        ]
        assert (
            strip.duration == b - a + 1
            and strip.content_start + strip.left_handle_offset == a - FIRST + 1
        )
        assert (
            strip.colorspace_settings.name == "sRGB" and strip.blend_type == "REPLACE"
        )
        assert (
            abs(strip.transform.scale_x - 1) < 1e-6
            and abs(strip.transform.scale_y - 1) < 1e-6
        )
        if using_frames:
            assert (
                strip.type == "IMAGE"
                and strip.left_handle_offset == strip.right_handle_offset == 0
            )
            assert (
                Path(bpy.path.abspath(strip.directory)).resolve()
                == (ROOT / media["post_source"]).resolve()
            )
            assert [p.filename for p in strip.elements] == [
                f"{f:05d}.png" for f in range(a, b + 1)
            ]
        else:
            assert (
                strip.type == "MOVIE"
                and strip.content_start == 1
                and strip.content_duration == TOTAL
            )
            assert strip.filepath == relative(ROOT / media["video"], out.parent)
            assert (
                strip.left_handle_offset == a - FIRST
                and strip.right_handle_offset == LAST - b
            )
        shown.extend(range(a, b + 1))
    assert shown == list(range(FIRST, LAST + 1))
    if gallery:
        gallery.mkdir(parents=True, exist_ok=True)
        s.render.image_settings.media_type = "IMAGE"
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.color_mode = "RGB"
        s.render.image_settings.color_depth = "8"
        s.render.image_settings.compression = 12
        # At 50% Blender resamples fine, high-contrast detail before the
        # independent reader gets the frame. Read native pixels instead.
        assert s.render.resolution_percentage == 100
        for r in SHOTS:
            for i in (r["first"], (r["first"] + r["last"]) // 2, r["last"]):
                s.frame_set(i - FIRST + 1)
                s.render.filepath = str((gallery / f"{i}.png").resolve())
                bpy.ops.render.render(write_still=True)
        manifest = {
            "revision": v,
            "method": s["sky_method"],
            "readback_size": [s.render.resolution_x, s.render.resolution_y],
            "blend_sha256": digest(out),
            "source_sha256": s["sky_source_sha256"],
            "score_sha256": digest(AUDIO),
            "scene_sha256": s["sky_scene_sha256"],
            "strips": len(strips),
            "frames": len(shown),
            "markers": len(s.timeline_markers),
            "gallery": {
                str(i): digest(gallery / f"{i}.png")
                for q in SHOTS
                for i in (q["first"], (q["first"] + q["last"]) // 2, q["last"])
            },
        }
        (gallery / "readback.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("EDITOR REOPENED", out, digest(out), len(strips), len(shown), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("--width", type=int, default=3840)
    parser.add_argument("--method", choices=["movie", "frames"], default="movie")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--gallery", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    v = args.revision
    if v == "xiasha76":
        from axis_edit import edit as axis_shots

        SHOTS[:] = list(axis_shots())
    assert re.fullmatch("xiasha[0-9]+", v) and int(v[6:]) >= 72
    width = args.width
    rec = json.loads((ROOT / f"data/metadata/film-{v}-{width}.json").read_text())
    assert rec["revision"] == v and rec["width"] == rec["original_width"] == width
    assert (
        rec["decoded"] == TOTAL
        and rec["no_graphics"]
        and digest(AUDIO) == rec["score_sha256"]
    )
    frames = args.method == "frames"
    if frames:
        folder = ROOT / rec["post_source"]
        for r, proof in zip(SHOTS, rec["post"], strict=True):
            receipt = folder / f"{r['first']}-{r['last']}.json"
            assert digest(receipt) == proof["receipt_sha256"]
            for item in json.loads(receipt.read_text())["frames"]:
                assert digest(folder / f"{item['frame']}.png") == item["sha256"]
    else:
        assert digest(ROOT / rec["video"]) == rec["sha256"]
    out = ROOT / "scenes" / (v + ("-cut-frames.blend" if frames else "-cut.blend"))
    if args.verify:
        inspect(bpy.context.scene, v, out, rec, width, frames, args.gallery)
    else:
        create(v, out, rec, width, frames)


if __name__ == "__main__":
    main()
