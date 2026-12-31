"""Create or inspect the separate 3840 x 2160 Daybreak passage in Blender.

The release inspector requires only the portable cut and its matching MP4.
Production creation and external readback also use the signed post records.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from daybreak_arc_contract76 import (
    AUDIO,
    COUNT,
    CUES,
    CUTS,
    EDIT_4K,
    EDITOR,
    FPS,
    MOVIE,
    NAME,
    PRINT_4K,
    REVIEW,
    SIZE,
    START,
    WORK,
    layout,
)
from daybreak_assets76 import CREDITS

NOTES = "00 · 向光跑去 · 原生 4K 剪辑"
SAMPLES = WORK / "editor"
LABELS = ("音乐 · 48 kHz", "校园与脚步 · 48 kHz", "画面 · 24 fps", "可选 · 字幕")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def label(t):
    return t.key + " · " + t.section


def marks():
    result = {label(t): t.start - START + 1 for t in CUTS}
    result.update({name: i for name, i in CUES.items() if i not in result.values()})
    return result


def stops():
    """Zero-based local checks, including the adjacent frames of each action."""
    arbor = next(t for t in CUTS if t.key == "H15")
    anchors = {
        n - 1 + j for name, n in CUES.items() for j in (-1, 0, 1) if 1 <= n + j <= COUNT
    }
    return sorted(
        anchors
        | {
            j - START
            for t in CUTS
            for j in (t.start, (t.start + t.stop - 1) // 2, t.stop - 1)
        }
        | set(range(arbor.start - START, arbor.stop - START, 12))
    )


def media():
    record = read(PRINT_4K)
    assert record["sha256"] == read(REVIEW)["sha256"] == sha(MOVIE)
    assert record["shots"] == layout() and record["cues_1based"] == CUES
    assert record["credits_sha256"] == sha(CREDITS)
    for name, _, _, path in AUDIO:
        assert record["audio_files"][name]["sha256"] == sha(path)
    return record


def create():
    import bpy
    import cutting_room as room

    assert not EDIT_4K.exists() and not bpy.data.filepath
    report = media()
    s, seq = room.initialise(SIZE[0], COUNT)
    s.name = "向光跑去 · 七镜 4K"
    s.render.filepath = "//../output/daybreak-4k-cut-"
    s.render.dither_intensity = 0
    s.render.compositor_device = "CPU"
    s.render.compositor_precision = "FULL"
    s["daybreak_movie"] = report["sha256"]
    s["daybreak_source_offset"] = START
    s["daybreak_edl_sha256"] = report["edl_sha256"]
    for i, channel in enumerate(LABELS, 1):
        seq.channels[i].name = channel
    for name, f in marks().items():
        s.timeline_markers.new(name, frame=f)
    for ch, (name, _, _, path) in enumerate(AUDIO[:2], 1):
        clip = seq.strips.new_sound(name, str(path.resolve()), ch, 1)
        clip.sound.name = name
        clip.select = False
        clip.color_tag = "COLOR_0" + str(ch + 3)
        assert clip.duration == COUNT
    bpy.ops.file.pack_all()
    for ch, (name, _, _, path) in enumerate(AUDIO[:2], 1):
        snd = seq.strips[name].sound
        ref = sha(path)
        assert (
            snd.packed_file and hashlib.sha256(snd.packed_file.data).hexdigest() == ref
        )
        snd.filepath = "//../" + str(path)
        s[f"audio_{ch}"] = ref
    note = bpy.data.texts.new(NOTES)
    note.write(f"{NAME}\n3840 × 2160  /  24 fps  /  36 秒  /  7 镜\n\n")
    note.write(
        "第 1、2 轨内嵌演奏与校园拟音，第 3 轨按剪点分段。第 4 轨留空。\n画面引用同版 MP4，调色已合入，保留相对目录。修改前请另存。\n"
    )
    note.write(
        "片段帧号加 1105 对应 96 秒正片。穿柱 133，蹬地 595，越肩 625。\n\n片段           正片            校园帧号             相机\n"
    )
    for t in CUTS:
        a, b = t.start - START, t.stop - START
        clip = seq.strips.new_movie(
            label(t), str(MOVIE.resolve()), 3, 1, fit_method="ORIGINAL"
        )
        assert clip.content_duration == COUNT
        clip.left_handle_offset = a
        clip.right_handle_offset = COUNT - b
        clip.filepath = "//../" + str(MOVIE)
        clip.colorspace_settings.name = "sRGB"
        clip.blend_type = "REPLACE"
        clip.select = False
        clip.color_tag = {"D": "COLOR_01", "H": "COLOR_03", "W": "COLOR_06"}[t.key[0]]
        note.write(
            f"{a + 1:03d}–{b:03d}      {t.start + 1:04d}–{t.stop:04d}      {t.first}–{t.last}      {label(t)}\n"
        )
    note.write("\n" + CREDITS.read_text())
    s.frame_set(1)
    assert bpy.ops.wm.save_as_mainfile(
        filepath=str(EDIT_4K.resolve()), compress=True, relative_remap=False
    ) == {"FINISHED"}
    print("SAVED", EDIT_4K, sha(EDIT_4K))


def inspect(mode):
    import bpy

    assert Path(bpy.data.filepath).resolve() == EDIT_4K.resolve()
    s = bpy.context.scene
    seq = s.sequence_editor
    r = s.render
    assert (s.frame_start, s.frame_current, s.frame_end, r.fps, r.fps_base) == (
        1,
        1,
        COUNT,
        FPS,
        1,
    )
    assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (*SIZE, 100)
    assert (
        r.use_sequencer
        and not r.use_compositing
        and not r.use_stamp
        and not r.use_overwrite
    )
    assert r.ffmpeg.audio_mixrate == 48000 and s.sync_mode == "AUDIO_SYNC"
    assert (
        s.view_settings.view_transform == "Standard" and s.view_settings.look == "None"
    )
    assert s["daybreak_movie"] == sha(MOVIE) and s["daybreak_source_offset"] == START
    assert {m.name: m.frame for m in s.timeline_markers} == marks()
    assert NAME in bpy.data.texts[NOTES].as_string()
    assert len(seq.strips) == len(CUTS) + 2 and all(not c.mute for c in seq.strips)
    for i, channel in enumerate(LABELS, 1):
        assert seq.channels[i].name == channel and not seq.channels[i].mute
    for i, (name, _, _, path) in enumerate(AUDIO[:2], 1):
        clip = seq.strips[name]
        assert (
            clip.type,
            clip.channel,
            clip.volume,
            clip.content_start,
            clip.duration,
        ) == ("SOUND", i, 1, 1, COUNT)
        assert clip.sound.filepath == "//../" + str(path)
        assert (
            hashlib.sha256(clip.sound.packed_file.data).hexdigest() == s[f"audio_{i}"]
        )
    for t in CUTS:
        clip = seq.strips[label(t)]
        assert (clip.type, clip.channel, clip.content_start, clip.content_duration) == (
            "MOVIE",
            3,
            1,
            COUNT,
        )
        assert clip.duration == t.size and clip.left_handle_offset == t.start - START
        assert clip.right_handle_offset == COUNT - t.stop + START
        assert clip.filepath == "//../" + str(MOVIE)
        assert (
            Path(bpy.path.abspath(clip.filepath)).resolve(strict=True)
            == MOVIE.resolve()
        )
        assert clip.blend_type == "REPLACE" and not clip.modifiers
        assert (
            not clip.use_reverse_frames and clip.strobe == 1 and not clip.retiming_keys
        )
        assert clip.colorspace_settings.name == "sRGB"
    if mode == "check":
        report = media()
        assert s["daybreak_edl_sha256"] == report["edl_sha256"]
        assert read(EDITOR)["blend_sha256"] == sha(EDIT_4K)
    if mode == "sample":
        SAMPLES.mkdir(parents=True)
        cfg = r.image_settings
        cfg.media_type = "IMAGE"
        cfg.file_format = "PNG"
        cfg.color_depth = "8"
        cfg.color_mode = "RGB"
        cfg.compression = 10
        for i in stops():
            file = SAMPLES / f"{i + 1}.png"
            s.frame_set(i + 1)
            r.filepath = str(file.resolve())
            assert (
                bpy.ops.render.render(write_still=True) == {"FINISHED"}
                and file.is_file()
            )
    print(
        "DAYBREAK UHD EDIT",
        mode,
        len(CUTS),
        "clips, 2 packed stems",
        COUNT,
        "frames",
        flush=True,
    )


def record():
    from daybreak_sources76 import save_new
    from wind_cut76 import check_picture

    report = media()
    checks = check_picture(MOVIE, SIZE, COUNT, SAMPLES, stops())
    result = {
        "revision": "xiasha76-daybreak-b",
        "mode": "uhd-movie",
        "frames": COUNT,
        "shots": len(CUTS),
        "blend": str(EDIT_4K),
        "blend_sha256": sha(EDIT_4K),
        "movie_sha256": sha(MOVIE),
        "edl_sha256": report["edl_sha256"],
        "stems": {k: sha(p) for k, _, _, p in AUDIO[:2]},
        "samples": checks,
    }
    save_new(EDITOR, result)
    print("VSE READBACK", len(checks), "selections", sha(EDIT_4K))


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("create", "sample", "record", "check", "portable")
    )
    a = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    )
    if a.action == "record":
        record()
    elif a.action == "create":
        create()
    else:
        inspect(a.action)
