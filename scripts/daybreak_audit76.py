"""Reopen Daybreak and audit the untrimmed stage curves and shutter rays at each used frame."""

import json
import sys
from collections import Counter
from math import degrees
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bpy
import wind_audit76 as previous
import wind_edit76 as wind
import wind_stage76 as control
from daybreak_assets76 import FLIGHT as REPORT
from daybreak_edit76 import BASE, FIRST, FPS, OPTICS, SCENE, SHA, TOTAL, timeline
from daybreak_stage76 import open_stage, orientation, sha
from mathutils import Vector
from sightlines import LocalRays
from wind_audit76 import attitude, channels, check_light, vector


def read_camera(s, t):
    if t.key not in OPTICS:
        return previous.read_camera(s, wind.timeline()[t.number - 1])
    cam = s.objects[t.camera]
    assert cam.rotation_mode == "QUATERNION" and not cam.parent and not cam.constraints
    assert cam["section"] == t.section and cam["weather"] == t.light
    lens, stop, note = OPTICS[t.key]
    assert cam["daybreak"] == t.key and cam["note"] == note
    assert cam["edit_in"] == t.start + 1 and cam["edit_out"] == t.stop
    assert abs(cam.data.lens - lens) < 0.0005 and cam.data.dof.use_dof
    assert (
        not cam.data.dof.focus_object
        and abs(cam.data.dof.aperture_fstop - stop) < 0.0005
    )
    a, b = t.first, t.last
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
    assert original["scene_sha256"] == wind.SHA and not original["issues"]
    prior = json.loads(control.REPORT.read_bytes())
    assert prior["scene_sha256"] == SHA and not prior["issues"]
    assert sha(BASE) == SHA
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
            if t.key in OPTICS:
                p, q, d, bank = orientation(t, j)
            else:
                full = wind.timeline()[t.number - 1]
                p, q, d, bank = control.orientation(full, j)
                assert wind.source_time(full, j - 1) < wind.source_time(full, j)
            point = vector(loc, j)
            axis = attitude(rot, j)
            assert (
                (point - p).length < 0.0001
                and abs(axis.dot(q)) > 0.999999
                and abs(focus.evaluate(j) - d) < 0.0001
            )
            assert t.native_frame(t.film_index(j)) == j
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
                if t.key.startswith("D"):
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
                "new": t.key in OPTICS,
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
        checks["span"] == 3 * TOTAL - len(timeline())
        and checks["camera"] == TOTAL
        and checks["poses and weather"] == 3 * len(timeline())
    )
    info = {
        "revision": "xiasha76-daybreak",
        "scene_sha256": sha(SCENE),
        "base_sha256": SHA,
        "flight_reference_sha256": sha(reference),
        "wind_flight_sha256": sha(control.REPORT),
        "book_pull": [
            round(orientation(t, t.first + i)[2], 4)
            for t in timeline()
            if t.key == "H10"
            for i in range(t.size)
        ],
        "fps": FPS,
        "shutter_frames": 0.44,
        "checks": dict(checks),
        "issues": issues,
        "shots": reports,
        "limit": "Body-axis and near-frustum rays at three shutter times per frame. Walking roots sampled at those times. Sprint uses the previously audited original athlete take without retiming. Daylight and graph evaluated at three points per shot. Not a proof of all possible paths.",
    }
    print("DAYBREAK FLIGHT", checks, issues[:5], flush=True)
    assert not issues, issues[:6]
    if REPORT.exists():
        assert json.loads(REPORT.read_bytes()) == info
    else:
        with REPORT.open("x") as f:
            f.write(json.dumps(info, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    audit()
