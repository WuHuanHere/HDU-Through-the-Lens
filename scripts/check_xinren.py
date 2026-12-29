"""Test the occupied campus, with the actual walk surfaces and wall signs."""

import json
import sys
from collections import Counter
from math import ceil
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from faculty_basis import local, world
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (14, 108, -2, 162, 232, 35), pitch=5)
tests = Counter()
issues = []


def probe(key, x, y, z, eps=0.014, h=2.342):
    tests[key] += 1
    a = world(x, y)
    obj, hit = rays.hit(Vector((*a, z + h)), Vector((*a, z - 0.284)), 4)
    if not obj or abs(hit[2] - z) > eps:
        issues.append([key, round(x, 3), round(y, 3), round(z, 3), obj, hit])


def route(key, line, w):
    pts = np.asarray(line, dtype=float)
    for p, q in zip(pts, pts[1:]):
        d = q - p
        n = np.linalg.norm(d)
        v = np.array([-d[1], d[0]]) / n
        for o in np.linspace(-w, w, 5):
            for x, y in np.linspace(p + o * v, q + o * v, ceil(n / 0.278) + 1):
                probe(key, x, y, 0.089, 0.04)


route("lobby", [local(32.0, 175.532), (51.0, 176.43), (69.5, 176.43), local(74.021, 172.861)], 1.017)
route(
    "court",
    [local(74.021, 172.861), local(132.614, 172.861), local(137.519, 171.032), local(148.936, 164.658)],
    1.693,
)
route("service", [(100.609, 144.677), (134.668, 144.295)], 1.42)
route("north", [(127.924, 188.88), (136.0, 188.88), (153.87, 186.99)], 1.268)
if s.get("edition", 0) >= 45:
    for k, a, c, v in (
        ("north_ramp", 127.603, 118.317, 188.466),
        ("south_ramp", 100.462, 90.783, 144.898),
    ):
        for x in np.linspace(c + 0.74, a - 0.06, 56):
            z = 0.074 - 1.006 * (a - x) / (a - c + 0.186)
            for y in np.linspace(v - 1.374, v + 1.374, 7):
                probe(k, x, y, z, 0.037, 2.29)
    for x in [112.585, 144.211]:
        probe("ramp_lane", x, 144.695 if x < 120 else 187.97, 0.074, 0.032)
for x in [105.174, 105.774, 106.378, 106.978, 107.569]:
    for k, y in enumerate((164.88, 176.946)):
        for j in range(13):
            f = (j + 0.5) / 13
            h = (j + 1) / 13 if not k else (13 - j) / 13
            probe("bridge", x, y + (4.021 if not k else 4.096) * f, 2.924 + h * (4.989 - 2.924))
    for a, c, h in ((162.768, 164.77, 2.924), (169.031, 176.816, 4.989), (181.177, 182.434, 2.924)):
        for y in np.linspace(a, c, ceil((c - a) / 0.216)):
            probe("bridge", x, y, h)
for key, x, y, z, d, w, h in [
    ("east_disk", 135.15, 203.58, 20.406, 1, 0.809, 0.658),
    ("west_disk", 28.192, 144.619, 16.152, -1, 0.807, 0.671),
    ("east_name", 65.331, 176.43, 6.028, 1, 1.673, 0.481),
    ("west_name", 49.945, 176.43, 6.028, -1, 1.674, 0.481),
]:
    for u in np.linspace(-w / 2, w / 2, 26):
        for v in np.linspace(-h / 2, h / 2, 11):
            tests[key] += 1
            obj, hit = rays.hit(
                Vector((*world(x + d * 3.322, y + u), z + v)),
                Vector((*world(x - d * 0.292, y + u), z + v)),
                5,
            )
            if not obj or abs(local(*hit[:2])[0] - x) > 0.035:
                issues.append([key, round(x, 3), round(y + u, 3), round(z + v, 3), obj, hit])
for key, x, y, z in [
    ("main", 77.57, 151.283, 27.348),
    ("terrace", 122.2, 187.111, 23.017),
    ("upper", 97.46, 203.495, 27.348),
    ("annex", 42.814, 137.727, 15.549),
    ("lobby_roof", 58.757, 173.759, 24.576),
]:
    probe(key, x, y, z, 0.045, h=4.817)
if s.get("edition", 0) >= 45:
    bikes = [o for o in s.objects if o.get("xinren") == "bike"]
    group = [o for o in s.objects if o.get("xinren") == "tree"]
    assert bikes and group
    for cells in rays.cells.values():
        cells[:] = [g for g in cells if g[6] not in bikes]
    for item in bikes:
        for d in (-0.541, 0.541):
            p = item.matrix_world @ Vector((d, 0, 0.145))
            q = p - Vector((0, 0, 0.314))
            obj, hit = rays.hit(p, q, 5)
            tests["tyres"] += 1
            if not obj or abs(hit[2] - item.location.z) > 0.024:
                issues.append(["tyres", float(p.x), float(p.y), item.location.z, obj, hit])
        nearest = min((item.location - v.location).length for v in bikes if v != item)
        tests["wheel_spacing"] += 1
        if nearest < 0.728:
            issues.append(["spacing", *list(item.location), item.name, float(nearest)])
    tests["trees"] = len(group)
    tests["parked"] = len([o for o in s.objects if o.get("xinren") == "park"])
    assert tests["parked"] >= 4
out = dict(revision=s["revision"], tests=dict(tests), issues=issues, rays=rays.calls)
(root / "data/metadata" / (s["revision"] + "-xinren.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("XINREN", tests, len(issues), issues[:4])
assert not issues
