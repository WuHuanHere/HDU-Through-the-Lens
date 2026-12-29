"""Inspect both saved carriageways, public bridges and curved flights."""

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
    source = json.loads(data["manifest"].tobytes())["xincheng"]
    paths = source["paths"]

tests = Counter()
issues = []
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-217, 376, -3, -14, 521, 51), pitch=6)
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


for label, uid in [("drive south", "w512993531"), ("drive north", "w512993532")]:
    path = paths[uid]
    old = path["source"]
    points = path["model"]
    assert points[0] == old[0] and points[-1] == old[-1]
    assert not path["difference_m"] if uid.endswith("1") else 0 < path["difference_m"] < 3.45
    line(label, points, 1.811, 3.516)
for x, y, c, k in [
    (-123.674, 411.306, 436.687, "bridge south"),
    (-123.993, 458.472, 485.329, "bridge north"),
]:
    line(k, [(x, y + 0.734), (x, c - 0.739)], 1.891)
    for t in np.linspace(y + 0.792, c - 0.772, 136):
        for a in np.linspace(x - 2.201, x + 2.201, 8):
            grade("deck " + k, a, t, source["deck"], 2.03, 0.015)
    for t in np.linspace(y + 0.865, c - 0.835, 84):
        for a in np.linspace(x - 1.267, x + 1.267, 7):
            test("underside " + k, (a, t, 2.012), (a, t, 4.977), source["deck"] - 0.367, 0.081)
for label, treads in zip(("arc S", "arc N"), source["steps"]):
    for p, q, r, z in treads:
        for x, y in (p, q, r):
            grade(label, x, y, z, 2.119, 0.012)
wall, rim, cy = source["portal"]
for y in np.linspace(cy - 2.18, cy + 2.18, 37):
    for x in np.linspace(rim + 0.282, wall - 0.715, 16):
        grade("porch", x, y, 0.105, 2.199, 0.016)
        grade("landing", x, y, source["deck"], 2.213, 0.015)
for y in np.linspace(417.103, 421.761, 29):
    for x in np.linspace(-72.816, -52.384, 37):
        grade("crossing", x, y, 0.096, 4.543, 0.036)
for y in np.linspace(503.963, 504.74, 21):
    for h in np.linspace(17.807, 18.242, 12):
        test("faculty disk", (-181.615, y, h), (-180.118, y, h), -180.451, 0.026, 0)
for j in range(26):
    y = 458.472 + 2.312 + 7.829 * (j + 0.5) / 26
    for x in np.linspace(-74.992, -73.907, 7):
        grade("straight staircase", x, y, 0.103 + (26 - j) * (4.347 - 0.105) / 26, 2.142, 0.016)
# A passing extra can affect a sightline once. Re-test the whole set at
# other points in the walk, without exclusions from the native scene.
if s["edition"] >= 59:
    for t in np.linspace(458.879, 460.303, 12):
        for u in np.linspace(-74.942, -73.895, 7):
            grade("upper door", u, t, 4.343, 2.179, 0.012)
    for n in np.linspace(cy - 2.83, cy + 2.83, 30):
        grade("coping", wall, n, 14.17, 1.759, 0.019)
    for x in np.linspace(-203.901, -198.83, 28):
        for y in np.linspace(441.843, 444.978, 24):
            grade("crosswalk", x, y, 0.078, 3.72, 0.014)
initial = len(transients)
for dt in (131, 386):
    if not transients:
        break
    retry, transients = transients, []
    s.frame_set(s.frame_current + dt)
    rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-217, 376, -3, -14, 521, 51), pitch=6)
    for args in retry:
        test(*args)
if transients:
    issues.extend([[a[0], *a[1][:2], a[3], "busy", a[1]] for a in transients])
report = dict(revision=v, tests=dict(tests), occluded_first_pass=initial, issues=issues, paths=paths)
(root / "data/metadata" / (v + "-xincheng.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("XINCHENG", v, tests, len(issues), issues[:3])
assert not issues
