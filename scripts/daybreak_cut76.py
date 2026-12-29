"""Create a small editable VSE cut from the signed Daybreak sources.

The 3D master remains scenes/xiasha76-daybreak-b.blend. This file is a
lightweight edit with packed two-track sound, camera names, source frame
ranges, and optional editable shadow lifts. The frame edition uses the
verified PNGs, while the movie edition references the final H.264 only.
"""

import argparse
import hashlib
import json
from pathlib import Path

import shadow_track
from cutting_room import relative
from daybreak_assets76 import CREDITS, EDIT, EFFECTS, FILM, MUSIC, MUSIC_SHA
from daybreak_edit76 import FPS, SCENE, TITLE, TOTAL, timeline
from daybreak_sources76 import decision_list, doc, sha

ROOT = Path(__file__).resolve().parents[1]
META = Path("data/metadata")
NOTES = "00 · 向光跑去 · 剪辑说明与署名"


def blend(frames):
    return Path("scenes") / (
        "xiasha76-cut-daybreak" + ("-frames" if frames else "") + ".blend"
    )


def report(frames):
    return META / ("xiasha76-daybreak-" + ("frames" if frames else "editor") + ".json")


def marker(t):
    return t.key + " · " + t.section


def marks():
    out = {marker(t): t.start + 1 for t in timeline()}
    out.update(
        {
            name: i + 1
            for name, i in __import__("daybreak_edit76").cues().items()
            if i + 1 not in out.values()
        }
    )
    return out


def sound_inputs():
    return (
        ("音乐 · 向光跑去", MUSIC, MUSIC_SHA),
        ("校园与脚步", EFFECTS, sha(EFFECTS)),
    )


def initialise(width=1920):
    import bpy

    bpy.ops.wm.read_factory_settings(app_template="Video_Editing")
    s = bpy.context.scene
    s.name = TITLE + " · VSE"
    s.render.fps = FPS
    s.render.fps_base = 1
    s.render.resolution_x, s.render.resolution_y = width, width * 9 // 16
    s.render.resolution_percentage = 100
    s.render.use_sequencer = True
    s.render.use_compositing = False
    s.render.use_stamp = False
    s.render.image_settings.media_type = "VIDEO"
    s.render.filepath = "//../output/daybreak-cut-"
    s.sync_mode = "AUDIO_SYNC"
    s.frame_start, s.frame_end = 1, TOTAL
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    s.view_settings.gamma = 1
    seq = s.sequence_editor_create()
    for i, name in enumerate(
        ("音乐 · 48 kHz", "校园与脚步 · 48 kHz", "画面 · 24 fps", "树荫 · 可关闭"), 1
    ):
        seq.channels[i].name = name
    return s, seq


def create(frames):
    import bpy

    data = decision_list()
    out = blend(frames)
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    s, seq = initialise()
    s["daybreak_base"] = str(SCENE)
    s["daybreak_scene_sha256"] = data["scene_sha256"]
    s["daybreak_edl_sha256"] = sha(EDIT)
    s["daybreak_mode"] = "frames" if frames else "movie"
    note = bpy.data.texts.new(NOTES)
    note.write(f"{TITLE} / 96 秒 / 24 fps / {'逐帧原图' if frames else '放映视频'}\n\n")
    note.write(
        "无片内叠字。第一轨音乐，第二轨校园与脚步，第三轨画面。第四轨是三段可关闭的树荫暗部曲线。\n"
    )
    for t, row in zip(timeline(), data["shots"], strict=True):
        note.write(f"{t.start + 1:04d}–{t.stop:04d}  {t.first}–{t.last}  {marker(t)}\n")
        if frames:
            folder = Path(row["receipt"]).parent.resolve()
            strip = seq.strips.new_image(
                marker(t),
                str(folder / f"{t.first:05d}.png"),
                3,
                t.start + 1,
                fit_method="ORIGINAL",
            )
            for j in range(t.first + 1, t.last + 1):
                strip.elements.append(f"{j:05d}.png")
            strip.directory = relative(folder, out.parent) + "/"
            strip.colorspace_settings.name = "sRGB"
            strip.blend_type = "REPLACE"
            strip.select = False
            if row["shadow_gain"]:
                fx = shadow_track.grade(
                    seq, strip, "树荫 · " + t.key, row["shadow_gain"]
                )
                fx.channel = 4
        else:
            strip = seq.strips.new_movie(
                marker(t), str(FILM.resolve()), 3, 1, fit_method="ORIGINAL"
            )
            strip.left_handle_offset = t.start
            strip.right_handle_offset = TOTAL - t.stop
            strip.filepath = relative(FILM.resolve(), out.parent)
            strip.blend_type = "REPLACE"
            strip.select = False
        assert strip.channel == 3 and strip.duration == t.size
    for channel, (name, path, ref) in enumerate(sound_inputs(), 1):
        assert sha(path) == ref
        snd = seq.strips.new_sound(name, str(path.resolve()), channel, 1)
        snd.sound.name = name
        snd.select = False
        assert snd.duration == TOTAL and snd.channel == channel
    bpy.ops.file.pack_all()
    for name, path, ref in sound_inputs():
        snd = seq.strips[name].sound
        assert hashlib.sha256(snd.packed_file.data).hexdigest() == ref
        snd.sound.filepath = relative(path.resolve(), out.parent)
    for name, frame in marks().items():
        s.timeline_markers.new(name, frame=frame)
    note.write("\n" + CREDITS.read_text())
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(out.resolve()), compress=True, relative_remap=False
    )
    result = {
        "revision": "xiasha76-daybreak-b",
        "mode": "frames" if frames else "movie",
        "blend": str(out),
        "blend_sha256": sha(out),
        "edl_sha256": sha(EDIT),
        "scene_sha256": data["scene_sha256"],
        "frames": TOTAL,
    }
    if report(frames).exists():
        assert doc(report(frames)) == result
    else:
        report(frames).write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        )
    print("DAYBREAK CUT", out, result["blend_sha256"])


if __name__ == "__main__":

    assert __debug__ and Path.cwd() == ROOT
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", action="store_true")
    args = parser.parse_args()
    create(args.frames)
