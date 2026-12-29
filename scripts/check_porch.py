"""Reopen the campus and test the public approach to the south reading hall.

Use actual meshes and first intersections. The independent centreline below
does not import the construction code, npz or hand-picked render cameras.
"""

import hashlib
import itertools
import json
import sys
from collections import Counter
from math import hypot
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays


def signature(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def hem_checks(obj, poses):
    """Check both sides of each cloth shell at nine blend weights."""
    mesh = obj.data
    sets = []
    for tag in ("landing_top", "landing_bottom"):
        m = mesh.materials.find(obj[tag])
        assert m >= 0
        # A shoe may have the same colour as a top. Exclude footwear.
        faces = [
            list(p.vertices)
            for p in mesh.polygons
            if p.material_index == m and poses[0][p.vertices[0], 2] > 0.4
        ]
        assert len(faces) > 100
        sets.append(faces)
    n = 9
    for t in np.linspace(0, 1, n):
        xyz = ((1 - t) * poses[0] + t * poses[1]).tolist()
        a, b = (BVHTree.FromPolygons(xyz, faces) for faces in sets)
        pairs = a.overlap(b)
        assert not pairs, (obj.name, t, len(pairs), pairs[:5])
    return n


def gallery_checks(scene, rays, summary):
    """Verify the two skins after import, including parapet and actual UVs."""
    (wall,) = [o for o in scene.objects if o.get("arc_courses")]
    mesh = wall.data
    uv = mesh.uv_layers["Course · metres"].data
    measured = []
    for p in mesh.polygons:
        if abs(p.normal.y) <= 0.92:
            continue
        for i in p.loop_indices:
            xyz = wall.matrix_world @ mesh.vertices[mesh.loops[i].vertex_index].co
            measured.append((*xyz, *uv[i].uv))
    assert len(measured) == scene["stack_loops"] > 8000
    x, _y, z, u, v = np.array(measured).T
    assert z.max() > 57.1 and z.min() < 0
    k = 2 * 3.84 / 22.43**2
    t = k * (x - 3)
    arc = (np.arcsinh(t) + t * np.hypot(t, 1)) / (2 * k)
    error = np.maximum(abs(u - arc - 0.538), abs(v - (z - 16.61) - 0.784))
    assert error.max() < 0.00002
    for px in np.linspace(-19.37, 25.37, 79):
        for height in (53.79, 54.03, 56.67):
            got, pos = rays.hit(Vector((px, 522, height)), Vector((px, 530, height)), 5)
            assert got == wall.name, (got, px, height, pos)
            summary["coping"] += 1

    rooms = [o for o in scene.objects if o.get("detail") == "reading-gallery"]
    assert len(rooms) == 18
    assert {(o["reading_row"], o["reading_side"]) for o in rooms} == {
        (j, sign) for j in range(9) for sign in (-1, 1)
    }
    lamps = [o for o in scene.objects if o.get("reading_fixture")]
    fixtures = Counter(l["reading_fixture"] for l in lamps)
    assert sum(fixtures.values()) == scene["reading_lights"]
    assert fixtures == {"shelf": 63, "porch": 21, "foyer": 5}, fixtures
    assigned = Counter()
    for lamp in lamps:
        assert lamp.type == "LIGHT" and lamp.data.type == "AREA"
        assert lamp.data.energy > 5 and lamp.visible_get() and not lamp.hide_render
        for delta in (-0.45, 0, 0.45):
            a = lamp.matrix_world @ Vector((lamp.data.size * delta, 0, 0))
            b = a + Vector((0, 0, 0.061))
            name, pos = rays.hit(a, b, 6)
            assert name and 0.012 < pos[2] - a.z < 0.041, (lamp.name, name, a, pos)
            cover = scene.objects[name]
            inv = cover.matrix_world.inverted()
            ok, _, _, poly = cover.ray_cast(inv @ a, inv @ b - inv @ a, distance=0.061)
            assert ok and poly >= 0
            mat = cover.data.polygons[poly].material_index
            assert cover.data.materials[mat].name == "stackTube", (lamp.name, name)
            if lamp["reading_fixture"] == "shelf":
                assert cover in rooms
                assigned[cover.name] += 1
            summary["diffuser"] += 1
    for o in rooms:
        count = 4 if o["reading_row"] >= 7 else 5
        assert assigned[o.name] == count * 3 * int(o["lamps"])
    return {
        "arc_uv_loops": len(measured),
        "max_uv_error_m": round(float(error.max()), 7),
        "rooms": len(rooms),
        "lit": len(assigned),
        "fixtures": dict(fixtures),
    }


def check():
    scene = bpy.context.scene
    rev = scene["revision"]
    assert scene["edition"] >= 74 and Path(bpy.data.filepath).stem == rev
    scene.frame_set(scene["still_frame"])
    rays = LocalRays(
        scene,
        bpy.context.evaluated_depsgraph_get(),
        (-55, 480, -2, 55, 549, 65),
        pitch=5,
    )
    issues = []
    summary = Counter()
    gallery = gallery_checks(scene, rays, summary)

    def hit(label, start, end, key=None):
        summary[label] += 1
        name, point = rays.hit(Vector(start), Vector(end), 5)
        detail = scene.objects[name].get("detail") if name else None
        if key == "clear" and name or key not in {None, "clear"} and detail != key:
            issues.append([label, start, name, point])
        return point

    # Count the actual treads at ten offset lines, allowing for the slight
    # arc at the foot. An 8 cm step sample cannot miss an entire 32 cm run.
    lanes = []
    for x in [-1.55, -0.65, 0.25, 1.35, 2.28, 3.73, 4.65, 5.75, 6.65, 7.55]:
        levels = []
        for i in range(179):
            y = 523.05 + i * 0.078
            p = hit("floor", (x, y, 6.7), (x, y, -0.18))
            if not p:
                issues.append(["missing support", x, y])
                continue
            h = p[2]
            if not levels or abs(h - levels[-1]) > 0.052:
                levels.append(h)
            hit("free", (x, y, h + 0.035), (x, y, h + 2.19), "clear")
        gaps = [round(b - a, 4) for a, b in itertools.pairwise(levels)]
        if len(gaps) != 26 or any(abs(d - 0.165) > 0.021 for d in gaps):
            issues.append(["steps", x, levels])
        lanes.append([x, len(gaps), min(gaps, default=0), max(gaps, default=0)])
    # Cover the folded ends too. Sample the plaza and nosing on opposite
    # sides of a smooth analytic approximation to the first stair, independent
    # of triangulation. A small gap here used to expose the underlying lawn.
    for j in range(-99, 100):
        x = 3 + j * 0.197
        u = abs(x - 3)
        edge = (
            524.815 - 2.054 * (u / 14.83) ** 2
            if u <= 14.83
            else 522.761 + 3.504 * (u - 14.83) / 7.21
        )
        for offset, expected in ((-0.08, 0.099), (0.08, 0.26)):
            y = edge + offset
            p = hit("plaza", (x, y, 0.82), (x, y, -0.12))
            if not p or abs(p[2] - expected) > 0.008:
                issues.append(["plaza", x, y, expected, p])
    for x in [1.79, 2.37, 3.81, 4.25]:
        p = hit("entrance", (x, 522, 5.79), (x, 543, 5.79), "south-lobby")
        if not p or abs(p[1] - 537.48) > 0.26:
            issues.append(["threshold", x, p])
    for sign in (-1, 1):
        for x in [0.49, 1.43, 2.71]:
            for z in (47.22, 48.06, 49.23, 50.26):
                u = 3 + sign * x
                p = hit("glass", (u, 517, z), (u, 534, z), "oculus-glass")
                if not p or not 529.46 < p[1] < 530.26:
                    issues.append(["mullion", u, z, p])
    for sign in (-1, 1):
        for n in range(15):
            hit(
                "ring",
                (3 + sign * 4.36, 519, 47.96 + n / 10),
                (3 + sign * 4.36, 532, 47.96 + n / 10),
                "oculus-stone",
            )
    for sign in [-1, 1]:
        # Recover the two slopes of the chamfer at the widest chord.
        for r, limits in [(3.832, (528.00, 528.34)), (3.38, (528.83, 529.48))]:
            u = 3 + sign * r
            pt = hit("reveal", (u, 522, 48.59), (u, 533, 48.59), "oculus-stone")
            if not pt or not limits[0] < pt[1] < limits[1]:
                issues.append(["taper", u, pt])
    hit("base", (3, 517, 44.33), (3, 534, 44.33), "oculus-stone")
    for z in (44.91, 45.57, 46.22):
        hit("post", (3, 517, z), (3, 534, z), "oculus-post")
    stone = bpy.data.materials["oculusAshlar"].node_tree
    assert "Oculus runoff" in stone.nodes and not any(
        n.type == "TEX_BRICK" for n in stone.nodes
    )

    # Two poses per character with a clamped, periodic weight. A separated
    # pair of envelopes stays separated through the linear combinations.
    cast = [o for o in scene.objects if o.get("attention")]
    assert len(cast) == scene["landing_visitors"] == 6
    for cell in rays.cells.values():
        cell[:] = [q for q in cell if not q[6].get("attention")]
    envelopes, actors = {}, {}
    for o in sorted(cast, key=lambda o: o.name):
        me = o.data
        assert me.uv_layers.get("Dress · hm08") and me.shape_keys.use_relative
        poses = []
        for block in me.shape_keys.key_blocks:
            v = np.empty((len(block.data), 3), np.float32)
            block.data.foreach_get("co", v.ravel())
            poses.append(v.astype(float))
        assert len(poses) == 2 and len(v) > 12_000
        basis, motion = poses
        distances = np.linalg.norm(basis - motion, axis=1)
        assert distances[basis[:, 2] < 0.13].max() < 0.0003 and distances.max() > 0.04
        anim = me.shape_keys.animation_data
        (curve,) = anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
        period = o["attention_period"]
        for frame in np.arange(0, period, 0.25):
            a, b = curve.evaluate(float(frame)), curve.evaluate(float(frame + period))
            assert -1e-6 < a < 1.000001 and abs(a - b) < 1e-5
        world = np.asarray(o.matrix_world)
        coords = np.vstack(poses) @ world[:3, :3].T + world[:3, 3]
        lo, hi = coords.min(axis=0), coords.max(axis=0)
        assert 534.85 < lo[1] < hi[1] < 537.13
        # Keep at least 0.31 m between an actor and the side of a doorway.
        for x, w in ((-5.08, 3.91), (3, 4.16), (11.08, 3.91)):
            assert hi[0] + 0.31 < x - w / 2 or lo[0] - 0.31 > x + w / 2
        for lower, upper in envelopes.values():
            assert max(np.max(lower - hi), np.max(lo - upper)) > 0.2
        envelopes[o.name] = (lo, hi)
        residuals = []
        for sign in (-1, 1):
            shoe = np.flatnonzero((basis[:, 0] * sign > 0.04) & (basis[:, 2] < 0.089))
            x, y, z = coords[shoe[np.argmin(basis[shoe, 2])]]
            sole = hit("stance", (x, y, z + 0.06), (x, y, z - 0.06), "inner-flight")
            if not sole or not -0.002 < z - sole[2] < 0.01:
                issues.append(["sole", o.name, sign, z, sole])
            else:
                residuals.append(round(float(z - sole[2]), 5))
        actors[o.name] = {
            "vertices": len(basis),
            "cloth_checks": hem_checks(o, poses),
            "shoe_offsets_m": residuals,
            "period": period,
            "gesture_m": round(float(distances.max()), 4),
        }

    masts = {o["mast"]: o for o in scene.objects if o.get("mast")}
    assert len(masts) == 4 and len({o.data for o in masts.values()}) == 1
    refs = json.loads((root / "data/metadata/library-porch-study.json").read_text())
    checks = {}
    for label, o in sorted(masts.items()):
        assert not o.hide_render and o.visible_get()
        x, y, z = o.location
        expected = refs["lamp_trusses"][label]["xyz"]
        diff = hypot(x - expected[0], y - expected[1])
        # Test the supporting plane around the concrete pad (not the pad).
        surfaces = []
        for u, v in [(-0.32, 0), (0.32, 0), (0, 0.32), (0, -0.32)]:
            p = hit("mast", (x + u, y + v, 0.32), (x + u, y + v, -0.12))
            surfaces.append(p[2] if p else None)
        if diff > 3.4 or any(h is None or abs(h - z) > 0.014 for h in surfaces):
            issues.append(["mast", label, diff, surfaces])
        checks[label] = {
            "position": [round(v, 4) for v in o.location],
            "plan_offset_m": round(diff, 3),
            "ground": surfaces,
        }
    panels = [
        o for o in scene.objects if o.get("detail") in ("oculus-glass", "south-lobby")
    ]
    assert len(panels) == 2
    assert all(o.data.materials.find("classGlass") >= 0 for o in panels)
    assert any(
        n.type == "BSDF_TRANSPARENT"
        for n in bpy.data.materials["classGlass"].node_tree.nodes
    )
    result = {
        "revision": rev,
        "scene_sha256": signature(Path(bpy.data.filepath)),
        "method": "First visible surfaces, tread levels along ten lines, short access, mast base and glazing checks. Static still frame.",
        "tests": dict(summary),
        "risers_and_range_m": lanes,
        "lights": checks,
        "gallery": gallery,
        "visitors": actors,
        "issues": issues,
    }
    target = root / "data/metadata" / (rev + "-porch.json")
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("LIBRARY PORCH", rev, rays.calls, len(issues), issues[:6], flush=True)
    assert not issues
    if rev.endswith("-explore"):
        other = json.loads((target.parent / (rev[:-8] + "-porch.json")).read_text())
        for key in (
            "tests",
            "risers_and_range_m",
            "lights",
            "gallery",
            "visitors",
            "issues",
        ):
            assert result[key] == other[key]


if __name__ == "__main__":
    check()
