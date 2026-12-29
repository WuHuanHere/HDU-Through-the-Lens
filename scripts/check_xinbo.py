"""No.7. Through paths, well and door headroom in the evaluated saved file."""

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
dg = bpy.context.evaluated_depsgraph_get()
rays = LocalRays(s, dg, (41, 429, -2, 191, 522, 34), pitch=6)
tests = Counter()
issues = []
ground = []


def probe(key, p, q, z, eps):
    tests[key] += 1
    obj, hit = rays.hit(Vector(p), Vector(q), 4)
    if not obj or abs(hit[2] - z) > eps:
        issues.append([key, list(map(float, np.round(p, 4))), obj, hit, z])
    return hit


def route(name, line, half):
    xy = np.array(line)
    for p, q in zip(xy, xy[1:]):
        u = q - p
        n = np.linalg.norm(u)
        normal = np.array([-u[1], u[0]]) / n
        for j in [-half, 0, half]:
            for a in np.linspace(p + j * normal, q + j * normal, ceil(n / 0.314) + 1):
                y = probe(name, (*a, 2.216), (*a, -0.16), 0.093, 0.037)
                if y:
                    ground.append(float(y[2]))


# West entry and courtyard gap, then w545022483 and w545022482.
route(
    "through",
    [
        (47.49, 466.412),
        (52.1, 466.36),
        (74.759, 466.8555),
        (134.62, 466.86),
        (140.25, 467.74),
        (147.36, 466.27),
        (150.62, 462.43),
        (155.36, 457.72),
        (159.21, 451.82),
        (162.18, 447.4),
        (168.15, 447.09),
        (172.72, 446.86),
    ],
    0.434,
)
route("printing", [(154.77, 434.43), (157.43, 440.03), (158.92, 445.34), (162.18, 447.4)], 0.39)
for x in np.linspace(127.03, 151.24, 23):
    for y in np.linspace(489.42, 497.44, 9):
        probe("sky", (x, y, 30.0), (x, y, -0.2), 0.108, 0.009)
    for h in [3.047, 6.719, 10.747, 14.788]:
        for y in [487.62, 499.145]:
            probe("gallery", (x, y, h + 2.263), (x, y, h - 0.18), h, 0.012)
for y in np.linspace(455.42, 475.11, 31):
    for x in [121.76, 122.601, 123.352]:
        probe("bridge", (x, y, 6.313), (x, y, 3.235), 4.048, 0.008)
for y in np.linspace(491.779, 495.43, 14):
    for x in np.linspace(158.566, 160.73, 9):
        probe("lanai", (x, y, 5.491), (x, y, 2.773), 3.047, 0.016)
        probe("lower", (x, y, 2.173), (x, y, 0.025), 0.107, 0.015)
for title, x, y, z, w, h, x0 in [
    ("east", 157.96, 503.35, 16.415, 0.75, 0.63, 163.0),
    ("plate", 160.86, 493.54, 6.547, 1.733, 0.433, 164.0),
    ("shop", 159.0, 444.768, 5.094, 5.521, 1.165, 162.19),
]:
    for a in np.linspace(-0.5, 0.5, 19):
        for c in np.linspace(-0.5, 0.5, 9):
            tests[title] += 1
            obj, hit = rays.hit(
                Vector((x0, y + a * w, z + c * h)), Vector((x - 0.32, y + a * w, z + c * h)), 5
            )
            if not obj or abs(hit[0] - x) > 0.123:
                issues.append([title, obj, hit, round(y + a * w, 4), round(z + c * h, 4)])

out = dict(
    revision=s["revision"],
    tests=dict(tests),
    issues=issues,
    ground_range=[min(ground), max(ground)],
    rays=rays.calls,
)
(root / "data/metadata" / (s["revision"] + "-xinbo.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("XINBO", tests, len(issues), issues[:3])
assert not issues
