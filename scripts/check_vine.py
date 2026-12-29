"""Test the saved scene, not an isolated sketch. No edits to its geometry.

Run on master then explore. Short static rays use the evaluated meshes at
the still frame, including each individual instance and bevel. Native film
motion, moving actors and shutter sweeps additionally use check_flight.py.
"""

import hashlib
import itertools
import json
import sys
from collections import Counter
from math import dist
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays
from vine_paths import samples, station
from vine_views import viewpoints


def content_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_year(scene, meta):
    """Check the saved material graph, local overrides and calendar values."""
    from leaf_shader import UV
    from seasons import YEAR
    from vine_year import DROP

    calendar = bpy.data.node_groups[YEAR]
    leaves = [m for m in bpy.data.materials if m.get("wenyi_leaf")]
    assert len(leaves) == scene["wenyi_leaf_layers"]
    forms = Counter(m["wenyi_leaf"] for m in leaves)
    assert set(forms) == set(DROP)
    for m in leaves:
        assert m.users and m.get("leaf_layer") and m["season_response"] == "canopy"
        nodes = m.node_tree.nodes
        assert nodes["Leaf island"].outputs["Random Per Island"].is_linked
        assert nodes["Leaf retention"].outputs[0].is_linked
        assert nodes["Winter leaf loss"].outputs[0].is_linked
        assert any(n.type == "UVMAP" and n.uv_map == UV for n in nodes)
        clocks = [n for n in nodes if n.type == "GROUP" and n.node_tree == calendar]
        assert len(clocks) == 1
        for key in ("Autumn", "Shed"):
            assert clocks[0].outputs[key].is_linked
    habits = Counter()
    adapted = Counter()
    for o in scene.objects:
        if o.type != "MESH":
            continue
        override = o.get("wenyi_crown") or o.get("wenyi_pit")
        if override:
            adapted[o.get("wenyi_crown", "street")] += 1
            layers = [s for s in o.material_slots if s.material.get("leaf_layer")]
            assert layers and all(s.link == "OBJECT" for s in layers)
            assert all(s.material.get("wenyi_leaf") == "shade" for s in layers)
            assert not any(m.get("wenyi_leaf") for m in o.data.materials)
        elif o.data.name.startswith(("Wisteria ", "Windward · ", "Upright · ")):
            kinds = {m["wenyi_leaf"] for m in o.data.materials if m.get("leaf_layer")}
            assert len(kinds) == 1 and UV in o.data.uv_layers
            habits[kinds.pop()] += 1
    assert set(habits) == {"vine", "fork", "row"}
    assert adapted["street"] == 10 and adapted["timber path"] > 0
    assert adapted["cycle court"] == len(meta["cycle_crowns"])
    values = []
    for t in (57220, 57338, 57464):
        scene.frame_set(t)
        values.append(
            [
                round(calendar.nodes[n].outputs[0].default_value, 6)
                for n in ("Key", "Autumn", "Shed", "Snow")
            ]
        )
    assert values[0][2:] == [0, 0] and values[1] == [1, 1, 1, 1]
    assert values[2] == [0, 0, 0, 0]
    return {
        "materials": dict(forms),
        "habits": dict(habits),
        "overrides": dict(adapted),
        "clock": values,
    }


def check():
    scene = bpy.context.scene
    assert scene["edition"] >= 73
    revision = scene["revision"]
    meta = json.loads(scene["wenyi_bays"])
    assert meta["axis"] == "w855691224" and meta["tablet"] == "n7979233390"
    assert len(meta["spine"]) == len(meta["floor"]) + 1 == 24
    assert len(meta["crossings"]) == 3 and len(meta["outer_steps"]) == 3
    assert len(meta["return_axis"]) == len(meta["return_floor"]) + 1
    scene.frame_set(scene["still_frame"])
    graph = bpy.context.evaluated_depsgraph_get()
    rays = LocalRays(scene, graph, (-86, 752, -1, 19, 801, 10), pitch=3.25)

    # A mesh with no modifiers or shape keys can share its local BVH. Keep
    # the individual transforms and world-space bounds of every placement.
    class Trees(dict):
        @staticmethod
        def key(o):
            if o.type == "MESH" and not o.modifiers and not o.data.shape_keys:
                return o.data
            return o

        def __contains__(self, k):
            return super().__contains__(self.key(k))

        def __getitem__(self, k):
            return super().__getitem__(self.key(k))

        def __setitem__(self, k, v):
            super().__setitem__(self.key(k), v)

    rays.cache = Trees()
    issues = []
    clear = Counter()
    support = Counter()
    worst = 0
    print("WENYI", revision, len(rays.cells), "local cells", flush=True)
    for route, x, y, z in samples(meta):
        start = Vector((x, y, z + 0.065))
        base, p = rays.hit(start, Vector((x, y, z - 0.107)), 5)
        if p is None or abs(z - p[2]) > 0.039:
            issues.append([route, "floor", [x, y, z], base, p])
        else:
            worst = max(worst, abs(z - p[2]))
            support[base] += 1
        name, p = rays.hit(start, Vector((x, y, z + 2.027)), 5)
        if p:
            issues.append([route, "clearance", [x, y, z], name, p])
        clear[route] += 1
    print(
        "WENYI GROUND",
        sum(clear.values()),
        "issues",
        len(issues),
        issues[:2],
        flush=True,
    )

    # Probe just beside the contact axis. A central stone or cap can sit
    # directly on the top plane; start above it and check the first receiver
    # via a second cell index containing only the actual bearing meshes.
    bearing = (
        "藤廊 · 分段铺地",
        "藤廊 · 南侧回廊与挑檐",
        "东口 · 木平台",
        "文一苑 · 小砖人行道",
        "道路 · 中心线扩宽",
        "藤廊东口 · 大板与青灰石条",
    )
    base_cells = rays.cells
    rays.cells = {
        k: [t for t in seq if t[6].name in bearing] for k, seq in base_cells.items()
    }

    def seat(label, xy, z):
        x, y = xy[:2]
        name, p = rays.hit(Vector((x, y, z + 0.064)), Vector((x, y, z - 0.092)), 6)
        if not p or abs(p[2] - z) > 0.039:
            issues.append([label, "support", [x, y, z], name, p])

    posts = 0
    for i, pt in enumerate(meta["spine"]):
        angle = meta["spine_angle"]
        for side in (-1, 1):
            # At every rise sample the upper part of the footing. The
            # masonry under the opposite side is integral to the pier.
            seat(
                "post",
                station(pt, angle, 0.073, side * meta["width"] * 0.5),
                meta["floor"][min(i, 22)],
            )
            posts += 1
    for i, pt in enumerate(meta["return_axis"][1:], 1):
        angle = meta["return_tangent"][i]
        for side in (-1, 1):
            along = 0.084 if i < len(meta["return_floor"]) else -0.084
            seat(
                "return post",
                station(pt, angle, along, side * meta["width"] * 0.5),
                meta["return_floor"][min(i, len(meta["return_floor"]) - 1)],
            )
            posts += 1
    for p in meta["bicycles"]:
        seat("cycle", p, 0.099)
    for p in meta["alley"]["sockets"]:
        seat("street tree", p, p[2])
    assert len(meta["tables"]) == 6
    for table in meta["tables"]:
        for dx, dy in itertools.product((-0.448, 0.448), (-0.592, 0.592)):
            seat(
                "table",
                station(table, meta["spine_angle"], dx, dy),
                table[2],
            )
    rays.cells = base_cells

    tablet = scene.objects["藤廊寄梦 · 凹刻"]
    assert tablet["reading"] == "藤廊寄梦" and tablet["order"] == "right to left"
    assert {m.name for m in tablet.data.materials} >= {
        "Wenyi · field",
        "Wenyi · cut",
        "Wenyi · incision",
    }
    views = []
    for key, pos, target, lens, portrait in viewpoints(meta):
        o = scene.objects[key]
        expected = (1152, 1536) if portrait else (1536, 1152)
        assert tuple(o["photo_size"]) == expected and o.type == "CAMERA"
        p = o.matrix_world.translation
        assert dist(p, pos) < 0.00012 and abs(o.data.lens - lens) < 0.0001
        forward = o.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        assert forward.dot((Vector(target) - p).normalized()) > 0.999999
        for d in itertools.product((-1, 0, 1), repeat=3):
            if not any(d):
                continue
            obj, pt = rays.hit(p, p + Vector(d).normalized() * 0.272)
            if obj:
                issues.append([key, "near plane", d, obj, pt])
        obj, pt = rays.hit(p, p + forward * 0.846)
        if obj:
            issues.append([key, "optical axis", obj, pt])
        views.append(key)
    eye = scene.objects["VineScript"].matrix_world.translation
    cuts = [
        p
        for p in tablet.data.polygons
        if tablet.data.materials[p.material_index].name == "Wenyi · cut"
        and p.normal.z > 0.48
    ]
    assert len(cuts) > 240
    visible = 0
    for face in cuts[:: max(1, len(cuts) // 160)]:
        tip = tablet.matrix_world @ face.center
        name, point = rays.hit(eye, tip + (tip - eye).normalized() * 0.03, 5)
        if name == tablet.name and dist(tip, point) < 0.003:
            visible += 1
    if visible < 96:
        issues.append(["VineScript", "visible inlay samples", visible])
    pits = [o for o in scene.objects if o.get("wenyi_pit")]
    assert sorted(o["wenyi_pit"] for o in pits) == list(range(1, 11))
    for o in pits:
        assert any(
            m.link == "OBJECT" and m.material.name.endswith("/ base")
            for m in o.material_slots
        )
        assert any(m.name.endswith("Bark") for m in o.data.materials)
        assert dist(o.location, meta["alley"]["sockets"][o["wenyi_pit"] - 1]) < 0.00013
    assert any(
        o.data.name == "Forked · E" and o.get("lime_base")
        for o in scene.objects
        if o.type == "MESH"
    )
    wet = []
    for frame in (1002, 1003, 1004, 1008):
        scene.frame_set(frame)
        levels = [
            bpy.data.materials["Wenyi · " + k]
            .node_tree.nodes["Wetness"]
            .outputs[0]
            .default_value
            for k in (
                "white",
                "concrete",
                "ceramic",
                "plank",
                "cross",
                "table",
                "slate",
                "granite",
                "floor",
            )
        ]
        road = (
            bpy.data.materials["road"]
            .node_tree.nodes["Wetness"]
            .outputs[0]
            .default_value
        )
        assert all(abs(t - road) < 1e-5 for t in levels)
        wet.append(round(road, 4))
    assert max(wet) > min(wet)
    season = check_year(scene, meta) if revision.startswith("xiasha") else None
    rec = {
        "revision": revision,
        "scene_sha256": content_hash(Path(bpy.data.filepath)),
        "construction_sha256": hashlib.sha256(scene["wenyi_bays"].encode()).hexdigest(),
        "source": meta["axis"],
        "tablet": meta["tablet"],
        "photos": views,
        "lanes": dict(clear),
        "floor_hits": dict(support),
        "rays": rays.calls,
        "tests": rays.intersections,
        "max_offset_m": round(worst, 6),
        "posts": posts,
        "tables": 6,
        "sockets": len(pits),
        "bicycles": len(meta["bicycles"]),
        "inlay": visible,
        "wet": wet,
        "season": season,
        "issues": issues,
    }
    dest = root / "data/metadata" / (revision + "-vine.json")
    dest.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n")
    print(
        "WENYI CHECK",
        sum(clear.values()),
        rays.calls,
        len(issues),
        issues[:8],
        flush=True,
    )
    assert not issues
    if revision.endswith("-explore"):
        original = json.loads(
            (dest.parent / (scene["geometry_version"] + "-vine.json")).read_text()
        )
        for key, value in rec.items():
            if key not in ("revision", "scene_sha256", "tests"):
                assert value == original[key], key


if __name__ == "__main__":
    check()
