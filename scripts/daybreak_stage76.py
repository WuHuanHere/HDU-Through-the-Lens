"""New pickup cameras in the same 3D campus with continuous motion and real focus."""

import json
import sys
from math import degrees, dist
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bpy
import daybreak_edit76 as ed
from cinema import linear
from mathutils import Quaternion, Vector
from wind_stage76 import open_stage as open_base
from wind_stage76 import sha

GROUP = "向光跑去 · 补拍机位"


def orientation(t, frame):
    p, q, roll = ed.pose(t, frame)
    ray = Vector(q) - Vector(p)
    return (
        Vector(p),
        ray.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), roll),
        ed.focus(t, frame, ray.length),
        roll,
    )


def check_spine(s):
    site = json.loads(s["wenyi_bays"])
    assert site["axis"] == "w855691224" and abs(site["pitch"] - ed.PITCH) < 1e-7
    assert len(site["spine"]) == ed.BAYS + 1
    assert all(dist(pt, ed.station(i)) < 1e-6 for i, pt in enumerate(site["spine"]))


def add_cameras(s):
    check_spine(s)
    assert sha(ed.BASE) == ed.SHA
    group = bpy.data.collections.new(GROUP)
    s.collection.children.link(group)
    for t in ed.pickups():
        original = s.objects[t.origin["name"]]
        assert (
            t.camera not in bpy.data.objects
            and not original.parent
            and not original.constraints
        )
        optics = original.data.copy()
        optics.animation_data_clear()
        optics.name = t.camera + " · 光学"
        focal, aperture, note = ed.OPTICS[t.key]
        optics.lens = focal
        optics.dof.use_dof = True
        optics.dof.focus_object = None
        optics.dof.aperture_fstop = aperture
        cam = bpy.data.objects.new(t.camera, optics)
        group.objects.link(cam)
        cam.rotation_mode = "QUATERNION"
        for k, v in {
            "daybreak": t.key,
            "note": note,
            "section": t.section,
            "weather": t.light,
            "cut_in": t.first,
            "cut_out": t.last,
            "edit_in": t.start + 1,
            "edit_out": t.stop,
        }.items():
            cam[k] = v
        prior = None
        for f in range(t.first - 1, t.last + 2):
            p, r, d, _ = orientation(t, f)
            if prior is not None:
                if prior.dot(r) < 0:
                    r.negate()
                assert degrees(prior.rotation_difference(r).angle) < 1.5
            cam.location = p
            cam.rotation_quaternion = r
            optics.dof.focus_distance = d
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_quaternion", frame=f)
            optics.dof.keyframe_insert("focus_distance", frame=f)
            prior = r
        linear(cam)
        linear(optics)
        print(
            "PHOTOGRAPH",
            t.camera,
            t.first,
            t.last,
            optics.sensor_width,
            optics.clip_start,
            flush=True,
        )


def mark(s):
    for m in list(s.timeline_markers):
        if m.camera:
            s.timeline_markers.remove(m)
    for t in ed.pickups():
        s.timeline_markers.new(t.camera, frame=t.first).camera = s.objects[t.camera]
    s.render.image_settings.color_depth = "8"


def create():
    import daybreak_sequence76 as seq
    import wind_stage76 as base

    assert not ed.SCENE.exists() and not ed.SCENE.is_symlink()
    s = open_base()
    count = len(s.objects)
    add_cameras(s)
    assert len(s.objects) == count + len(ed.pickups())
    s.frame_set(ed.FIRST)
    edit = bpy.data.scenes.new(ed.LABEL)
    edit["campus"] = s.name
    edit["objects_before_pickups"] = count
    edit.use_fake_user = True
    tracks = seq.setup(edit, "SCENE")
    for t in ed.timeline():
        offset = t.first - ed.FIRST
        clip = tracks.strips.new_scene(seq.strip_name(t), s, 3, t.start + 1 - offset)
        clip.scene_input = "CAMERA"
        clip.scene_camera = s.objects[t.camera]
        clip.left_handle_offset = offset
        clip.right_handle_offset = ed.TOTAL - offset - t.size
        seq.style(clip, t)
    seq.write_notes("SCENE")
    edit.frame_set(1)
    seq.inspect(edit, "SCENE")
    base.check_stage(s)
    assert bpy.context.scene == s and s.camera.name == ed.SHOTS[0]["name"]
    assert bpy.ops.wm.save_as_mainfile(
        filepath=str(ed.SCENE.resolve()), compress=True, relative_remap=False
    ) == {"FINISHED"}
    print("DAYBREAK SAVED", ed.SCENE, sha(ed.SCENE), flush=True)


def open_stage():
    import daybreak_sequence76 as seq
    import wind_stage76 as base

    assert Path(bpy.data.filepath).resolve() == ed.SCENE.resolve()
    assert len(bpy.data.scenes) == 3
    edit = bpy.data.scenes[ed.LABEL]
    s = bpy.data.scenes[edit["campus"]]
    check_spine(s)
    assert s == bpy.context.scene and s.frame_current == ed.FIRST
    assert not edit.objects and len(s.objects) == edit["objects_before_pickups"] + len(
        ed.pickups()
    )
    assert sorted(c.name for c in bpy.data.collections[GROUP].objects) == sorted(
        t.camera for t in ed.pickups()
    )
    assert s.camera.name == ed.SHOTS[0]["name"]
    base.check_stage(s)
    base.inspect_clips(bpy.data.scenes[base.LABEL], s)
    clips = seq.inspect(edit, "SCENE")
    for t, clip in zip(ed.timeline(), clips, strict=True):
        assert (
            clip.scene == s
            and clip.scene_input == "CAMERA"
            and clip.scene_camera == s.objects[t.camera]
        )
        assert clip.content_start == t.start + 1 - (t.first - ed.FIRST)
        assert (
            clip.content_duration == ed.TOTAL
            and clip.left_handle_offset == t.first - ed.FIRST
        )
    return s


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT and bpy.app.background
    mode = sys.argv[sys.argv.index("--") + 1]
    if mode == "create":
        create()
    elif mode == "inspect":
        print("DAYBREAK STAGE CHECKED", open_stage().name, sha(ed.SCENE), flush=True)
    else:
        raise ValueError(mode)
