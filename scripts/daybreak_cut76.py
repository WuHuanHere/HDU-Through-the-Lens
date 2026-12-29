"""Build and independently check the two lightweight Daybreak timelines.

Run from the project root after daybreak_sources76.py edl and the film
verification. Use Blender -b --factory-startup --python-exit-code 1 -P
scripts/daybreak_cut76.py -- create. Reopen the saved blend with the same
script and -- sample. Run record in the external Python environment. Add
--frames to each invocation for the lossless timeline, then reopen and check.
"""

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import frame_edit
import shadow_track
from daybreak_assets76 import CREDITS, EDIT, META, PRINT, STEMS
from daybreak_edit76 import FILM, FPS, SCENE, SHA, TITLE, TOTAL, cues, timeline
from daybreak_sources76 import SCORE, decision_list, doc, row, save_new, sha

NOTES = "00 · 向光跑去 · 剪辑说明与署名"
SAMPLES = Path("scratch/xiasha76-daybreak-validation")


def blend(frames):
    return Path("scenes") / (
        "xiasha76-cut-daybreak" + ("-frames" if frames else "") + ".blend"
    )


def report(frames):
    return META / ("xiasha76-daybreak-" + ("frames" if frames else "editor") + ".json")


def samples(frames):
    return SAMPLES / ("frames" if frames else "editor")


def marker(t):
    return t.key + " · " + t.section


def marks():
    out = {marker(t): t.start + 1 for t in timeline()}
    out.update({name: i + 1 for name, i in cues().items() if i + 1 not in out.values()})
    return out


def stops():
    # Include both sides of every edit and each of the seven arbor bays.
    arbor = next(t for t in timeline() if t.key == "H15")
    return sorted(
        set(cues().values())
        | {
            i
            for t in timeline()
            for i in (t.start, (t.start + t.stop - 1) // 2, t.stop - 1)
        }
        | set(range(arbor.start, arbor.stop, 12))
        | {arbor.film_index(57437)}
    )


def media(frames, deep=False):
    data = doc(EDIT)
    assert data["revision"] == "xiasha76-daybreak-b"
    assert (data["frames"], data["fps"], data["base_sha256"]) == (TOTAL, FPS, SHA)
    assert data["score_record_sha256"] == sha(SCORE)
    assert sha(CREDITS) == doc(SCORE)["credits_sha256"]
    for _, path, ref in STEMS:
        assert sha(path) == ref
    checked = doc(PRINT)
    assert checked["edl_sha256"] == sha(EDIT)
    assert checked["scene_sha256"] == data["scene_sha256"]
    if not frames:
        assert sha(FILM) == checked["sha256"]
    for t, item in zip(timeline(), data["shots"], strict=True):
        assert item["key"] == t.key and item["camera"] == t.camera
        assert item["stage"] == [t.first, t.last]
        assert item["edit_1based"] == [t.start + 1, t.stop]
        if frames:
            assert row(t, Path(item["receipt"]), item["receipt_sha256"], deep) == item
    return data


def create(frames):
    import bpy
    import cutting_room as room
    import daybreak_sequence76 as live

    out = blend(frames)
    if out.exists() or out.is_symlink() or report(frames).exists():
        raise FileExistsError(out)
    data = media(frames, deep=True)
    s, seq = room.initialise(1920, TOTAL)
    s.name = TITLE + (" · 逐帧剪辑" if frames else " · 放映剪辑")
    s.render.filepath = "//../output/daybreak-cut-"
    s.render.dither_intensity = 0
    s.render.compositor_device = "CPU"
    s.render.compositor_precision = "FULL"
    s["daybreak_base"] = str(SCENE)
    s["daybreak_scene_sha256"] = data["scene_sha256"]
    s["daybreak_edl_sha256"] = sha(EDIT)
    s["daybreak_mode"] = "frames" if frames else "movie"
    for i, name in enumerate(
        (*live.CHANNELS, "树荫 · 可关闭" if frames else "留空"), 1
    ):
        seq.channels[i].name = name
    assert marks() == live.markers()
    for name, frame in marks().items():
        s.timeline_markers.new(name, frame=frame)
    note = bpy.data.texts.new(NOTES)
    note.write(f"{TITLE} / 96 秒 / 24 fps / {'逐帧原图' if frames else '放映视频'}\n\n")
    note.write(
        "无片内叠字。第一轨音乐，第二轨校园与脚步，第三轨画面。音乐和拟音均已内嵌，可分别静音或替换。\n"
    )
    note.write(
        "第四轨在 W06、D08 和 H15 设有可关闭的暗部曲线。素材使用镜内降噪后的 PNG，需保留 renders 目录。\n"
        if frames
        else "明暗调整已印入放映视频。请保留 output 目录下的同版 MP4，防止素材离线。\n"
    )
    note.write("左列为剪辑帧号，右列为三维校园源帧。不同镜头可能使用同一个源帧号。\n\n")
    for t, item in zip(timeline(), data["shots"], strict=True):
        note.write(f"{t.start + 1:04d}–{t.stop:04d}  {t.first}–{t.last}  {marker(t)}\n")
        if frames:
            folder = Path(item["receipt"]).parent.resolve()
            # The shared grade builder takes an image on channel two and
            # creates a connected effect on three. Move the pair upwards
            # before inserting the second sound strip.
            strip = seq.strips.new_image(
                marker(t),
                str(folder / f"{t.first:05d}.png"),
                2,
                t.start + 1,
                fit_method="ORIGINAL",
            )
            for j in range(t.first + 1, t.last + 1):
                strip.elements.append(f"{j:05d}.png")
            strip.directory = room.relative(folder, out.parent) + "/"
            if item["shadow_gain"]:
                fx = shadow_track.grade(
                    seq, strip, "树荫 · " + t.key, item["shadow_gain"]
                )
                fx.channel = 4
            strip.channel = 3
        else:
            strip = seq.strips.new_movie(
                marker(t), str(FILM.resolve()), 3, 1, fit_method="ORIGINAL"
            )
            assert strip.content_duration == TOTAL
            strip.left_handle_offset = t.start
            strip.right_handle_offset = TOTAL - t.stop
            strip.filepath = room.relative(FILM.resolve(), out.parent)
        strip.colorspace_settings.name = "sRGB"
        live.style(strip, t)
    for channel, (name, path, _) in enumerate(STEMS, 1):
        snd = seq.strips.new_sound(name, str(path.resolve()), channel, 1)
        snd.sound.name = name
        snd.select = False
        snd.color_tag = f"COLOR_0{channel + 3}"
        assert snd.duration == TOTAL and snd.channel == channel
    bpy.ops.file.pack_all()
    for name, path, ref in STEMS:
        snd = seq.strips[name].sound
        assert hashlib.sha256(snd.packed_file.data).hexdigest() == ref
        snd.filepath = room.relative(path.resolve(), out.parent)
    note.write("\n" + CREDITS.read_text())
    s.frame_set(1)
    assert bpy.ops.wm.save_as_mainfile(
        filepath=str(out.resolve()), compress=True, relative_remap=False
    ) == {"FINISHED"}
    print("DAYBREAK CUT", out, sha(out))


def inspect(frames, render=False):
    import bpy
    import cutting_room as room

    out = blend(frames)
    assert Path(bpy.data.filepath).resolve() == out.resolve()
    s = bpy.context.scene
    data = media(frames)
    assert s["daybreak_base"] == str(SCENE)
    assert s["daybreak_scene_sha256"] == data["scene_sha256"]
    assert s["daybreak_edl_sha256"] == sha(EDIT)
    assert s["daybreak_mode"] == ("frames" if frames else "movie")
    assert (
        s.frame_start,
        s.frame_end,
        s.frame_current,
        s.render.fps,
        s.render.fps_base,
    ) == (1, TOTAL, 1, FPS, 1)
    assert (
        s.render.resolution_x,
        s.render.resolution_y,
        s.render.resolution_percentage,
    ) == (1920, 1080, 100)
    assert (
        s.render.use_sequencer
        and not s.render.use_stamp
        and not s.render.use_compositing
    )
    assert (
        s.view_settings.view_transform == "Standard"
        and s.view_settings.exposure == 0
        and s.render.dither_intensity == 0
    )
    assert not any(t.use_module for t in bpy.data.texts)
    assert CREDITS.read_text() in bpy.data.texts[NOTES].as_string()
    assert {m.name: m.frame for m in s.timeline_markers} == marks()
    seq = s.sequence_editor
    assert len(seq.strips) == (27 if frames else 24)
    assert not any(c.mute for c in seq.strips) and not any(
        seq.channels[i].mute for i in range(1, 5)
    )
    for i, (name, path, ref) in enumerate(STEMS, 1):
        sound = seq.strips[name]
        assert (
            sound.channel,
            sound.type,
            sound.duration,
            sound.content_start,
            sound.volume,
        ) == (i, "SOUND", TOTAL, 1, 1)
        assert not sound.left_handle_offset and sound.sound.filepath == room.relative(
            path.resolve(), out.parent
        )
        assert hashlib.sha256(sound.sound.packed_file.data).hexdigest() == ref
    for t, item in zip(timeline(), data["shots"], strict=True):
        strip = seq.strips[marker(t)]
        assert (
            strip.channel,
            strip.duration,
            strip.content_start + strip.left_handle_offset,
        ) == (3, t.size, t.start + 1)
        assert (
            strip.blend_type == "REPLACE"
            and not strip.modifiers
            and strip.colorspace_settings.name == "sRGB"
        )
        assert (
            abs(strip.transform.scale_x - 1) < 1e-6
            and abs(strip.transform.scale_y - 1) < 1e-6
        )
        assert (
            not strip.use_reverse_frames
            and strip.strobe == 1
            and not strip.retiming_keys
        )
        if frames:
            folder = Path(item["receipt"]).parent
            assert (
                strip.type == "IMAGE"
                and strip.directory == room.relative(folder.resolve(), out.parent) + "/"
            )
            assert [e.filename for e in strip.elements] == [
                f"{i:05d}.png" for i in range(t.first, t.last + 1)
            ]
            if item["shadow_gain"]:
                fx = seq.strips["树荫 · " + t.key]
                assert (
                    fx.channel == 4
                    and fx.type == "COMPOSITOR"
                    and fx.input_1 == strip
                    and fx.effect_fader == 1
                )
                assert fx.duration == t.size and fx.content_start == t.start + 1
                assert (
                    abs(
                        fx.node_group.nodes[shadow_track.CONTROL]
                        .inputs[1]
                        .default_value
                        - item["shadow_gain"]
                    )
                    < 1e-6
                )
        else:
            assert strip.type == "MOVIE" and strip.filepath == room.relative(
                FILM.resolve(), out.parent
            )
            assert strip.content_start == 1 and strip.content_duration == TOTAL
    if not render:
        assert doc(report(frames))["blend_sha256"] == sha(out)
        print("DAYBREAK CUT VERIFIED", out)
        return
    dest = samples(frames)
    dest.mkdir(parents=True)
    settings = s.render.image_settings
    settings.media_type = "IMAGE"
    settings.file_format = "PNG"
    settings.color_depth = "8"
    settings.color_mode = "RGB"
    settings.compression = 10
    for off in range(2 if frames else 1):
        seq.channels[4].mute = bool(off)
        for i in stops():
            if off and not any(
                item["shadow_gain"]
                and item["edit_1based"][0] <= i + 1 <= item["edit_1based"][1]
                for item in data["shots"]
            ):
                continue
            s.frame_set(i + 1)
            path = dest / (("original-" if off else "") + str(i + 1) + ".png")
            s.render.filepath = str(path.resolve())
            assert (
                bpy.ops.render.render(write_still=True) == {"FINISHED"}
                and path.exists()
            )
    print("DAYBREAK CUT SAMPLES", len(list(dest.glob("*.png"))))


def compare_frames(data):
    rows = []
    for i in stops():
        item = next(
            r
            for r in data["shots"]
            if r["edit_1based"][0] <= i + 1 <= r["edit_1based"][1]
        )
        j = item["stage"][0] + i + 1 - item["edit_1based"][0]
        src = Path(item["receipt"]).parent / f"{j:05d}.png"
        value = frame_edit.compare(
            samples(True) / f"{i + 1}.png", src, item["shadow_gain"]
        )
        if item["shadow_gain"]:
            assert frame_edit.compare(
                samples(True) / f"original-{i + 1}.png", src, None
            ) == {"exact": True}
        rows.append({"edit_frame": i + 1, "stage_frame": j, **value})
    return rows


def record(frames):
    from wind_cut76 import check_picture

    data = media(frames)
    assert data == decision_list()
    checks = (
        compare_frames(data)
        if frames
        else check_picture(FILM, (1920, 1080), TOTAL, samples(False), stops())
    )
    result = {
        "revision": "xiasha76-daybreak-b",
        "mode": "frames" if frames else "movie",
        "blend": str(blend(frames)),
        "blend_sha256": sha(blend(frames)),
        "edl_sha256": sha(EDIT),
        "scene_sha256": data["scene_sha256"],
        "frames": TOTAL,
        "shots": len(timeline()),
        "stems": {name: ref for name, _, ref in STEMS},
        "samples": checks,
    }
    if frames:
        result["controls_off"] = sum("max_lift" in item for item in checks)
    else:
        result["film_sha256"] = sha(FILM)
    save_new(report(frames), result)
    print("DAYBREAK READBACK", result["mode"], len(checks), result["blend_sha256"])


def options(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        nargs="?",
        choices=["create", "sample", "record", "check"],
        default="create",
    )
    parser.add_argument("--frames", action="store_true")
    return parser.parse_args(
        argv[argv.index("--") + 1 :]
        if "--" in argv
        else []
        if "-P" in argv
        else argv[1:]
    )


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    args = options(sys.argv)
    if args.action == "create":
        create(args.frames)
    elif args.action == "record":
        record(args.frames)
    else:
        inspect(args.frames, args.action == "sample")
