"""Install the edition 66 FPV cut into a shared Blender scene.

This module only builds cameras and native keyframes. Geometry stays shared with
both the walk-through and the film. The optical-axis roll is intentionally
small and ramps through each shot so the FPV feeling comes from flight path and
parallax as well as the camera pose.
"""
from math import pi, sin

import bpy
from mathutils import Quaternion, Vector

from feature66 import FIRST, FPS, LAST, edit
from weather import apply


def _linear(owner):
    anim = owner.animation_data
    if not anim:
        return
    action = anim.action
    if not action or not action.layers:
        return
    curves = action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    for curve in curves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
        curve.update()


def _collection(scene):
    name = "90 · FPV 66 Cameras"
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col


def _camera(col, name, lens):
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_start = 0.065
    data.clip_end = 6500
    data.dof.use_dof = True
    cam = bpy.data.objects.new(name, data)
    col.objects.link(cam)
    return cam


def install(scene):
    if scene.get("feature66_start") == FIRST and scene.get("feature66_end") == LAST:
        # The script is idempotent when a failed Blender invocation is rerun.
        for marker in list(scene.timeline_markers):
            if marker.name.startswith("D66 "):
                scene.timeline_markers.remove(marker)
        for obj in list(bpy.data.objects):
            if obj.name.startswith("D66 "):
                bpy.data.objects.remove(obj, do_unlink=True)

    col = _collection(scene)
    scene["feature66_start"] = FIRST
    scene["feature66_end"] = LAST
    scene["feature66_title"] = "HDU Through the Lens · FPV 66"
    scene["feature66_fps"] = FPS
    scene["feature66_shutter"] = 0.38

    # Keep the old film and walk ranges addressable while the new edit lives in
    # its own frame range and marker namespace.
    first = FIRST
    for shot in edit():
        a, b = shot["first"], shot["last"]
        name = shot["name"]
        cam = _camera(col, name, shot["lens"])
        cam["feature66"] = True
        cam["weather"] = shot["weather"]
        cam["section"] = shot["section"]
        cam["cut_in"], cam["cut_out"] = a, b
        cam["fpv_roll_rad"] = shot["roll"]
        cam.data.dof.aperture_fstop = shot["fstop"]
        cam.data.dof.aperture_blades = 9
        scene.timeline_markers.new("D66 " + name + " · " + shot["section"], frame=a).camera = cam

        p, q = Vector(shot["entry"]), Vector(shot["exit"])
        u, v = Vector(shot["start_target"]), Vector(shot["end_target"])
        # A key every 3 frames keeps the high-speed sections smooth at 24 fps.
        step = 3 if (b - a) <= 96 else 4
        for frame in sorted({a, b, *range(a, b + 1, step)}):
            t = (frame - a) / max(1, b - a)
            here = p.lerp(q, t)
            aim = u.lerp(v, t)
            # A restrained shoulder movement avoids a perfectly robotic rail.
            if (b - a) <= 96:
                here.z += 0.06 * sin(2 * pi * t)
                aim.z += 0.035 * sin(2 * pi * t + 0.4)
            ray = aim - here
            track = ray.to_track_quat("-Z", "Y")
            roll = shot["roll"] * sin(pi * t)
            cam.location = here
            cam.rotation_euler = (track @ Quaternion((0, 0, 1), roll)).to_euler()
            cam.data.dof.focus_distance = max(0.1, ray.length)
            cam.keyframe_insert("location", frame=frame)
            cam.keyframe_insert("rotation_euler", frame=frame)
            cam.data.dof.keyframe_insert("focus_distance", frame=frame)
        _linear(cam)
        _linear(cam.data)
        # Weather is keyed at cut boundaries so a background render sees the
        # same lighting state even when it starts in the middle of the edit.
        apply(scene, shot["weather"], a)
        apply(scene, shot["weather"], b)
        first = b + 1

    scene.frame_start = FIRST
    scene.frame_end = LAST
    scene.frame_set(FIRST)
    scene.camera = bpy.data.objects["DGateDive"]
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.38
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 66066
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    print("FEATURE66", FIRST, LAST, len(list(edit())), flush=True)
