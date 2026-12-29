"""Near doors and two roof galleries. All measurements from the opened file.
The central slopes duplicate the approximate profile of the entrance photos.
These are visual studies, not a test of wheelchair or building-code compliance.
"""

import json
import sys
from math import dist
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
local = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (55, 543, -1, 171, 613, 22), pitch=7)
issues = []
porches = {}
tests = {}
owners = [o for o in s.objects if o.get("host") == "w502268394"]
for key, lo, hi, landing, run, span, shift, depth, tread in [
    ("east", (151.21136, 575.597), (151.22431, 582.009), 0.201, 1.274, 1.483, 0.145, 3.207, 0.297),
    (
        "clinic",
        (81.1112255, 579.25037571),
        (89.5358105, 575.96709588),
        0.826,
        2.314,
        1.621,
        0,
        3.931,
        0.341,
    ),
]:
    u = (Vector((*hi, 0)) - Vector((*lo, 0))).normalized()
    v = Vector((u.y, -u.x, 0))
    mid = dist(lo, hi) * 0.5

    def pt(x, y, z):
        return Vector((*lo, z)) + u * (mid + x) + v * y

    def test(p, q, label, z, eps):
        obj, pos = local.hit(p, q, 4)
        if not obj or abs(pos[2] - z) > eps:
            issues.append([key, label, z, obj, pos])
        return pos[2] if pos else -1

    ceiling = []
    floor = []
    for x in [-0.394, 0, 0.394]:
        for i in range(78):
            a = -depth + 0.56 + i * (depth + landing + run + 0.352) / 77
            p = pt(x + shift, a, 2.353)
            z = max(0.104, 0.6 - max(0, a - landing) / run * 0.496)
            h = test(p, p - Vector((0, 0, 2.91)), "floor", z, 0.041)
            floor.append(h)
            if a < -0.011:
                obj, pos = local.hit(p, p + Vector((0, 0, 2.91)))
                if not obj or pos[2] - h < 2.45:
                    issues.append([key, "ceiling", obj, pos])
                elif pos:
                    ceiling.append(pos[2] - h)
        for h in [0.91, 1.56, 2.38]:
            first, pos = local.hit(
                pt(x + shift, run + landing + 0.91, h), pt(x + shift, -depth - 0.471, h)
            )
            if not pos or abs((Vector(pos) - pt(0, 0, 0)).dot(v) + depth) > 0.353:
                issues.append([key, "depth", first, pos])
    treads = []
    for sign in [-1, 1]:
        for i in range(4):
            p = pt(shift + sign * (span * 0.5 + 0.534), landing + tread * (i + 0.5), 1.705)
            treads.append(test(p, p - Vector((0, 0, 2.3)), "riser", 0.6 - i * (0.6 - 0.099) / 4, 0.01))
    plate = next(o for o in owners if o.get("placard") == key)
    camera = s.objects["PostStudy" if key == "east" else "ClinicWard"].location
    blocked = {}
    sampled = 0
    for vertex in list(plate.data.vertices)[:: max(1, len(plate.data.vertices) // 248)]:
        p = plate.matrix_world @ vertex.co
        name, coord = local.hit(camera, p + v * 0.002)
        sampled += 1
        if name and name != plate.name and (Vector(coord) - p).length > 0.012:
            blocked[name] = blocked.get(name, 0) + 1
    if s.get("edition", 0) >= 35:
        other = s.objects["Postal" if key == "east" else "ClinicFront"].location
        for vertex in list(plate.data.vertices)[:: max(1, len(plate.data.vertices) // 248)]:
            p = plate.matrix_world @ vertex.co
            name, coord = local.hit(other, p + v * 0.002)
            sampled += 1
            if name and name != plate.name and (Vector(coord) - p).length > 0.012:
                blocked["second " + name] = blocked.get("second " + name, 0) + 1
    if blocked:
        issues.append([key, "sign face", blocked])
    porches[key] = dict(
        min_ceiling_clearance_m=round(min(ceiling), 3) if ceiling else None,
        floor_m=[min(floor), max(floor)],
        ramp_probes=len(floor),
        treads_m=treads,
        sign_probes=sampled,
        occluded=blocked,
    )
for x, y, z in [
    (141.32, 581.348, 13.56),
    (142.21, 584.877, 13.56),
    (111.128, 586.32, 15.34),
    (149.696, 596.175, 7.834),
    (69.821, 589.702, 15.552),
]:
    # Separate the louvres and cabinet caps at different heights.
    name, pos = local.hit(Vector((x, y, 14.331 if z == 13.56 else 19.95)), Vector((x, y, 7.004)))
    tests[str((x, y))] = [name, pos]
    if not name or abs(pos[2] - z) > 0.154:
        issues.append(["rooftop", name, pos, z])
if s.get("edition", 0) >= 35:
    assert len([o for o in s.objects if o.type == "LIGHT" and o.data.name == "Porch disc"]) == 8
    for name in ["信达楼 · 屋顶透空格架"]:
        holes = [[0, 0], [0, 0]]
        for k, (x0, y0, w, d) in enumerate(
            [(84.92, 588.661, 8.6, 9.761), (130.405, 575.735, 15.908, 15.268)]
        ):
            for u1 in range(24):
                for v1 in range(29):
                    x = x0 + w * (u1 + 0.382) / 24
                    y = y0 + d * (v1 + 0.77) / 29
                    obj, pos = local.hit(Vector((x, y, 17)), Vector((x, y, 14.043)))
                    holes[k][int(obj == name)] += 1
        tests["louvre_probes_empty_solid"] = holes
        for a, b in holes:
            if not 0.31 < a / (a + b) < 0.92:
                issues.append(["roof screen", a, b])
cycles = [
    o
    for o in s.objects
    if o.name.startswith("City cycle") and 147 < o.location.x < 151.3 and 575 < o.location.y < 582.792
]
if len(cycles) != 2:
    issues.append(["cycle count", len(cycles)])
for o in cycles:
    lowest = min((o.matrix_world @ p.co).z for p in o.data.vertices)
    if abs(lowest - 0.6) > 0.04:
        issues.append([o.name, lowest])
out = dict(
    revision=s["revision"],
    issues=issues,
    entrances=porches,
    roof_samples=tests,
    cycles=len(cycles),
    rays=local.calls,
)
(root / "data/metadata" / (s["revision"] + "-xinda.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("XINDA", local.calls, len(issues), issues[:6])
assert not issues
