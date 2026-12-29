"""Verify the saved central flight, its four-season materials and sight lines.

The clearance estimate uses exact object-space BVHs for candidate solids. For
non-uniform scale use the smallest singular value to obtain a conservative
world-distance bound, then subtract half a substep for the space between
samples. Dynamic walkers and race geometry have their own full-edit audits.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from math import degrees, dist
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import itertools

from axis_edit import CAMERA, SECTION, edit, pose
from campus_edit import FPS
from phenology import END, START
from seasons import YEAR
from sightlines import LocalRays


def channels(owner, name):
    ad = owner.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    return sorted([c for c in curves if c.data_path == name], key=lambda c: c.array_index)


def static_clearance(scene, points):
    scene.frame_set(scene["flight_start"])
    graph = bpy.context.evaluated_depsgraph_get()
    bounds = (-50, 195, -4, 50, 510, 70)
    local = LocalRays(scene, graph, bounds, pitch=8)
    cache = {}
    scale = {}
    # Distances beyond the search radius cannot determine the minimum.
    limit = 2.2
    near = {}
    for frame, p in points:
        x, y, z = p
        seen = set()
        for key in local.grid(x - limit, y - limit, x + limit, y + limit):
            for ax, ay, az, bx, by, bz, o, mat, inv in local.cells.get(key, []):
                if (
                    o in seen
                    or ax > x + limit
                    or ay > y + limit
                    or az > z + limit
                    or bx < x - limit
                    or by < y - limit
                    or bz < z - limit
                ):
                    continue
                seen.add(o)
                if o.get("walk_cycle") or o.get("weather_effect") or o.get("athlete"):
                    continue
                if o not in cache:
                    scale[o] = float(np.linalg.svd(np.array(mat.to_3x3()), compute_uv=False).min())
                    cache[o] = BVHTree.FromObject(o, graph)
                _, _, _, d = cache[o].find_nearest(inv @ p, limit / scale[o])
                if d is None:
                    continue
                gap = d * scale[o]
                if o.name not in near or gap < near[o.name][0]:
                    near[o.name] = (gap, frame)
    assert any("三省问天" in key for key in near), near
    nearest = min(near, key=near.get)
    margin = max(dist(a[1], b[1]) for a, b in itertools.pairwise(points)) / 2
    bound = near[nearest][0] - margin
    assert bound > 0.52, (bound, nearest, near[nearest])
    return {
        "search_radius_m": limit,
        "bvh_objects": len(cache),
        "samples": len(points),
        "half_step_m": margin,
        "min_static_clearance_bound_m": bound,
        "nearest": nearest,
        "nearby": near,
        "scope": "Static visible solids near the centreline, without weather, walkers or animated athletes. Lower bound by local-space SVD and half-substep.",
    }


def verify():
    s = bpy.context.scene
    v = s["revision"]
    assert s["edition"] == 76 and v in ("xiasha76", "xiasha76-explore")
    shot = next(t for t in edit() if t["name"] == CAMERA)
    assert s.camera.name == "D01 Approach" and s.frame_current == s.frame_start == 56001
    assert shot["first"] == START and shot["last"] == END
    cam = s.objects[CAMERA]
    (marker,) = (m for m in s.timeline_markers if m.camera == cam)
    assert marker.name == CAMERA + " · " + SECTION and marker.frame == START
    assert cam["section"] == SECTION and cam.data.lens == shot["lens"] and cam["beats"] == 16
    loc = channels(cam, "location")
    rot = channels(cam, "rotation_quaternion")
    assert len(loc) == 3 and len(rot) == 4

    def eye(t):
        return Vector(tuple(c.evaluate(t) for c in loc))

    at = [eye(j) for j in range(START - 1, END + 2)]
    angle = [
        Quaternion(tuple(c.evaluate(j) for c in rot)).normalized() for j in range(START - 1, END + 2)
    ]
    speeds = [dist(a, b) * FPS for a, b in itertools.pairwise(at)]
    turns = [degrees(a.rotation_difference(b).angle) for a, b in itertools.pairwise(angle)]
    assert min(speeds) > 26 and max(speeds) < 1.31 * FPS
    assert max(speeds) / min(speeds) < 1.09 and max(turns) < 1.4
    assert all(a.y < b.y for a, b in itertools.pairwise(at))
    for f in range(START, END + 1):
        p, _q, _bank = pose(shot, f)
        assert dist(eye(f), p) < 0.0001
    gate_frame = START + 7 * 12
    gate = eye(gate_frame)
    registration = json.loads((ROOT / "data/metadata/registration.json").read_text())["forum"][
        "params"
    ]
    assert 1.1 < gate.x - registration["centre_x"] < 2.62
    assert abs(gate.y - registration["centre_y"]) < 0.08 and 4.8 < gate.z < 8.0
    samples = [(START + i / 8, eye(START + i / 8)) for i in range(-2, (END - START) * 8 + 3)]
    clearance = static_clearance(s, samples)
    trees = [o for o in s.objects if o.get("axis_habit")]
    habits = Counter(o["axis_habit"] for o in trees)
    summary = json.loads(s["axis_phenology"])
    assert habits == summary["trees"] and len(habits) == 3
    materials = [m for m in bpy.data.materials if m.get("axis_leaf")]
    assert len(materials) == summary["materials"] == 5
    for o in trees:
        assert o.data.name.startswith("Tree ") and o.get("axis_season") in (1.0, 2.0, 3.0)
        assert all(slot.link == "DATA" for slot in o.material_slots)
    for m in materials:
        nodes = m.node_tree.nodes
        attr = nodes["Central grove · habit"]
        assert (
            attr.attribute_type == "OBJECT"
            and attr.attribute_name == "axis_season"
            and attr.outputs["Fac"].is_linked
        )
        assert nodes["Open crown"].outputs[0].is_linked
        assert any(n.type == "GROUP" and n.node_tree.name == YEAR for n in nodes)
    frames = {}
    for j in [
        START - 1,
        START,
        57178,
        57220,
        gate_frame,
        (START + END) // 2,
        57274,
        57338,
        END,
        END + 1,
    ]:
        s.frame_set(j)
        assert s.camera.name == next(t["name"] for t in edit() if t["first"] <= j <= t["last"])
        if START <= j <= END:
            assert dist(cam.matrix_world.translation, eye(j)) < 0.0001
            assert abs(cam.matrix_world.to_quaternion().dot(angle[j - START + 1])) > 0.999999
        frames[j] = {
            "camera": s.camera.name,
            "xyz": list(s.camera.matrix_world.translation),
            "bank_deg": degrees(pose(shot, j)[2]) if START <= j <= END else None,
        }
    with Path(bpy.data.filepath).open("rb") as stream:
        scene_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {
        "revision": v,
        "scene_sha256": scene_digest,
        "section": SECTION,
        "frames": frames,
        "gate_frame": gate_frame,
        "beats": 16,
        "fps": FPS,
        "length_m": sum(speeds[1:-1]) / FPS,
        "speed_m_s": [min(speeds), max(speeds)],
        "maximum_turn_deg": max(turns),
        "maximum_speed_change_m_s": max(abs(a - b) for a, b in itertools.pairwise(speeds)),
        "clearance": clearance,
        "phenology": summary,
    }
    path = ROOT / "data/metadata" / f"{v}-axis.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(
        "CHECKED AXIS",
        v,
        report["length_m"],
        report["speed_m_s"],
        report["maximum_turn_deg"],
        clearance["min_static_clearance_bound_m"],
        flush=True,
    )


if __name__ == "__main__":
    verify()
