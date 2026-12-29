"""One cut convention for the live scene, lightweight movie and source frame VSEs."""

import hashlib

import bpy
import daybreak_edit76 as ed
from daybreak_assets76 import CREDITS, STEMS

NOTE = "00 · 向光跑去 · 剪辑与焦点"
CHANNELS = ("音乐 · 48 kHz", "校园与脚步 · 48 kHz", "画面 · 24 fps")


def strip_name(t):
    return t.key + " · " + t.section


def markers():
    result = {strip_name(t): t.start + 1 for t in ed.timeline()}
    result.update(
        {name: i + 1 for name, i in ed.cues().items() if i + 1 not in result.values()}
    )
    return result


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def setup(edit, mode):
    edit.frame_start, edit.frame_end = 1, ed.TOTAL
    r = edit.render
    r.fps, r.fps_base = ed.FPS, 1
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.use_sequencer = True
    r.use_compositing = False
    r.use_stamp = False
    r.use_overwrite = False
    r.filepath = "//../output/daybreak-" + mode.lower() + "-"
    edit.sync_mode = "AUDIO_SYNC"
    edit.view_settings.view_transform = "Standard"
    edit.view_settings.look = "None"
    edit.view_settings.exposure = 0
    edit.view_settings.gamma = 1
    edit["daybreak_base"] = ed.SHA
    edit["daybreak_title"] = ed.TITLE
    edit["daybreak_mode"] = mode
    edit["daybreak_length"] = ed.TOTAL
    seq = edit.sequence_editor_create()
    for i, tag in enumerate(CHANNELS, 1):
        seq.channels[i].name = tag
    for label, frame in markers().items():
        edit.timeline_markers.new(label, frame=frame)
    for i, (label, path, ref) in enumerate(STEMS, 1):
        assert digest(path) == ref
        snd = seq.strips.new_sound(label, str(path.resolve()), i, 1)
        snd.sound.name = label
        snd.select = False
        snd.color_tag = "COLOR_0" + str(i + 3)
        assert snd.duration == ed.TOTAL and snd.volume == 1
        if hasattr(snd.sound, "pack"):
            snd.sound.pack()
        else:
            bpy.ops.file.pack_all()
        assert (
            snd.sound.packed_file
            and hashlib.sha256(snd.sound.packed_file.data).hexdigest() == ref
        )
        snd.sound.filepath = "//../" + str(path)
    return seq


def style(clip, t):
    clip.blend_type = "REPLACE"
    clip.select = False
    clip.color_tag = "COLOR_0" + (
        "3"
        if t.key in ed.OPTICS
        else "6"
        if t.key.startswith("W")
        else "1"
        if t.number == 17
        else "4"
        if t.number > 17
        else "5"
    )
    assert (
        clip.content_start + clip.left_handle_offset,
        clip.duration,
        clip.channel,
    ) == (t.start + 1, t.size, 3)


def write_notes(mode):
    note = bpy.data.texts.new(NOTE)
    note.write(f"{ed.TITLE}　/　96 秒　24 fps　/　{mode}\n\n")
    note.write(
        {
            "SCENE": f"在「{ed.LABEL}」画面序列中编辑剪辑。切回校园可编辑相机与网格。校园沿用首版机位标记，切回校园时请按条带指定的相机与源帧查看。\n三维条带会实时重新计算完整校园。快速回放请使用轻剪版。母片另有镜内降噪和三处暗部曲线。\n",
            "MOVIE": "整条时间线使用放映版视频。声音为内嵌的原始无损分轨。随工程保留 output 下的母片及相对目录。\n",
            "IMAGE": "每个条带以未压缩视频前的逐帧图像为源。保留 renders 相对目录。放映版另有三处暗部曲线。\n",
        }[mode]
    )
    note.write(
        "轨道 1 是音乐，2 是拟音，均已内嵌，可独立替换。3 是画面。标记只用于编辑，正片无叠字。\nD 为下沙 76，W 为风起下沙，H 为本版新机位。片内 1 开始，右列为三维场景中的原始帧号。\n\n"
    )
    for t in ed.timeline():
        note.write(
            f"{t.start + 1:04d}–{t.stop:04d}　{t.first}–{t.last}　{strip_name(t)}\n"
        )
    note.write("\n" + CREDITS.read_text())


def inspect(edit, mode):
    assert edit["daybreak_base"] == ed.SHA and edit["daybreak_title"] == ed.TITLE
    assert edit["daybreak_mode"] == mode
    assert (
        edit.frame_start,
        edit.frame_end,
        edit.render.fps,
        edit.render.fps_base,
    ) == (1, ed.TOTAL, 24, 1)
    assert (
        edit.render.use_sequencer
        and not edit.render.use_stamp
        and not edit.render.use_compositing
    )
    assert (
        edit.render.resolution_x,
        edit.render.resolution_y,
        edit.render.resolution_percentage,
    ) == (1920, 1080, 100)
    assert CREDITS.read_text() in bpy.data.texts[NOTE].as_string()
    assert {m.name: m.frame for m in edit.timeline_markers} == markers()
    seq = edit.sequence_editor
    assert not any(s.mute for s in seq.strips)
    assert len(seq.strips) == len(ed.timeline()) + 2
    assert all(not seq.channels[i].mute for i in range(1, 4))
    for ch, (name, path, digest_) in enumerate(STEMS, 1):
        snd = seq.strips[name]
        assert (snd.channel, snd.type, snd.duration, snd.content_start, snd.volume) == (
            ch,
            "SOUND",
            ed.TOTAL,
            1,
            1,
        )
        assert snd.sound.filepath == "//../" + str(path)
        assert hashlib.sha256(snd.sound.packed_file.data).hexdigest() == digest_
    clips = sorted(
        (s for s in seq.strips if s.type == mode),
        key=lambda s: s.content_start + s.left_handle_offset,
    )
    for t, c in zip(ed.timeline(), clips, strict=True):
        assert (
            c.name,
            c.channel,
            c.content_start + c.left_handle_offset,
            c.duration,
        ) == (strip_name(t), 3, t.start + 1, t.size)
        assert c.blend_type == "REPLACE" and not c.modifiers
        assert not c.use_reverse_frames and c.strobe == 1
    return clips
