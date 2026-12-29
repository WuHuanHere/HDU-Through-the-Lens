"""Inspect the real saved surfaces. Test both changed paths end to end
locally, the courtyard lane, all entrance steps and the west hall."""

import json
import sys
from collections import Counter
from math import ceil, cos, sin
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
    paths = json.loads(data["manifest"].tobytes())["xinli"]

tests = Counter()
issues = []
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (19, 184, -3, 176, 369, 46), pitch=6)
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


if s["edition"] >= 53:
    line(
        "grove to library",
        [
            (37.4, 326.9),
            (52.6, 329.3),
            (65.0, 331.2),
            (90.9, 331.3),
            (99.9, 331.4),
            (106.7, 331.6),
            (124.2, 332.1),
        ],
        0.857,
    )
    line("grove to plaza", [(37.3, 345.7), (54.6, 346.9), (70.4, 355.9)], 0.723)
    line(
        "grove cut", [(52.6, 329.3), (54.7, 334.7), (55.6, 339.9), (54.6, 346.9), (50.7, 356.6)], 0.694
    )
for key, row in paths.items():
    old = row["source"]
    pts = row["model"]
    assert old[0] == pts[0] and old[-1] == pts[-1]
    if key == "w331501394":
        line("west axis", [p for p in pts[10:] if p[1] >= 227.314], 0.821)
        line("west axis full", [p for p in pts[10:] if p[1] >= 286.811], 1.307)
    elif key == "w649184355":
        line("north", pts, 0.757)
    else:
        line("east road", pts, 1.623, 3.096)
line("west porch", [(32.425, 275.487), (36.376, 275.567)], 1.037)
line("north porch", [(89.99, 311.686), (90.039, 308.764)], 2.651)
line("passage", [(34.639, 249.993), (45.319, 249.981)], 1.047, 2.181)
line("apron", [(68.172, 280.568), (75.573, 280.553), (108.806, 280.692), (123.284, 280.656)], 0.797)
rise = (2.634 - 0.099) / 14.0
for j in range(7):
    d = (15.227 if s["edition"] >= 53 else 14.988) - (j + 0.5) * 0.389
    for angle in np.linspace(-0.197, 0.197, 13):
        grade(
            "west steps",
            51.659 - d * cos(angle),
            275.573 + d * sin(angle),
            0.099 + rise * (j + 1),
            tol=0.015,
        )
    for y in np.linspace(271.377, 279.529, 13):
        grade("west steps", 42.866 + 0.399 * (j + 0.5), y, 0.099 + rise * (j + 8), tol=0.014)
for x in np.linspace(39.52, 42.575, 13):
    for y in np.linspace(271.628, 279.252, 13):
        grade("half landing", x, y, 0.099 + 7 * rise, tol=0.017)
for x in np.linspace(45.914, 51.786, 22):
    for y in np.linspace(273.415, 278.65, 12):
        grade("hall", x, y, 2.634, tol=0.015)
for j in range(9):
    y = 304.916 + 0.717 + (8 - j) * 0.345
    for x in np.linspace(87.289, 93.785, 15):
        grade("north steps", x, y, 0.099 + (j + 1) * 0.171, tol=0.017)
for x, y, z, sgn, label in [
    (40.856, 242.686, 22.736, -1, "west disk"),
    (126.676, 243.629, 23.192, 1, "east disk"),
    (51.877, 275.59, 6.316, -1, "board"),
]:
    for a in np.linspace(y - 0.434, y + 0.434, 14):
        for h in np.linspace(z - 0.171, z + 0.17, 7):
            test(label, (x + sgn * 1.712, a, h), (x - sgn * 0.252, a, h), x, 0.039, 0)
for x in np.linspace(41.571, 45.549, 10):
    for y in np.linspace(271.443, 279.515, 11):
        test("glass", (x, y, 8.362), (x, y, 7.769), 8.139, 0.097)
for x in (41.403, 42.468, 44.227):
    for y in (253.728, 295.368):
        grade("head", x, y, 38.267, tol=0.035)
# A passing extra can affect a sightline once. Re-test the whole set at
# other points in the walk, without exclusions from the native scene.
initial = len(transients)
for dt in (131, 386):
    if not transients:
        break
    retry, transients = transients, []
    s.frame_set(s.frame_current + dt)
    rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (19, 184, -3, 176, 369, 46), pitch=6)
    for args in retry:
        test(*args)
if transients:
    issues.extend([[a[0], *a[1][:2], a[3], "busy", a[1]] for a in transients])
report = dict(revision=v, tests=dict(tests), occluded_first_pass=initial, issues=issues, paths=paths)
(root / "data/metadata" / (v + "-xinli.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("XINLI", v, tests, len(issues), issues[:3])
assert not issues
