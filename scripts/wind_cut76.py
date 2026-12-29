"""Two lightweight Wind at Xiasha edits. Open without the 3D project.

Both contain two original lossless stereo strips and 21 manually cut shots.
The frame edition references signed post PNGs. It has three separate editable
toe responses and never decodes the release. Only relative links are saved.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import frame_edit
import shadow_track
from wind_edit76 import (
    FILM,
    FPS,
    FRESH,
    MIX,
    SCORE,
    SCORE_SHA,
    TITLE,
    TOTAL,
    cues,
    timeline,
)
from wind_sources76 import GAINS

META = Path("data/metadata")
DECISIONS = META / "xiasha76-wind-edl.json"
SOUND = META / "xiasha76-wind-score.json"
PRINT = META / "xiasha76-wind-print.json"
TRAVEL = META / "xiasha76-wind-flight.json"
ART = SCORE.with_name("CREDITS.txt")
FX = SCORE.with_name("风起下沙-拟音.wav")
NOTES = "00 · 剪辑说明与署名"
MUSIC = "配乐 · 风起下沙"
EFFECTS = "环境 · 风与脚步"


def blend(frames):
    return Path("scenes") / (
        "xiasha76-cut-wind" + ("-frames" if frames else "") + ".blend"
    )


def report(frames):
    return META / ("xiasha76-wind-" + ("frames" if frames else "editor") + ".json")


def samples(frames):
    return Path("scratch/xiasha76-wind-validation") / ("frames" if frames else "editor")


def stops():
    return sorted(
        set(cues().values())
        | {
            i
            for t in timeline()
            for i in (t.start, (t.start + t.stop - 1) // 2, t.stop - 1)
        }
        | {timeline()[14].film_index(57437)}
    )


def marker(t):
    return t.camera.split()[0] + " · " + t.origin["section"]


def marks():
    m = {marker(t): t.start + 1 for t in timeline()}
    m.update({name: k + 1 for name, k in cues().items() if k + 1 not in m.values()})
    return m


def sound_inputs():
    data = frame_edit.read(SOUND)
    assert data["audio"][0]["sha256"] == SCORE_SHA and data["audio"][1]["file"] == str(
        MIX
    )
    return [(MUSIC, SCORE, SCORE_SHA), (EFFECTS, FX, data["audio"][2]["sha256"])]


def media(frames, deep=False):
    data = frame_edit.read(DECISIONS)
    assert data["frames"] == TOTAL and data["score_record_sha256"] == frame_edit.sha(
        SOUND
    )
    assert data["scene_sha256"] == frame_edit.read(TRAVEL)["scene_sha256"]
    if frames:
        for t, row in zip(timeline(), data["shots"], strict=True):
            assert (
                row["stage"] == [t.first, t.last]
                and row["camera"] == t.camera
                and row["edit_1based"] == [t.start + 1, t.stop]
            )
            src = Path(row["receipt"])
            assert frame_edit.sha(src) == row["receipt_sha256"]
            clip = frame_edit.read(src)
            digest = hashlib.sha256()
            start = clip["input"]["range"][0]
            for i in range(t.first, t.last + 1):
                frame = clip["frames"][i - start]
                assert frame["frame"] == i
                im = src.parent / f"{i}.png"
                assert (
                    im.is_file() and not im.is_symlink() and im.resolve() == ROOT / im
                )
                if deep:
                    assert frame_edit.sha(im) == frame["sha256"]
                digest.update(bytes.fromhex(frame["sha256"]))
            assert digest.hexdigest() == row["images_digest"]
    else:
        movie = frame_edit.read(PRINT)
        assert movie["edl_sha256"] == frame_edit.sha(DECISIONS)
        assert movie["sha256"] == frame_edit.sha(FILM)
    return data


def create(frames):
    import bpy
    import cutting_room as room

    out = blend(frames)
    data = media(frames)
    assert not out.exists() and not out.is_symlink()
    s, seq = room.initialise(1920, TOTAL)
    s.name = "风起下沙 · " + ("无损原图" if frames else "放映剪辑")
    s.render.filepath = "//../output/wind-edit-"
    s.render.dither_intensity = 0
    s.render.compositor_device = "CPU"
    s.render.compositor_precision = "FULL"
    s["wind_method"] = "images" if frames else "movie"
    s["source_sha256"] = frame_edit.sha(DECISIONS)
    s["campus_sha256"] = data["scene_sha256"]
    for i, name in enumerate(
        (
            "配乐",
            "校园与动作",
            "原图" if frames else "放映画面",
            "树荫 · 可关闭" if frames else "留空",
        ),
        1,
    ):
        seq.channels[i].name = name
    guide = bpy.data.texts.new(NOTES)
    guide.write(
        f"{TITLE}　/　24 fps　/　96 秒\n\n"
        "第 1 轨为完整配乐，第 2 轨为环境和动作声。两轨均已嵌入，可以分别调整音量。\n"
        "第 3 轨是画面。首列从 1 开始，是本文件的帧号。第二列为校园原始帧。\n"
        "三维中请用相机名配合源帧复核。W 表示独立重拍，相邻镜头的校园时钟可能重叠。\n"
    )
    guide.write(
        (
            "第 4 轨在 W06、D08 和 D15 有暗部曲线。关闭这一轨可查看未提亮原图。\n"
            "曲线按显示 RGB 连续计算，正式影片在 8 位电视亮度码值上舍入。\n"
        )
        if frames
        else "素材已压缩，暗部处理已印在画面上。请保留 output 下的相对路径。\n"
    )
    for name, i in marks().items():
        s.timeline_markers.new(name, frame=i)
    for t, item in zip(timeline(), data["shots"], strict=True):
        guide.write(
            f"{t.start + 1:04d}–{t.stop:04d}　{t.first}–{t.last}　{marker(t)}\n"
        )
        if frames:
            folder = Path(item["receipt"]).parent
            strip = seq.strips.new_image(
                marker(t),
                str((folder / f"{t.first}.png").resolve()),
                2,
                t.start + 1,
                fit_method="ORIGINAL",
            )
            for i in range(t.first + 1, t.last + 1):
                strip.elements.append(f"{i}.png")
            strip.directory = room.relative(folder.resolve(), out.parent) + "/"
            if item["shadow_gain"]:
                fx = shadow_track.grade(
                    seq, strip, "树荫 · " + t.camera, item["shadow_gain"]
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
        strip.blend_type = "REPLACE"
        strip.color_tag = "COLOR_0" + (
            "3"
            if t.number in FRESH
            else "1"
            if t.number == 17
            else "6"
            if t.number >= 18
            else "5"
        )
        strip.select = False
        assert strip.channel == 3 and strip.duration == t.size
    for n, (name, path, ref) in enumerate(sound_inputs(), 1):
        assert frame_edit.sha(path) == ref
        strip = seq.strips.new_sound(name, str(path.resolve()), n, 1)
        strip.sound.name = name
        strip.color_tag = "COLOR_0" + str(n + 3)
        strip.select = False
        assert strip.duration == TOTAL and strip.channel == n
    bpy.ops.file.pack_all()
    for name, path, ref in sound_inputs():
        sound = seq.strips[name].sound
        assert hashlib.sha256(sound.packed_file.data).hexdigest() == ref
        sound.filepath = room.relative(path.resolve(), out.parent)
    guide.write("\n" + ART.read_text())
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(out.resolve()), compress=True, relative_remap=False
    )
    print("WIND CUT", out, frame_edit.sha(out))


def inspect(frames, render):
    import bpy
    import cutting_room as room

    out = blend(frames)
    assert Path(bpy.data.filepath).resolve() == out.resolve()
    s = bpy.context.scene
    data = media(frames)
    assert (
        s["wind_method"] == ("images" if frames else "movie")
        and s["campus_sha256"] == data["scene_sha256"]
    )
    assert s["source_sha256"] == frame_edit.sha(DECISIONS)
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
    assert ART.read_text() in bpy.data.texts[NOTES].as_string()
    assert {m.name: m.frame for m in s.timeline_markers} == marks()
    seq = s.sequence_editor
    assert len(seq.strips) == (23 + len(GAINS) if frames else 23) and not any(
        c.mute for c in seq.strips
    )
    for i, (name, path, ref) in enumerate(sound_inputs(), 1):
        sound = seq.strips[name]
        assert (
            sound.channel == i
            and sound.type == "SOUND"
            and sound.duration == TOTAL
            and sound.content_start == 1
        )
        assert (
            not sound.left_handle_offset
            and sound.volume == 1
            and sound.sound.filepath == room.relative(path.resolve(), out.parent)
        )
        assert hashlib.sha256(sound.sound.packed_file.data).hexdigest() == ref
    for t, item in zip(timeline(), data["shots"], strict=True):
        strip = seq.strips[marker(t)]
        assert (
            strip.channel == 3
            and strip.duration == t.size
            and strip.content_start + strip.left_handle_offset == t.start + 1
        )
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
            src = Path(item["receipt"]).parent
            assert (
                strip.type == "IMAGE"
                and strip.directory == room.relative(src.resolve(), out.parent) + "/"
            )
            assert [x.filename for x in strip.elements] == [
                f"{i}.png" for i in range(t.first, t.last + 1)
            ]
            if item["shadow_gain"]:
                fx = seq.strips["树荫 · " + t.camera]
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
        assert frame_edit.sha(out) == frame_edit.read(report(frames))["blend_sha256"]
        print("WIND CUT VERIFIED", out)
        return
    dest = samples(frames)
    dest.mkdir(parents=True)
    s.render.image_settings.media_type = "IMAGE"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 10
    for off in range(2 if frames else 1):
        seq.channels[4].mute = bool(off)
        for index in stops():
            if off and not any(
                t.number in GAINS and t.start <= index < t.stop for t in timeline()
            ):
                continue
            s.frame_set(index + 1)
            path = dest / (("original-" if off else "") + str(index + 1) + ".png")
            s.render.filepath = str(path.resolve())
            assert (
                bpy.ops.render.render(write_still=True) == {"FINISHED"}
                and path.exists()
            )
    print("WIND SAMPLES", len(list(dest.glob("*.png"))))


def check_picture(movie, size, count, folder, positions):
    import inspect_edit
    import numpy as np

    # Read a small neighbourhood around each independent Blender selection.
    nearby = {}
    needed = {i + d for i in positions for d in (-1, 0, 1)}
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "3",
        "-i",
        movie,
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
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(count):
            block = proc.stdout.read(480 * 270 * 3)
            assert len(block) == 480 * 270 * 3
            if i in needed:
                nearby[i] = np.frombuffer(block, np.uint8).reshape(270, 480, 3)
        assert not proc.stdout.read(1) and proc.wait() == 0
    checks = []
    for i in positions:
        p = folder / f"{i + 1}.png"
        inspect_edit.native(p, size)
        val = inspect_edit.sample(p, frame_edit.sha(p))
        error = {
            j: inspect_edit.difference(val, nearby[j])
            for j in range(i - 1, i + 2)
            if j in nearby
        }
        ref = error.pop(i)
        assert ref < min(5.0, *error.values()), (i, ref, error)
        checks.append(
            {"edit_frame": i + 1, "mae": ref, "nearest_other": min(error.values())}
        )
    return checks


def sample_frames(data):
    answers = []
    for i in stops():
        item = next(
            r
            for r in data["shots"]
            if r["edit_1based"][0] <= i + 1 <= r["edit_1based"][1]
        )
        j = item["stage"][0] + i + 1 - item["edit_1based"][0]
        src = Path(item["receipt"]).parent / f"{j}.png"
        grade = item["shadow_gain"]
        value = frame_edit.compare(samples(True) / f"{i + 1}.png", src, grade)
        if grade:
            assert frame_edit.compare(
                samples(True) / f"original-{i + 1}.png", src, None
            ) == {"exact": True}
        answers.append({"edit_frame": i + 1, "stage_frame": j, **value})
    return answers


def record(frames):
    data = media(frames, True)
    checks = (
        sample_frames(data)
        if frames
        else check_picture(FILM, (1920, 1080), TOTAL, samples(False), stops())
    )
    doc = {
        "revision": "xiasha76-wind",
        "frames": TOTAL,
        "shots": 21,
        "blend": str(blend(frames)),
        "blend_sha256": frame_edit.sha(blend(frames)),
        "edl_sha256": frame_edit.sha(DECISIONS),
        "stems": {key: h for key, _, h in sound_inputs()},
        "samples": checks,
    }
    if frames:
        doc.update(controls_off=sum("max_lift" in i for i in checks))
    else:
        doc.update(film_sha256=frame_edit.sha(FILM))
    if report(frames).exists():
        assert frame_edit.read(report(frames)) == doc
    else:
        with report(frames).open("x") as f:
            f.write(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    print("WIND CUT SAMPLES", len(checks), doc["blend_sha256"])


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["create", "sample", "record", "check"])
    parser.add_argument("--frames", action="store_true")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    )
    if args.action == "create":
        create(args.frames)
    elif args.action == "record":
        record(args.frames)
    else:
        inspect(args.frames, args.action == "sample")
