"""Inspect the mapped eastern passages, five stair runs and gable signs."""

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
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
v = s["revision"]
with np.load(root / "scratch" / (v.removesuffix("-explore") + ".npz"), allow_pickle=False) as data:
    source = json.loads(data["manifest"].tobytes())["eastern"]
    paths = source["traces"]

tests = Counter()
issues = []
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (151, 213, -3, 455, 426, 56), pitch=6)
transients = []


def test(key, p, q, val, tol=0.043, axis=2):
    tests[key] += 1
    name, at = rays.hit(Vector(p), Vector(q), 5)
    if name and s.objects[name].get("walk_cycle"):
        transients.append([key, list(p), list(q), val, tol, axis])
        return
    if not name or abs(at[axis] - val) > tol:
        issues.append([key, round(float(p[0]), 3), round(float(p[1]), 3), val, name, at])


def grade(label, x, y, h=0.096, w=2.423, tol=0.039):
    test(label, (x, y, h + w), (x, y, h - 0.344), h, tol)


def line(k, points, width, h=2.32):
    for a, c in zip(points, points[1:]):
        d = np.array(c) - a
        n = np.linalg.norm(d)
        v = np.array([-d[1], d[0]]) / n
        for t in np.linspace(0.0, 1.0, ceil(n / 0.216) + 1):
            for u in np.linspace(-width, width, 5):
                x, y = a + d * t + u * v
                grade(k, x, y, w=h)


for uid, width in [
    ("w331501389", 0.806),
    ("w331501390", 0.801),
    ("w331501411", 1.691),
    ("w502268400", 1.818),
    ("w502268401", 1.718),
    ("w649471474", 1.406),
]:
    line(uid, paths[uid], width, h=2.222 if uid.startswith("w3315013") else 3.512)
for j, flight in enumerate(source["flights"]):
    assert len(flight) == 29
    for i, (x, y, u, vy, z, w, span) in enumerate(flight):
        for lateral in np.linspace(0.396 - w / 2, w / 2 - 0.396, 7):
            delta = 0 if i != 28 else -0.273 * span
            grade(
                "flight " + str(j + 1),
                x - vy * lateral + u * delta,
                y + u * lateral + vy * delta,
                z,
                2.138,
                0.008,
            )
for y in np.linspace(365.567, 379.114, 70):
    for x in np.linspace(296.748, 302.638, 11):
        grade("through", x, y, 0.091, 4.479, 0.031)
        test("soffit", (x, y, 3.296), (x, y, 6.146), 5.168, 0.347)
for x in np.linspace(199.31, 213.04, 47):
    for y in np.linspace(344.825, 348.268, 14):
        # The second exterior flight occupies part of the apron. Probe
        # the approach right up to the stringer and all treads above.
        on_stair = x >= 207.64 and y <= 342.918 + 4.449 / 2 + 0.081
        if not on_stair:
            grade("forecourt", x, y, 0.094, 2.266, 0.049)
if s["edition"] >= 62:
    for num, x, y, z in [(11, 406.742, 353.217, 20.625), (9, 405.303, 288.332, 20.625)]:
        for dy in np.linspace(-0.394, 0.394, 15):
            for dz in np.linspace(-0.396, 0.396, 10):
                test(
                    "number " + str(num),
                    (x + 1.77, y + dy, z + dz),
                    (x - 0.82, y + dy, z + dz),
                    x + 0.143,
                    0.047,
                    0,
                )
for num, x, y, z in [(12, 183.632, 352.205, 22.934), (10, 180.033, 292.523, 20.625)]:
    for v0 in np.linspace(-0.394, 0.394, 15):
        for w0 in np.linspace(-0.396, 0.396, 10):
            test(
                "number " + str(num),
                (x - 1.77, y + v0, z + w0),
                (x + 0.82, y + v0, z + w0),
                x - 0.143,
                0.087,
                0,
            )
initial = len(transients)
for dt in (131, 386):
    if not transients:
        break
    retry, transients = transients, []
    s.frame_set(s.frame_current + dt)
    rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (151, 213, -3, 455, 426, 56), pitch=6)
    for args in retry:
        test(*args)
if transients:
    issues.extend([[a[0], *a[1][:2], a[3], "busy", a[1]] for a in transients])
report = dict(revision=v, tests=dict(tests), occluded_first_pass=initial, issues=issues, paths=paths)
(root / "data/metadata" / (v + "-east.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("EAST", v, tests, len(issues), issues[:3])
assert not issues
