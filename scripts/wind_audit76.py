"""Re-read the saved performance. Check every output frame at the actual stage time."""

import json
import sys
from collections import Counter
from math import cos, degrees, radians, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bpy
from clear_day import LIFT, PROFILES, WIDTH
from mathutils import Quaternion, Vector
from phenology import CONTROLS, time, year
from sightlines import LocalRays
from wind_edit76 import FIRST, FPS, FRESH, SCENE, SHA, TOTAL, source_time, timeline
from wind_stage76 import REPORT, open_stage, orientation, sha


def channels(owner, prop):
    ad = owner.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    return sorted(
        (c for c in curves if c.data_path == prop), key=lambda c: c.array_index
    )


def vector(curves, at):
    return Vector(tuple(c.evaluate(at) for c in curves))


def attitude(curves, at):
    return Quaternion(tuple(c.evaluate(at) for c in curves)).normalized()


def check_light(s, expected, frame, key):
    """Sample the evaluated graph, including the moving four-season lighting."""
    if key in PROFILES or key == "seasons":
        _, gain, _, knee = PROFILES.get(key, PROFILES["sun"])
        tree = s.compositing_node_group
        assert abs(tree.nodes[LIFT].outputs[0].default_value - gain) < 1e-5
        assert abs(tree.nodes[WIDTH].outputs[0].default_value - 1 / knee) < 0.0001
    controls, light = year(time(frame))
    nodes = bpy.data.node_groups[s["calendar"]].nodes
    for label, value in zip(CONTROLS, controls, strict=True):
        assert (
            abs(
                nodes[label].outputs[0].default_value
                - (value if key == "seasons" else 0)
            )
            < 1e-5
        )
    if key == "seasons":
        az, elev, power, angle, env, cloud, ev, *_ = light
        a, h = radians(az), radians(elev)
        vec = Vector((sin(a) * cos(h), cos(a) * cos(h), sin(h)))
        angles = (-vec).to_track_quat("-Z", "Y").to_euler()
        target = [ev, power, radians(angle), *angles, env, cloud, 0.05, 0]
    else:
        target = expected[key]
    n = s.world.node_tree.nodes
    actual = [
        s.view_settings.exposure,
        s.objects["Sun"].data.energy,
        s.objects["Sun"].data.angle,
        *s.objects["Sun"].rotation_euler,
        n["Skylight"].inputs[1].default_value,
        n["Cloud"].outputs[0].default_value,
        bpy.data.materials["road"].node_tree.nodes["Wetness"].outputs[0].default_value,
        bpy.data.materials["lamp"]
        .node_tree.nodes["Night light"]
        .outputs[0]
        .default_value,
    ]
    assert (
        s.objects["Rain"].hide_render
        and max(abs(x - y) for x, y in zip(actual, target, strict=True)) < 2e-5
    ), (frame, key, actual, target)
    return [round(x, 5) for x in actual]


def read_camera(s, t):
    cam = s.objects[t.camera]
    assert cam.rotation_mode == "QUATERNION" and not cam.parent and not cam.constraints
    assert (
        cam["section"] == t.origin["section"] and cam["weather"] == t.origin["weather"]
    )
    assert abs(cam.data.lens - t.origin["lens"]) < 0.0005
    assert (
        cam.data.dof.use_dof
        and abs(cam.data.dof.aperture_fstop - t.origin["fstop"]) < 0.0005
    )
    if t.number in FRESH:
        assert (
            cam["wind_take"] == t.number
            and cam["edit_in"] == t.start + 1
            and cam["edit_out"] == t.stop
        )
        a, b = t.first, t.last
    else:
        a, b = t.origin["first"], t.origin["last"]
    assert (cam["cut_in"], cam["cut_out"]) == (a, b)
    loc, rot, focus = (
        channels(cam, "location"),
        channels(cam, "rotation_quaternion"),
        channels(cam.data, "dof.focus_distance"),
    )
    assert (len(loc), len(rot), len(focus)) == (3, 4, 1)
    for curve in loc + rot + focus:
        assert len(curve.keyframe_points) == b - a + 3
        assert all(
            k.co.x == i and k.interpolation == "LINEAR"
            for i, k in enumerate(curve.keyframe_points, a - 1)
        )
    return cam, loc, rot, focus[0]


def audit():
    s = open_stage()
    reference = Path("data/metadata/xiasha76-flight.json")
    original = json.loads(reference.read_bytes())
    assert original["scene_sha256"] == SHA and not original["issues"]
    graph = bpy.context.evaluated_depsgraph_get()
    rays = LocalRays(s, graph, (-500, -300, -10, 600, 1000, 270), pitch=9)
    for bucket in rays.cells.values():
        bucket[:] = [
            rec
            for rec in bucket
            if not (rec[6].get("walk_cycle") or rec[6].get("athlete"))
        ]
    walkers = [
        (o.name, channels(o, "location"), o.location.z)
        for o in s.objects
        if o.get("walk_cycle")
    ]
    assert len(walkers) == s["walkers"] and all(len(c) == 2 for _, c, _ in walkers)
    water = [
        (o, channels(o, "location")) for o in (s.objects[n] for n in s["wave_controls"])
    ]
    assert len(water) == 2
    checks = Counter()
    issues = []
    reports = []

    def probe(label, p, q, j):
        checks[label] += 1
        obj, pt = rays.hit(p, q, 5)
        if obj:
            issues.append([label, j, obj, pt])

    for t in timeline():
        cam, loc, rot, focus = read_camera(s, t)
        sample = []
        speed = []
        turn = []
        min_xy = 1000.0
        last = None
        for j in range(t.first, t.last + 1):
            p, q, d, bank = orientation(t, j)
            point = vector(loc, j)
            axis = attitude(rot, j)
            assert (
                (point - p).length < 0.0001
                and abs(axis.dot(q)) > 0.999999
                and abs(focus.evaluate(j) - d) < 0.0001
            )
            assert source_time(t, j - 1) < source_time(t, j)
            if j > t.first:
                speed.append((point - vector(loc, j - 1)).length * FPS)
                prev = attitude(rot, j - 1)
                turn.append(degrees(prev.rotation_difference(axis).angle))
                assert speed[-1] < 1.31 * FPS and prev.dot(axis) > 0.99977, (
                    j,
                    speed[-1],
                    turn[-1],
                )
            for obj, curves in water:
                assert (
                    vector(curves, j).xy
                    - Vector(obj["speed_xy_mps"]) * ((j - FIRST) / FPS)
                ).length < 0.00006
                checks["water"] += 1
            for offset in (-0.22, 0, 0.22):
                at = j + offset
                here = vector(loc, at)
                angle = attitude(rot, at)
                if last is not None:
                    probe("span", last, here, at)
                last = here
                for x in (
                    Vector((0.22, 0, 0)),
                    Vector((0, 0.22, 0)),
                    Vector((0, 0, 0.15)),
                ):
                    probe("body", here - x, here + x, at)
                for x, y in [
                    (0, 0),
                    (-0.49, 0.274),
                    (0.49, 0.274),
                    (-0.49, -0.274),
                    (0.49, -0.274),
                ]:
                    dv = angle @ Vector(
                        (x * 36 / cam.data.lens, y * 36 / cam.data.lens, -1)
                    )
                    probe("lens", here, here + dv * 0.312, at)
                if here.z < 2.59:
                    for name, c, z in walkers:
                        dist = (here.xy - vector(c, at)).length
                        min_xy = min(dist, min_xy)
                        checks["moving people"] += 1
                        if dist < 0.63 and here.z - z < 2.09:
                            issues.append(["walker", at, name, dist])
            if j in (t.first, (t.first + t.last) // 2, t.last):
                s.frame_set(j)
                assert (cam.matrix_world.translation - point).length < 0.0001
                assert abs(cam.matrix_world.to_quaternion().dot(axis)) > 0.999999
                if t.number not in FRESH:
                    assert s.camera == cam
                light = check_light(s, original["swatches"], j, t.origin["weather"])
                sample.append(
                    {
                        "frame": j,
                        "edit_frame": t.film_index(j) + 1,
                        "position": list(point),
                        "bank_deg": degrees(bank),
                        "focus_m": d,
                        "light": light,
                    }
                )
                checks["poses and weather"] += 1
            checks["camera"] += 1
        reports.append(
            {
                "camera": t.camera,
                "new": t.number in FRESH,
                "stage": [t.first, t.last],
                "cut": [t.start + 1, t.stop],
                "samples": sample,
                "distance_m": sum(speed) / FPS,
                "min_speed_mps": min(speed),
                "max_speed_mps": max(speed),
                "max_turn_deg": max(turn),
                "min_walker_xy_m": min_xy if min_xy < 1000 else None,
            }
        )
        print(
            t.camera,
            round(min(speed), 3),
            round(max(speed), 3),
            len(issues),
            issues[-1:],
            flush=True,
        )
    assert (
        checks["span"] == 3 * TOTAL - 21
        and checks["camera"] == TOTAL
        and checks["poses and weather"] == 63
    )
    info = {
        "revision": "xiasha76-wind",
        "scene_sha256": sha(SCENE),
        "base_sha256": SHA,
        "flight_reference_sha256": sha(reference),
        "fps": FPS,
        "shutter_frames": 0.44,
        "checks": dict(checks),
        "issues": issues,
        "shots": reports,
        "limit": "Body-axis and near-frustum rays at three shutter times per frame. Walking roots sampled at those times. Sprint uses the previously audited original athlete take without retiming. Daylight and graph evaluated at three points per shot. Not a proof of all possible paths.",
    }
    print("WIND FLIGHT", checks, issues[:5], flush=True)
    assert not issues
    if REPORT.exists():
        assert json.loads(REPORT.read_bytes()) == info
    else:
        with REPORT.open("x") as f:
            f.write(json.dumps(info, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    audit()
