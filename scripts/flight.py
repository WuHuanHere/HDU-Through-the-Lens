"""Build a single, optically banked edit. Keep a shutter handle on either side of each cut."""

from math import degrees

from cinema import linear
from flight_edit import FIRST, FPS, LAST
from mathutils import Quaternion, Vector
from weather import apply


def settings(s):
    s.render.use_motion_blur = True
    s.render.motion_blur_position = "CENTER"
    s.render.motion_blur_shutter = 0.44
    s.render.fps = FPS
    s.render.fps_base = 1
    s.render.use_sequencer = False
    s.cycles.seed = 68068 if s["edition"] >= 68 else 66066
    if s["edition"] >= 70:
        s.cycles.seed = 70070
        s.cycles.sampling_pattern = "BLUE_NOISE"
        s.cycles.caustics_reflective = False
        s.cycles.caustics_refractive = False
    s.cycles.use_animated_seed = False
    s.cycles.use_adaptive_sampling = False
    s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    s.cycles.filter_width = 1.83
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    s.cycles.denoising_prefilter = "ACCURATE"
    s.cycles.denoising_quality = "HIGH"


def install(s, camera):
    assert "flight_start" not in s
    s["flight_start"] = FIRST
    s["flight_end"] = LAST
    if s["edition"] == 67:
        s["feature_start"] = FIRST
        s["feature_end"] = LAST
        s["feature_title"] = "风起下沙 · HDU Through the Lens"
    s["flight_title"] = "风起下沙 · HDU Through the Lens"
    if s["edition"] >= 70:
        from campus_edit import NAME, edit, pose
        if s["edition"] == 76:
            from axis_edit import edit, pose

        s["flight_title"] = NAME
    else:
        from flight_edit import edit, pose
    settings(s)
    for name in s["wave_controls"]:
        ctrl = s.objects[name]
        vx, vy = ctrl["speed_xy_mps"]
        for frame in (FIRST - 1, FIRST, LAST, LAST + 1):
            t = (frame - FIRST) / FPS
            ctrl.location = (vx * t, vy * t, 0)
            ctrl.keyframe_insert("location", frame=frame)
        linear(ctrl)
    # Let the preceding edit end at night. No reverse drift into the earlier walks.
    apply(s, "sun", FIRST - 1)
    for shot in edit():
        a, b = shot["first"], shot["last"]
        cam = camera(shot["name"], shot["entry"], shot["start_target"], shot["lens"])
        for key in ("section", "weather", "beats"):
            cam[key] = shot[key]
        cam["flight"] = True
        cam["cut_in"] = a
        cam["cut_out"] = b
        if s["edition"] == 76 and shot["weather"] == "seasons":
            cam["route_note"] = "教学区中轴 → 三省问天柱间 → 读书园 → 图书馆"
        cam.rotation_mode = "QUATERNION"
        cam.data.clip_start = 0.038
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = shot["fstop"]
        cam.data.dof.aperture_blades = 9
        s.timeline_markers.new(shot["name"] + " · " + shot["section"], frame=a).camera = cam
        previous = None
        # Key every frame, including tangent extensions on both ends. Never interpolate
        # an Euler angle through +/- pi, or a quaternion along the longer arc.
        for frame in range(a - 1, b + 2):
            p, q, bank = pose(shot, frame)
            ray = Vector(q) - Vector(p)
            rot = ray.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), bank)
            if previous is not None:
                if previous.dot(rot) < 0:
                    rot.negate()
                assert degrees(previous.rotation_difference(rot).angle) < 2.5, (shot["name"], frame)
            previous = rot
            cam.location = p
            cam.rotation_quaternion = rot
            cam.data.dof.focus_distance = ray.length
            cam.keyframe_insert("location", frame=frame)
            cam.keyframe_insert("rotation_quaternion", frame=frame)
            cam.data.dof.keyframe_insert("focus_distance", frame=frame)
        linear(cam)
        linear(cam.data)
        for frame in (range(a,b+1) if shot["weather"]=="seasons" else (a,b)):
            apply(s, shot["weather"], frame)
    s.frame_end = LAST
    s.frame_start = FIRST
    s.frame_set(FIRST)
    assert s.camera.name == next(edit())["name"]
    print("FLIGHT", FIRST, LAST, s.camera.name, flush=True)
