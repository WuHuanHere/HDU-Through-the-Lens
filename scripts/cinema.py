"""Native cameras, exposure keys and a moving, world-space wave field. No drivers."""

from math import cos, pi, sin

import bpy
from feature import FIRST, FPS, LAST, edit
from mathutils import Vector
from weather import apply


def linear(owner):
    """Do not rely on the interactive user's preferences in a background render."""
    anim = owner.animation_data
    curves = anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    for f in curves:
        for point in f.keyframe_points:
            point.interpolation = "LINEAR"
        f.update()


def water(s):
    """Two advected ripple scales with independent rates and directions.

    TexCoord reads a shared Empty transform so that the lake and pools
    animate in Cycles without updating every material graph each frame.
    """
    col = bpy.data.collections.new("80d · 风生水面 | Ripples")
    s.collection.children.link(col)
    controllers = []
    for label, vx, vy in (("Breeze", 0.142, 0.271), ("Capillary waves", -0.037, 0.092)):
        wind = bpy.data.objects.new("水波 · " + label, None)
        col.objects.link(wind)
        wind.empty_display_type = "SINGLE_ARROW"
        wind.empty_display_size = 0.48
        wind["speed_xy_mps"] = [vx, vy]
        for frame in (1, FIRST, LAST):
            t = (frame - FIRST) / FPS
            wind.location = (vx * t, vy * t, 0)
            wind.keyframe_insert("location", frame=frame)
        linear(wind)
        controllers.append(wind.name)
        for name in ("lake", "water", "pool"):
            mat = bpy.data.materials.get(name)
            if not mat:
                continue
            t = mat.node_tree
            node = t.nodes.get(label)
            assert node
            target = node.inputs["Vector"]
            if label == "Breeze":
                target = target.links[0].from_node.inputs[0]
            coord = t.nodes.new("ShaderNodeTexCoord")
            coord.location = (-2164, 695 if label == "Breeze" else 252)
            coord.object = wind
            coord.label = wind.name
            t.links.new(coord.outputs["Object"], target)
    s["wave_controls"] = controllers


def install(s, camera):
    assert "feature_start" not in s
    s["feature_start"] = FIRST
    s["feature_end"] = LAST
    s["feature_title"] = "HDU Through the Lens"
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    water(s)
    # The first twilight key should never bleed into either walking take.
    apply(s, "sun", FIRST - 1)
    for shot in edit():
        a, b = shot["first"], shot["last"]
        p, q = Vector(shot["entry"]), Vector(shot["exit"])
        u, v = Vector(shot["start_target"]), Vector(shot["end_target"])
        cam = camera(shot["name"], p, u, shot["lens"])
        cam["weather"] = shot["weather"]
        cam["section"] = shot["section"]
        cam["cut_in"], cam["cut_out"] = a, b
        s.timeline_markers.new(cam.name + " · " + shot["section"], frame=a).camera = cam
        dof = cam.data.dof
        dof.use_dof = True
        dof.aperture_blades = 9
        dof.aperture_fstop = shot["fstop"]
        walking = cam.name == "F04 Crossing"
        key_times = sorted({a, b, *range(a, b, 3 if walking else 10)})
        for frame in key_times:
            t = (frame - a) / (b - a)
            # Keep velocity across an edit. Mild shoulders ease a slider at both ends.
            r = t if walking else t - 0.078 * sin(2 * pi * t) / (2 * pi)
            here = p.lerp(q, r)
            aim = u.lerp(v, r)
            if walking:
                theta = (frame - a) * 2 * pi / 25.28
                here.x += 0.018 * sin(theta)
                here.z += 0.013 * cos(theta * 2)
                aim.z += 0.022 * cos(theta * 2 - 0.47)
            ray = aim - here
            cam.location = here
            cam.rotation_euler = ray.to_track_quat("-Z", "Y").to_euler("XYZ", cam.rotation_euler)
            cam.keyframe_insert("location", frame=frame)
            cam.keyframe_insert("rotation_euler", frame=frame)
            dof.focus_distance = ray.length
            dof.keyframe_insert("focus_distance", frame=frame)
        linear(cam)
        linear(cam.data)
        for frame in [a, b]:
            apply(s, shot["weather"], frame)
    s.frame_end = LAST
    s.frame_start = FIRST
    s.frame_set(FIRST)
    assert s.camera.name == "F01 Dawn"
    print("FEATURE", s.frame_start, s.frame_end, flush=True)
