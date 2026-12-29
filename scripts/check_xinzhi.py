"""Verify real stair surfaces, upper and grade walks, plaque attachment
and clearances on the saved Blender scene. No filters on ray hits.
"""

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
flowering = "--flowering" in sys.argv
if flowering:
    from navigate import select_beds

    select_beds(s, True)
    bpy.context.view_layer.update()
    assert s["sunflowers"]
    assert (
        len({o.data.name for o in s.objects if o.get("xinzhi") == "optional" and o.visible_get()}) == 12
    )
with np.load(root / "scratch" / (v.removesuffix("-explore") + ".npz"), allow_pickle=False) as src:
    model = json.loads(src["manifest"].tobytes())["xinzhi"]
paths = model["paths"]
landing = model["top"]
tests = Counter()
issues = []
busy = []
extent = (-207, 249, -3, -16, 387, 49)


def rays():
    return LocalRays(s, bpy.context.evaluated_depsgraph_get(), extent, pitch=6.0)


world = rays()


def test(key, p, q, axis, expected, tol):
    tests[key] += 1
    name, pt = world.hit(Vector(p), Vector(q), 5)
    if name and s.objects[name].get("walk_cycle"):
        busy.append((key, p, q, axis, expected, tol))
        return
    if not name or abs(pt[axis] - expected) > tol:
        issues.append([key, round(p[0], 4), round(p[1], 4), round(expected, 5), name, pt])


def grade(key, x, y, z=0.099, tol=0.041, h=2.323):
    test(key, (x, y, z + h), (x, y, z - 0.266), 2, z, tol)


def walk(key, points, width, z=0.099):
    for p, q in zip(points, points[1:]):
        d = np.array(q) - p
        n = np.linalg.norm(d)
        normal = np.array([-d[1], d[0]]) / n
        for r in np.linspace(-width, width, 5):
            for t in np.linspace(0, 1, int(ceil(n / 0.205)) + 1):
                x, y = p + t * d + r * normal
                grade(key, x, y, z)


for key, desc in paths.items():
    a, b = desc["source"], desc["model"]
    assert a[0] == b[0] and a[-1] == b[-1]
    if key == "w1493378397":
        walk("service", b, 0.727)
    elif key == "w1032714648":
        walk("deck link", b, 0.859, landing)
    else:
        if s["edition"] >= 56:
            assert len(b) == 7
            walk("landing", b[:3], 0.895, landing)
            # Terminate 35 mm clear of the projecting first nosing.
            walk("plaza", [(b[3][0] + 0.035, b[3][1]), *b[4:]], 1.046)
            for y in np.linspace(b[3][1] - 1.057, b[3][1] + 1.057, 14):
                grade("nosing", b[3][0], y, 0.269, 0.011)
        else:
            walk("landing", b[:2], 0.895, landing)
            walk("plaza", b[2:], 1.046)
for key, row in zip(("diagonal treads", "north treads"), model["stairs"]):
    assert len(row) == 33
    prev = 0.099
    for p, q, z in row:
        assert 0.148 < z - prev < 0.183
        x, a, b = (np.array(p) + q) * 0.5
        for y in np.linspace(a + 0.146, b - 0.146, 17):
            grade(key, x, y, z, 0.009)
        prev = z
    assert abs(landing - prev) < 0.003
walk(
    "upper walk",
    [(-75.081, 321.193), (-84.385, 321.135), (-94.825, 320.683), (-102.487, 320.681)],
    1.513,
    landing,
)
walk(
    "gallery",
    [(-78.73, 337.86), (-95.781, 337.664), (-95.768, 328.664), (-109.019, 328.612)],
    1.026,
    landing,
)
walk(
    "court", [(-127.991, 328.672), (-141.379, 328.621), (-145.883, 322.036), (-153.743, 321.694)], 1.119
)
walk("north flank", [(-59.339, 367.209), (-168.783, 367.115)], 0.852)
walk("arch", [(-154.776, 311.341), (-154.913, 337.215)], 1.191, landing)
x = -109.123
for j in range(33):
    w = 0.434 + (2.113 if j in (10, 21) else 0)
    z = landing - (j + 1) * (landing - 0.099) / 33
    for y in np.linspace(326.138, 331.196, 11):
        grade("inner treads", x - w / 2, y, z, 0.009)
    x -= w
for j in range(3):
    for y in np.linspace(317.57 + 8 * j, 324.519 + 8 * j, 19):
        for z in (11.633, 12.842, 14.211):
            test("truss panes", (-88.45, y, z), (-91.27, y, z), 0, -90.209, 0.147)
# Verify the horizontal ledge for the whole length rather than just its ends.
for y in np.linspace(291.851, 355.969, 119):
    grade("balcony", -89.645, y, 19.854, 0.046, 2.019)
for y in np.linspace(303.52, 304.33, 14):
    for z in np.linspace(8.767, 9.293, 7):
        test("emblem", (-72.569, y, z), (-74.672, y, z), 0, -74.102, 0.024)
labels = []
for obj in sorted(s.objects, key=lambda o: o.name):
    if not obj.name.startswith("四教 · 手书"):
        continue
    co = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get("co", co.ravel())
    M = np.array(obj.matrix_world)
    X, Y, Z = (co @ M[:3, :3].T + M[:3, 3]).T
    tests["letters"] += 1
    if not (
        -74.517 < X.min() < -74.238
        and -74.149 < X.max() < -74.089
        and 298.948 < Y.min() < Y.max() < 308.492
        and 7.336 < Z.min() < Z.max() < 8.462
    ):
        issues.append(
            [
                "letters",
                float(X.min()),
                float(Y.min()),
                float(Z.max()),
                obj.name,
                [X.max(), Y.max(), Z.min()],
            ]
        )
    labels.append(
        [obj.name, [round(float(v), 4) for v in (X.min(), Y.min(), Z.min(), X.max(), Y.max(), Z.max())]]
    )
assert len(labels) == 10
initial = len(busy)
for offset in (128, 319):
    if not busy:
        break
    wait, busy = busy, []
    s.frame_set(s.frame_current + offset)
    world = rays()
    for item in wait:
        tests[item[0]] -= 1
        test(*item)
issues.extend([[r[0], *r[1][:2], r[4], "passing", r[1]] for r in busy])
out = dict(
    revision=v,
    flowering=flowering,
    paths=paths,
    tests=dict(tests),
    letters=labels,
    occluded_first_pass=initial,
    issues=issues,
)
(root / "data/metadata" / (v + ("-bloom.json" if flowering else "-xinzhi.json"))).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("XINZHI", v, tests, len(issues), issues[:3])
assert not issues
