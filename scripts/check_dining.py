"""Inspect the saved mesh, the public-facing colonnades and the sign attachment.
Read Blender geometry in world space. Never modify a scene or skip other objects."""

import json
import sys
from math import cos, dist, sin
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
linked = [o for o in s.objects if o.get("hall") in ("B1", "B17")]
letter = sorted([o for o in linked if o.get("inscription")], key=lambda o: o["sequence"])
assert "".join(o["inscription"] for o in letter) == "梅花·江南"
assert not any(o.hide_render for o in linked)
assert len([o for o in linked if o.get("storeys") == 3]) == 2
issue = []
ray = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-211, 540, -1, 171, 735, 26))
routes = []
hosts = {"B1": (96.74424, 651.49444, 0.006914923), "B17": (-201.11521, 652.06342, -0.001337838)}


def point(host, x, y, z):
    a, b, t = hosts[host]
    return Vector((a + x * cos(t) - y * sin(t), b + x * sin(t) + y * cos(t), z))


def local(host, p):
    a, b, t = hosts[host]
    return ((p.x - a) * cos(t) + (p.y - b) * sin(t), -(p.x - a) * sin(t) + (p.y - b) * cos(t), p.z)


def walk(key, host, A, B):
    n = round(dist(A, B) * 6)
    p = point(host, *A, 1.61)
    q = point(host, *B, 1.61)
    for z in (0.35, 1.14, 1.78, 2.18):
        p.z = q.z = z
        hit, xyz = ray.hit(p, q)
        if hit:
            issue.append([key, "obstruction", hit, xyz])
    heights = []
    openings = []
    for j in range(n + 1):
        v = p.lerp(q, j / n)
        name, xyz = ray.hit(v, v - Vector((0, 0, 2.773)))
        if not name or not 0.055 <= xyz[2] <= 0.204:
            issue.append([key, "floor", j, name, xyz])
            continue
        heights.append(xyz[2])
        hit, ceil = ray.hit(v, v + Vector((0, 0, 4.56)))
        if hit:
            openings.append(ceil[2] - xyz[2])
            if ceil[2] - xyz[2] < 2.35:
                issue.append([key, "lintel", j, hit, ceil])
    delta = max(abs(x - y) for x, y in zip(heights, heights[1:]))
    if delta > 0.097:
        issue.append([key, "jump", delta])
    routes.append(
        dict(
            host=host,
            section=key,
            length_m=round(dist(A, B), 3),
            samples=len(heights),
            grade_m=[min(heights), max(heights)],
            max_step_m=round(delta, 3),
            covered=len(openings),
            height_m=round(min(openings), 3) if openings else None,
        )
    )


south = -13.0 if s.get("edition", 0) >= 34 else None
for x in (2.32, 4.771, 7.246):
    walk("recess " + str(x), "B1", (x, south or -5.381), (x, 4.206))
for x in (28.54, 31.32, 33.999):
    walk("lobby " + str(x), "B1", (x, south or -5.631), (x, 0.257))
for x in (51.978, 53.694, 55.111):
    walk("arcade " + str(x), "B17", (x, 10.606), (x, 38.515))
for y in (12.679, 13.662, 14.661, 27.196, 28.196, 29.196):
    walk("entry " + str(y), "B17", (63.16, y), (51.782, y))
glyphs = []
for o in letter:
    coords = [local("B1", o.matrix_world @ v.co) for v in o.data.vertices]
    x, y, z = zip(*coords)
    # An anchor must reach the fascia, with the highest stroke below the coping.
    if max(y) < 0.681 or max(z) > 14.14 or min(z) < 12.23:
        issue.append([o.name, "mounting"])
    if len(glyphs) and min(x) - glyphs[-1]["x_m"][1] < 0.41:
        issue.append([o.name, "spacing"])
    glyphs.append(
        dict(
            char=o["inscription"],
            x_m=[round(min(x), 3), round(max(x), 3)],
            z_m=[round(min(z), 3), round(max(z), 3)],
            back_m=round(max(y), 3),
        )
    )
data = json.loads((root / "data/metadata" / (s["revision"] + "-reproject.json")).read_text())
script = [o for o in data["CoachStudy"]["observations"] if o["point"].startswith("script ")]
assert len(script) == 8
for item in script:
    if item["depth_delta_m"] is None or abs(item["depth_delta_m"]) > 0.213:
        issue.append(["apron", item["point"], item["first_surface"], item["depth_delta_m"]])
out = dict(
    revision=s["revision"],
    issues=issue,
    sections=routes,
    checked=ray.calls,
    letters=glyphs,
    garage_first_hit_m=[o["depth_delta_m"] for o in script],
)
(root / "data/metadata" / (s["revision"] + "-dining.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("DINING", len(routes), ray.calls, len(issue), issue[:6])
assert not issue
