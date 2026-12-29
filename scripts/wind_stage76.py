"""Four new cameras, a new scene-strip edit, the one original 3D campus.

Run in Blender on an unmodified xiasha76.blend, or inspect on a fresh open.
The scene strip clock maps output 1..2304 to consecutive source stage times.
The original rig, animation, weather controls and 21 camera markers survive.
"""

import hashlib
import json
import sys
from math import degrees
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bpy
from cinema import linear
from mathutils import Quaternion, Vector
from wind_edit76 import (
    BASE,
    FIRST,
    FPS,
    FRESH,
    LABEL,
    LAST,
    SCENE,
    SCORE,
    SCORE_SHA,
    SHA,
    SHOTS,
    TITLE,
    TOTAL,
    cues,
    pose,
    timeline,
)

FOLEY = SCORE.with_name("风起下沙-拟音.wav")
CREDITS = SCORE.with_name("CREDITS.txt")
STEMS = [
    ("配乐 · 风起下沙", SCORE, SCORE_SHA),
    (
        "环境 · 风与脚步",
        FOLEY,
        "6a8315bce7e5aede67424db2c1043114394628c0f7c25772e807dd30fb40d671",
    ),
]
NOTE = "00 · 风起下沙 · 编辑指南"
TRIMS = {
    6: "贴水，让水声先到半步",
    10: "林下自习，留出翻页",
    11: "书页展开，接门楣",
    16: "体育馆下降，接入弯",
}
CAMERAS = "风起下沙 · 四台新相机"
REPORT = Path("data/metadata/xiasha76-wind-flight.json")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_stage(s):
    assert s["revision"] == "xiasha76" and s["edition"] == 76
    assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (
        FIRST,
        LAST,
        FPS,
        1,
    )
    assert (
        s.render.engine == "CYCLES"
        and not s.render.use_sequencer
        and not s.render.use_stamp
    )
    assert s.render.use_compositing and s.compositing_node_group
    assert s.render.use_motion_blur and abs(s.render.motion_blur_shutter - 0.44) < 1e-6
    assert (
        s.render.motion_blur_position == "CENTER"
        and s.render.resolution_percentage == 100
    )
    c = s.cycles
    assert c.samples == 96 and c.seed == 70070 and c.sampling_pattern == "BLUE_NOISE"
    assert not c.use_adaptive_sampling and not c.use_animated_seed
    assert c.use_denoising and c.denoiser == "OPENIMAGEDENOISE"
    assert c.denoising_input_passes == "RGB_ALBEDO_NORMAL"
    assert c.denoising_prefilter == "ACCURATE" and c.denoising_quality == "HIGH"
    assert not c.caustics_reflective and not c.caustics_refractive
    assert not s["sunflowers"]
    assert all(i.packed_file for i in bpy.data.images if i.source == "FILE")
    assert all(f.packed_file or f.filepath == "<builtin>" for f in bpy.data.fonts)
    assert sorted(
        (m.frame, m.camera.name)
        for m in s.timeline_markers
        if m.camera and FIRST <= m.frame <= LAST
    ) == [(x["first"], x["name"]) for x in SHOTS]
    assert len([o for o in s.objects if o.get("flight")]) == 21


def orientation(take, frame):
    p, q, bank = pose(take, frame)
    ray = Vector(q) - Vector(p)
    rot = ray.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), bank)
    return Vector(p), rot, ray.length, bank


def install(s, t, group):
    original = s.objects[t.origin["name"]]
    assert (
        t.camera not in bpy.data.objects
        and not original.parent
        and not original.constraints
    )
    optics = original.data.copy()
    optics.animation_data_clear()
    optics.name = t.camera + " · 光学"
    cam = bpy.data.objects.new(t.camera, optics)
    group.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    cam["wind_take"] = t.number
    cam["section"] = t.origin["section"]
    cam["weather"] = t.origin["weather"]
    cam["cut_in"] = t.first
    cam["cut_out"] = t.last
    cam["edit_in"] = t.start + 1
    cam["edit_out"] = t.stop
    cam["note"] = TRIMS[t.number]
    prior = None
    for frame in range(t.first - 1, t.last + 2):
        p, rot, length, _ = orientation(t, frame)
        if prior is not None:
            if prior.dot(rot) < 0:
                rot.negate()
            assert degrees(prior.rotation_difference(rot).angle) < 2.5
        cam.location = p
        cam.rotation_quaternion = rot
        cam.data.dof.focus_distance = length
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_quaternion", frame=frame)
        cam.data.dof.keyframe_insert("focus_distance", frame=frame)
        prior = rot
    linear(cam)
    linear(cam.data)
    print("CAMERA", cam.name, t.first, t.last, flush=True)


def title(t):
    return t.camera.split()[0] + " · " + t.origin["section"]


def markers():
    result = {title(t): t.start + 1 for t in timeline()}
    result.update({k: i + 1 for k, i in cues().items() if i + 1 not in result.values()})
    return result


def setup(s):
    s.frame_start, s.frame_end = 1, TOTAL
    r = s.render
    r.fps, r.fps_base = FPS, 1
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.use_sequencer = True
    r.use_compositing = False
    r.use_stamp = False
    r.use_overwrite = False
    r.filepath = "//../output/wind-workprint-"
    s.sync_mode = "AUDIO_SYNC"
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    s.view_settings.gamma = 1
    s["wind_base"] = SHA
    s["wind_title"] = TITLE
    seq = s.sequence_editor_create()
    for n, name in enumerate(
        ("配乐 · 48 kHz", "环境与动作 · 48 kHz", "三维摄影机 · 24 fps"), 1
    ):
        seq.channels[n].name = name
    for name, frame in markers().items():
        s.timeline_markers.new(name, frame=frame)
    return seq


def sounds(seq):
    for n, (name, path, ref) in enumerate(STEMS, 1):
        assert ref == sha(path)
        sound = seq.strips.new_sound(name, str(path.resolve()), n, 1)
        sound.sound.name = name
        sound.select = False
        sound.color_tag = "COLOR_0" + str(n + 3)
        assert sound.duration == TOTAL and sound.volume == 1
        if hasattr(sound.sound, "pack"):
            sound.sound.pack()
        else:
            bpy.ops.file.pack_all()
        assert (
            sound.sound.packed_file
            and hashlib.sha256(sound.sound.packed_file.data).hexdigest() == ref
        )
        sound.sound.filepath = "//../" + path.as_posix()


def create():
    assert Path(bpy.data.filepath).resolve() == BASE.resolve() and sha(BASE) == SHA
    assert not SCENE.exists() and not SCENE.is_symlink()
    s = bpy.context.scene
    assert len(bpy.data.scenes) == 1
    check_stage(s)
    count = len(s.objects)
    group = bpy.data.collections.new(CAMERAS)
    s.collection.children.link(group)
    for t in timeline():
        if t.number in FRESH:
            install(s, t, group)
    assert len(s.objects) == count + 4
    s.frame_set(FIRST)
    assert s.camera.name == SHOTS[0]["name"]
    ed = bpy.data.scenes.new(LABEL)
    ed["campus"] = s.name
    ed["objects_without_new_cameras"] = count
    ed.use_fake_user = True
    seq = setup(ed)
    sounds(seq)
    text = bpy.data.texts.new(NOTE)
    text.write(
        f"{TITLE}　/　96 秒　24 fps　/　独立剪辑\n\n"
        f"三维校园在「{s.name}」，保留了原版相机标记。切到「{LABEL}」并在视频序列编辑器中看新时间线。\n"
        "轨道 1 是音乐，2 是拟音，均已内嵌。3 上每段画面都指向同一个校园和指定相机。\n"
        "场景条带会重新计算三维画面。实时播放请用独立影片或轻量剪辑。正式片另有镜内降噪与两处暗部曲线。\n"
        "左列为本次剪辑帧，右列为校园源帧。源帧可能重叠，切回校园查看时以条带相机为准。\n"
        "原场景的天气、人物和波纹保留其原始时间。W 是四台新增相机，按每帧位置、旋转和焦点编辑。\n\n"
    )
    for t in timeline():
        offset = t.first - FIRST
        clip = seq.strips.new_scene(title(t), s, 3, t.start + 1 - offset)
        clip.scene_input = "CAMERA"
        clip.scene_camera = s.objects[t.camera]
        clip.left_handle_offset = offset
        clip.right_handle_offset = TOTAL - offset - t.size
        clip.blend_type = "REPLACE"
        clip.color_tag = "COLOR_0" + (
            "3"
            if t.number in FRESH
            else "1"
            if t.number == 17
            else "6"
            if t.number >= 18
            else "5"
        )
        clip.select = False
        assert (
            clip.content_start + clip.left_handle_offset == t.start + 1
            and clip.duration == t.size
            and clip.channel == 3
        )
        text.write(f"{t.start + 1:04d}–{t.stop:04d}　{t.first}–{t.last}　{title(t)}\n")
    text.write("\n" + CREDITS.read_text())
    ed.frame_set(1)
    assert bpy.context.scene == s
    check_stage(s)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(SCENE.absolute()), compress=True, relative_remap=False
    )
    print("WIND STAGE SAVED", SCENE, sha(SCENE), flush=True)


def inspect_clips(ed, s, kind="SCENE"):
    assert ed["wind_base"] == SHA and ed["wind_title"] == TITLE
    assert (ed.frame_start, ed.frame_end, ed.render.fps, ed.render.fps_base) == (
        1,
        TOTAL,
        FPS,
        1,
    )
    assert (
        ed.render.use_sequencer
        and not ed.render.use_stamp
        and not ed.render.use_compositing
    )
    assert {m.name: m.frame for m in ed.timeline_markers} == markers()
    seq = ed.sequence_editor
    clips = sorted(
        [c for c in seq.strips if c.type == kind],
        key=lambda c: c.content_start + c.left_handle_offset,
    )
    assert (
        len(clips) == 21
        and len(seq.strips) == 23
        and not any(c.mute for c in seq.strips)
    )
    for clip, t in zip(clips, timeline(), strict=True):
        assert (
            clip.name,
            clip.content_start + clip.left_handle_offset,
            clip.duration,
            clip.channel,
        ) == (
            title(t),
            t.start + 1,
            t.size,
            3,
        )
        assert clip.blend_type == "REPLACE" and not clip.modifiers
        if kind == "SCENE":
            assert (
                clip.scene == s
                and clip.scene_input == "CAMERA"
                and clip.scene_camera == s.objects[t.camera]
            )
            assert (
                clip.content_duration == TOTAL
                and clip.content_start == t.start + 1 - (t.first - FIRST)
            )
            assert not clip.use_reverse_frames and clip.strobe == 1
    for n, (name, path, ref) in enumerate(STEMS, 1):
        sound = seq.strips[name]
        assert (
            sound.channel == n
            and sound.type == "SOUND"
            and sound.duration == TOTAL
            and sound.content_start == 1
        )
        assert sound.volume == 1 and sound.sound.filepath == "//../" + path.as_posix()
        assert hashlib.sha256(sound.sound.packed_file.data).hexdigest() == ref
    return clips


def open_stage():
    assert Path(bpy.data.filepath).resolve() == SCENE.resolve()
    assert len(bpy.data.scenes) == 2
    ed = bpy.data.scenes[LABEL]
    s = bpy.data.scenes[ed["campus"]]
    assert (
        bpy.context.scene == s
        and s.frame_current == FIRST
        and s.camera.name == SHOTS[0]["name"]
    )
    assert (
        len(s.objects) == ed["objects_without_new_cameras"] + 4 and len(ed.objects) == 0
    )
    assert sorted(cam.name for cam in bpy.data.collections[CAMERAS].objects) == [
        t.camera for t in timeline() if t.number in FRESH
    ]
    check_stage(s)
    assert CREDITS.read_text() in bpy.data.texts[NOTE].as_string()
    inspect_clips(ed, s)
    return s


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    mode = sys.argv[sys.argv.index("--") + 1]
    if mode == "create":
        create()
    elif mode == "inspect":
        s = open_stage()
        info = json.loads(REPORT.read_bytes())
        assert info["scene_sha256"] == sha(SCENE) and not info["issues"]
        print("WIND STAGE CHECKED", s.name, len(s.objects))
    else:
        raise ValueError(mode)
