"""Physical probes of the hall, plaza, ramp and the OSM through route.
Uses world geometry in the saved file, including all parked vehicles.
Checks visual continuity only. No mobility or safety certification implied.
"""

import json
import sys
from collections import Counter
from math import ceil, cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
new = s.get("edition", 0) >= 37
dg = bpy.context.evaluated_depsgraph_get()
sheet = next(o for o in s.objects if o.get("flag_action") == "flag_motion")


def pose(frame):
    s.frame_set(frame)
    m = sheet.evaluated_get(dg).data
    xyz = np.empty(3 * len(m.vertices), np.float32)
    m.vertices.foreach_get("co", xyz)
    return xyz.reshape(-1, 3)


start = pose(1)
loop = float(np.max(abs(start - pose(109))))
swing = float(np.max(np.linalg.norm(start - pose(43), axis=1)))
issues = []
if loop > 0.00005 or swing < 0.08:
    issues.append(["flag", loop, swing])
s.frame_set(s.get("still_frame", 1))
rays = LocalRays(s, dg, (167, 452, -3, 308, 610, 26), pitch=6)
runs = Counter()


def floor(key, x, y, z, tol=0.012, h=2.081, depth=0.406):
    runs[key] += 1
    o, p = rays.hit(Vector((x, y, z + h)), Vector((x, y, z - depth)), 4)
    if p is None or abs(p[2] - z) > tol:
        issues.append([key, round(x, 4), round(y, 4), round(z, 4), o, p])
    return p


def clear(key, p, q):
    runs[key] += 1
    o, x = rays.hit(Vector(p), Vector(q), 4)
    if o:
        issues.append([key, o, x])


def beam(c, theta, r):
    a = radians(theta)
    return c[0] + r * sin(a), c[1] + r * cos(a)


# w580675624, round to centimetres. Inspect the line and two parallel
# paths 0.91 m from it through the centre bay and along the forecourt.
road = np.array(
    [
        (179.88, 517.54),
        (194.72, 513.83),
        (205.62, 506.32),
        (214.9, 514.6),
        (222.49, 519.3),
        (235.04, 521.12),
        (245.66, 520.36),
        (251.69, 518.85),
        (259.87, 514.79),
        (265.25, 510.59),
        (271.95, 502.79),
        (276.83, 505.83),
        (282.65, 505.45),
    ]
)
for a, b in zip(road, road[1:]):
    dx, dy = b - a
    length = np.linalg.norm(b - a)
    for off in [-0.91, 0, 0.91]:
        v = np.array([dy, -dx]) * off / length
        for x, y in np.linspace(a + v, b + v, ceil(length / 0.21) + 1):
            floor("road", x, y, 0.091, 0.043, 2.26)
        for z in [0.251, 0.998, 1.659, 2.18]:
            clear("road span", (*(a + v), z), (*(b + v), z))

for angle in [-45.41, -0.76, 42.32]:
    for k in range(12):
        for u in [-1.12, 0, 1.12]:
            p = beam((232.7, 479.952), angle + u, 19.125 + 11.221 * (k + 0.5) / 12)
            floor("aisle", *p, -1.12 + 1.219 * (k + 1) / 12)
for a in [-65, -32, -17, 15, 30, 56]:
    for k in range(5):
        for d, z in [(0.324, 0), (1.12, -0.011)]:
            floor(
                "seat",
                *beam((232.7, 479.952), a, 19.125 + 2.13 * k + d),
                -1.12 + 1.219 * (k + 1) / 6 + z,
                # Take the soil reading below any leaf tips and verify upper bounds separately.
                h=0.0019 if (new and d > 1) else 2.081,
            )
            if d > 1 and new:
                floor(
                    "grass tips",
                    *beam((232.7, 479.952), a, 19.125 + 2.13 * k + d),
                    -1.12 + 1.219 * (k + 1) / 6 + z,
                    0.055,
                )
    for r, z in [(8.1, -0.797), (10.832, -0.907), (11.27, -1.013), (12.432, -1.116)]:
        floor("platform", *beam((231.879, 482.245), a, r), z)
for t in [0.113, 0.262, 0.455, 0.62, 0.845, 0.933]:
    for i in range(18):
        f = i * 0.044 + (0.147 if i >= 9 else 0) + 0.02
        x = (221.154 - 0.694 * f) * (1 - t) + (
            (247.29 + 0.167 * f) if new else (248.474 + 0.114 * f)
        ) * t
        y = 523.116 - 2.598 * t + 12.29 * t * (1 - t) + f * (8.67 + 2.152 * t + 5.516 * t * (1 - t))
        if new:
            y += 0.982 * t**5 * (1 - f)
        floor("stair", x, y, 0.099 + (i + 1) * (3.016 - 0.099) / 18)
for a in np.linspace(-15.1, 14.85, 53):
    for d in (1.73, 2.53, 3.547):
        floor("arcade", *beam((233.236, 491.334), a, 45.246 + d), 3.014)
for k, (a, b, count) in enumerate(
    [
        ((249.844, 526.218, 3.016), (273.728, 509.494, 0.635), 154),
        (
            (267.692, 510.997, 0.097) if new else (266.571, 511.783, 0.097),
            (272.445, 507.665, 0.635),
            42,
        ),
    ]
):
    dx, dy = (np.array(b) - a)[:2]
    for off in [-0.429, 0, 0.429]:
        v = np.array([dy, -dx, 0]) * off / (dx**2 + dy**2) ** 0.5
        for p in np.linspace(a + v, b + v, count + 2)[1:-1]:
            floor("ramp " + str(k), *p, 0.03)
for a in np.linspace(36, 214, 34):
    for r in [0.647, 1.179, 1.564]:
        floor("turn", *beam((273.087, 508.58), a, r), 0.616, 0.023)
if new:
    # Passage of the photographed tiled ramp bearing wall. Both openings and clear centre.
    origin = np.array([249.844, 526.218])
    along = np.array([23.884, -16.724])
    along /= np.linalg.norm(along)
    across = np.array([along[1], -along[0]])
    for d in np.linspace(1.5, 3.79, 13):
        p = origin + along * d
        for z in (0.39, 1.428, 2.27):
            clear("underpass", (*(p - 1.44 * across), z), (*(p + 1.44 * across), z))
    for d in np.linspace(-0.52, 0.52, 5):
        for u in [-0.464, -0.093, 0.091, 0.422]:
            floor("landing", *(origin + along * u + across * d), 3.016 - max(0, u) * 0.08167)
for a in [51.69, 52.64, 53.74, 54.77, 55.89]:
    for z in [4.317, 7.3, 11.015]:
        clear(
            "aperture",
            (*beam((233.236, 491.334), a, 43.331), z),
            (*beam((233.236, 491.334), a, 47.116), z),
        )
# Horizontal exposure and load-bearing structure under plant and canopy.
for x, y, z in [(265.238, 559.651, 19.111), (274.811, 579.763, 19.141), (225.16, 568.31, 14.948)]:
    floor("roof", x, y, z, 0.089)
for x, y in [(211.116 + j * 3.713, 582.935) for j in range(6)] + [
    ((275.193 if new else 261.981) + 3.371 * j, 537.717 if new else 540.504) for j in range(4)
]:
    floor("vent support", x, y, 14.066, 0.009, 0.008)
for j in range(3):
    x = 261.421 + j * 4.798
    for dy in (-1.379, 1.379):
        if new:
            floor("condenser footing", x, 539.061 + dy, 14.418, 0.009, 0.163)
            # Verify bearing surface adjacent to each foot and section continuity.
            # The membrane is 14 mm above the actual load-bearing slab.
            floor("membrane", x, 539.061 + dy + 0.265, 14.080, 0.004, 0.319)
            floor("roof below plant", x, 539.061 + dy + 0.265, 14.066, 0.004, 0.006)
            for dx in [-0.832, 0.832]:
                clear(
                    "space below support beam",
                    (x + dx, 538.681 + dy, 14.541),
                    (x + dx, 538.893 + dy, 14.541),
                )
                floor("support beam", x + dx, 539.061 + dy, 14.684, 0.009, 0.006)
        else:
            floor("condenser footing", x, 541.997 + dy, 14.066, 0.089, 0.44)
for j in range(11):
    if s.get("edition", 0) >= 38:
        u = 251.195 + j * 3.915
        floor("colonnade", u + 0.282, 596.211, 0.340, 0.006)
        floor("walk", u, 595.523, 0.101, 0.006)
        floor("embedded post", u, 596.211, 0.112, 0.006, 0.093)
    else:
        floor("colonnade", 251.195 + j * 3.915, 596.211, 0.079, 0.055, 0.031)
cars = [
    o
    for o in s.objects
    if (o.get("court") == "w580675627" or o.get("forecourt") == "w502268395")
    and o.get("vehicle") is not None
]
for o in cars:
    x, y, z = o.location
    lowest = min((o.matrix_world @ p.co).z for p in o.data.vertices)
    if abs(lowest - z) > 0.034:
        issues.append(["tyre", o.name, lowest, z])
    floor("parking", x, y, z, 0.016, 0.029)
out = dict(
    revision=s["revision"],
    flag=dict(loop=loop, swing=swing, vertices=len(start)),
    tests=dict(runs),
    cars=len(cars),
    issues=issues,
    rays=rays.calls,
)
(root / "data/metadata" / (s["revision"] + "-student.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("CENTRE", runs, len(cars), out["flag"], len(issues), issues[:5])
assert len(cars) >= 7 and not issues
