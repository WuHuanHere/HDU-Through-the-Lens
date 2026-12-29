"""Check map XY and forward direction against actual Blender animation curves.

Run from check_navigation.py on each walkable scene starting at 72. Read both routes
using their own key times and shot positions at every whole frame.
"""

import hashlib
import json
import math
from pathlib import Path

import bpy
from campus_edit import FIRST, edit
from mathutils import Quaternion, Vector
from navigate import frame_location, viewpoints
from route_reader import (
    STILLS,
    WALKS,
    flight_frames,
    pack_walk,
    unpack_walk,
    walking_keys,
)


def channels(cam, path):
    data = cam.animation_data
    bag = data.action.layers[0].strips[0].channelbag(data.action_slot)
    return sorted(
        (c for c in bag.fcurves if c.data_path == path),
        key=lambda c: c.array_index,
    )


def measure(scene):
    walks = {}
    flight = flight_frames(scene["geometry_version"])
    tested = 0
    deviation = turn = 0.0
    chord_error = {}
    interpolation = {}

    def check(frame, point, actual, x, y, z, heading):
        nonlocal tested, deviation, turn
        delta = math.dist(point, (x, y, z))
        angular = abs((heading - actual + 180) % 360 - 180)
        assert delta < 0.001 and angular < 0.005, (frame, delta, angular)
        deviation = max(deviation, delta)
        turn = max(turn, angular)
        tested += 1

    for side, (_, name, start, end) in WALKS.items():
        curve = walking_keys(scene["geometry_version"], side)
        cam = scene.objects[name]
        pos = channels(cam, "location")
        yaw = channels(cam, "rotation_euler")[2]
        interpolation[side] = sorted(
            {key.interpolation for c in (*pos, yaw) for key in c.keyframe_points}
        )
        rows = []
        length = 0.0
        error = 0.0
        idx = 0
        for f in range(start, end + 1):
            while f > curve[idx + 1][0]:
                idx += 1
            a, b = curve[idx : idx + 2]
            t = (f - a[0]) / (b[0] - a[0])
            location = [channel.evaluate(f) for channel in pos]
            actual = -math.degrees(yaw.evaluate(f))
            offset = math.dist(
                location, [a[k] + (b[k] - a[k]) * t for k in range(1, 4)]
            )
            error = max(error, offset)
            if f in (a[0], b[0]):
                assert (
                    offset < 0.0002
                    and abs(actual - (a[4] + (b[4] - a[4]) * t)) < 0.0001
                )
            if rows:
                length += math.dist(location, rows[-1][1:4])
            rows.append([f, *location, actual, length])
        walks[side] = pack_walk(rows)
        chord_error[side] = round(error, 6)
        for expected, saved in zip(rows, unpack_walk(walks[side], side), strict=True):
            check(expected[0], expected[1:4], expected[4], *saved[1:5])

    for shot in edit():
        cam = scene.objects[shot["name"]]
        pos = channels(cam, "location")
        rot = channels(cam, "rotation_quaternion")
        for f in range(shot["first"], shot["last"] + 1):
            row = flight[f - FIRST]
            location = [channel.evaluate(f) for channel in pos]
            q = Quaternion([channel.evaluate(f) for channel in rot])
            ray = q.normalized() @ Vector((0, 0, -1))
            actual = math.degrees(math.atan2(ray.x, ray.y))
            check(f, location, actual, *row[1:5])
    assert tested == 47573
    print(
        "WALK INTERPOLATION",
        interpolation,
        "MAX DIFFERENCE FROM LINEAR M",
        chord_error,
        flush=True,
    )
    print(
        "REPORT TRACKS",
        tested,
        "MAX POSITION M",
        deviation,
        "MAX BEARING DEG",
        turn,
        flush=True,
    )

    return {
        "walks": walks,
        "flight": flight,
        "checked": tested,
        "interpolation": interpolation,
        "max_non_linear_m": chord_error,
        "max_position_error_m": round(deviation, 8),
        "max_bearing_error_deg": round(turn, 8),
    }


def verify_map(scene, export=False):
    version = scene["geometry_version"]
    assert version == f"xiasha{scene['edition']}" and scene["revision"] == version + "-explore"
    report = measure(scene)
    verify_jump(scene)
    path = Path(f"data/metadata/{version}-positions.json")
    if export:
        src = Path(bpy.data.filepath).resolve()
        assert src == Path(f"scenes/{version}-explore.blend").resolve()
        assert not path.exists()
        with src.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        audit = json.loads(
            Path(f"data/metadata/{version}-explore-flight.json").read_text()
        )
        assert digest == audit["scene_sha256"]
        header = {
            "revision": scene["revision"],
            "scene_sha256": digest,
            "fps": scene.render.fps,
            "source": "Local scene. Roads © OpenStreetMap contributors, ODbL 1.0.",
            "walks_format": "Integer deltas per frame from zero: x mm, y mm, clockwise millidegrees from north, path length mm. Z 1.71 m. Start east 1101, west 26001.",
            "flight_format": "Scene frame, x m, y m, z m, bearing deg, distance within shot m. Checked against camera curves.",
        }
        with path.open("x") as output:
            json.dump(
                {**header, **report},
                output,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            )
            output.write("\n")
    elif path.exists():
        saved = json.loads(path.read_text())
        assert saved["revision"] == scene["revision"] and saved["fps"] == scene.render.fps
        with Path(bpy.data.filepath).open("rb") as stream:
            assert saved["scene_sha256"] == hashlib.file_digest(stream, "sha256").hexdigest()
        assert all(saved[k] == report[k] for k in ("walks", "flight", "checked"))


def verify_jump(scene):
    for code in (
        "00001",
        "1100",
        "24654",
        "26000",
        "47717",
        "56000",
        "58305",
        "57693.5",
        "+1101",
    ):
        assert not frame_location(scene, code)
    frames = [f for stops in STILLS.values() for f in stops]
    frames.extend(
        (11533, 24653, 26002, 56001, 57178, 57693, 57727, 57824, 57825, 58304)
    )
    for n, f in enumerate(frames):
        _, a, b, frame, cam = frame_location(scene, str(f))
        assert f == frame
        free = bool(n % 2)
        assert bpy.ops.hdu.at_frame(frame=f, free_view=free) == {"FINISHED"}
        assert scene.camera == cam and scene.frame_current == f
        assert scene.use_preview_range
        assert (scene.frame_preview_start, scene.frame_preview_end) == (a, b)
        for space in viewpoints(bpy.context):
            view = space.region_3d
            if free:
                assert view.view_perspective == "PERSP"
                origin = view.view_location + view.view_rotation @ Vector(
                    (0, 0, view.view_distance)
                )
                assert (origin - cam.matrix_world.translation).length < 0.001
                assert (
                    abs(view.view_rotation.dot(cam.matrix_world.to_quaternion()))
                    > 0.99999
                )
            else:
                assert view.view_perspective == "CAMERA"
    print("REPORT TO NATIVE CAMERA", len(frames), "OK", flush=True)
