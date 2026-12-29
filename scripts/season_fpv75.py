"""Create the xiasha75 four-season FPV revision from the saved 74 master.

The rest of the film stays byte-for-byte in the same editable campus. D13 is
rewritten as one low flight along the campus's central north-south promenade,
leaving the library apron, passing the reading grove and the San Sheng Wen Tian
plaza, then dropping between the red-brick teaching blocks before a final rise
back toward the main axis. The seasonal controller remains the scene's existing
calendar, so the trees, buildings, snow and daylight change together.
"""

from math import acos, degrees, sin, pi
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
START, END = 57153, 57344


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def catmull(points, t):
    if t <= 0:
        return Vector(points[0])
    if t >= 1:
        return Vector(points[-1])
    n = len(points) - 1
    q = min(n - 1, int(t * n))
    u = smooth(t * n - q)
    p0 = Vector(points[max(0, q - 1)])
    p1 = Vector(points[q])
    p2 = Vector(points[q + 1])
    p3 = Vector(points[min(n, q + 2)])
    return 0.5 * (
        (2 * p1)
        + (-p0 + p2) * u
        + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
        + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u
    )


def pose(points, frame):
    t = (frame - START) / (END - START)
    p = catmull(points, t)
    dt = 2.0 / (END - START)
    a = catmull(points, max(0.0, t - dt))
    b = catmull(points, min(1.0, t + dt))
    tangent = (b - a).normalized()
    look = p + tangent * (40.0 + 14.0 * smooth((t - 0.06) / 0.82))
    look.z -= 1.7 - 0.8 * smooth((t - 0.62) / 0.28)
    # Roll into the gentle S bend, then level before the pull-up.
    curvature = (b.y - a.y) / max(1.0, b.x - a.x)
    bank = max(-0.20, min(0.20, curvature * 1.7))
    bank += 0.07 * sin(2 * pi * t) * (1.0 - smooth((t - 0.72) / 0.25))
    return p, look, bank


def linear(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    action = obj.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"


def install(scene):
    cam = scene.objects["D13 Street"]
    # A continuous in-campus route.  It starts at the library apron, stays on
    # the west edge of the central promenade while passing the reading grove
    # and the San Sheng Wen Tian sculpture, then threads the red-brick teaching
    # blocks before rising toward the south axis.  The offset is deliberate so
    # the flight reads the landmarks in profile and does not clip the central
    # sculpture or the library steps.
    points = [
        (18.0, 510.0, 10.5),
        (1.0, 475.0, 9.5),
        (0.0, 425.0, 12.0),
        (0.0, 375.0, 15.0),
        (-30.0, 350.0, 16.0),
        (-30.0, 300.0, 16.0),
        (34.0, 260.0, 16.0),
        (34.0, 215.0, 14.0),
        (0.0, 150.0, 10.0),
        (8.0, 95.0, 14.0),
    ]
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.rotation_mode = "QUATERNION"
    cam.data.clip_start = 0.038
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 4.8
    previous = None
    for frame in range(START - 1, END + 2):
        p, q, bank = pose(points, frame)
        ray = q - p
        rot = ray.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), bank)
        if previous is not None and previous.dot(rot) < 0:
            rot.negate()
        previous = rot
        cam.location = p
        cam.rotation_quaternion = rot
        cam.data.dof.focus_distance = ray.length
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_quaternion", frame=frame)
        cam.data.dof.keyframe_insert("focus_distance", frame=frame)
    linear(cam)
    linear(cam.data)
    cam["section"] = "校内主轴 · 四季 FPV 穿越"
    cam["fpv_seasons"] = True
    cam["route_note"] = "校内主轴高速穿越图书馆前、读书园、三省问天与红砖教学区"
    scene["revision"] = "xiasha75"
    scene["edition"] = 75
    scene["flight_title"] = "逐光 · HDU Through the Lens · xiasha75"
    scene["season_fpv"] = "D13"
    scene.frame_set(START)
    scene.camera = cam
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "scenes/xiasha75.blend"))
    print("SEASON FPV 75", START, END, "saved", flush=True)


install(bpy.context.scene)
