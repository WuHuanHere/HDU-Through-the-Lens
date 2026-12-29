"""Versioned changes after the film. No survey or third-party geometry in these estimates."""

import json
from pathlib import Path

from shapely import Point, box, union_all

POOL = "w512992156"
TOWERS = {"w1493378399", "w1493378400"}
GROUP = "32 · 服务 | Facilities"


def tower_labels(buildings):
    for f, t in buildings:
        if f.uid in TOWERS:
            t.update(
                building_type="dorm",
                storeys=13,
                height_m=42.9,
                height_basis="13 planned storeys × assumed 3.3 m. Construction status unverified.",
                reference="Guangsha 2025-01 p. 2 + HDU 2024-12",
                status="设计体量 · 竣工和外观待核",
            )


def revise(kit, items, buildings):
    tower_labels(buildings)
    light = kit.info.get("daylight")
    old = next(f for f in items if f.uid == POOL)
    x, mid = old.xy
    south = mid - 30
    north = mid + 61
    left, right = x - 17.2, x + 17.2
    hall = box(left, south, right, north)
    boundary = next(f.g for f in items if f.uid == "r9347156")
    assert boundary.covers(hall)
    assert all(f.g.disjoint(hall) for f, t in buildings)
    assert all(f.g.disjoint(hall) for f in items if f["highway"])
    exclude = hall.buffer(3)
    instances = kit.info["instances"]
    kept = [
        r for r in instances if not (r[1].startswith("Tree ") and exclude.contains(Point(r[2][:2])))
    ]
    kit.info["instances"] = kept
    meta = dict(
        basis="HDU 2022 opening + 2022-04-11 secondary source. Envelope, façade and layout inferred.",
        anchor=POOL,
        confidence="Low · geometry estimate",
    )
    low_roof = kit.info.get("edition", 0) >= 62
    if low_roof:
        meta.update(
            basis="HDU 2022 and secondary pool sizes, 0203 and a partial overlap on 3D-GloBFP X 2434 row 1146683. Separate low roof is provisional."
        )
    # Assumed long axis based on the old pool. Keep independently editable shell and water.
    pools = [(mid, 25, 50), (mid + 44, 23, 25)]
    holes = [box(x - w / 2, y - d / 2, x + w / 2, y + d / 2) for y, w, d in pools]
    with kit.mesh(GROUP, "游泳健身中心 · 池岸", **meta) as b:
        b.solid(hall.difference(union_all(holes)), -0.2, 0.66, "concrete", "tile")
        for g in holes:
            b.plane(g.buffer(0.26, join_style=2).difference(g), 0.67, "white")
        for j in range(3):
            b.box(
                right + 0.56 - j * 0.18,
                north - 7,
                0.07 + 0.195 * j,
                1.14 - 0.36 * j,
                7,
                0.195,
                "granite",
            )
    for (y, w, d), pool, label in zip(pools, holes, ["标准池", "训练池"]):
        with kit.mesh(GROUP, "游泳健身中心 · " + label, **meta) as b:
            b.solid(pool, 0.08, 0.577, "jade", "pool" if light else "lake")
            for j in range(1, 8):
                u = x + w * (j / 8 - 0.5)
                for k in range(int(d)):
                    v = y - d / 2 + k
                    m = "red" if k < 4 or k >= d - 4 else ("white" if k % 2 else "blue")
                    b.rod((u, v, 0.606), (u, v + 1, 0.606), 0.047, m, 6)
    with kit.mesh(GROUP, "游泳健身中心 · 外围护（推定）", **meta) as b:
        for side in (-1, 1):
            a = x + side * 17.02
            b.box(a, (north + south) / 2, 0.66, 0.34, 91, 2.65, "cream")
            b.box(a, (north + south) / 2, 3.31, 0.12, 91, 5.75, "daylight" if light else "reflect")
            b.box(a, (north + south) / 2, 9.06, 0.34, 91, 1.16, "white")
            for j in range(57):
                b.box(a + side * 0.095, south + j * 91 / 56, 3.28, 0.11, 0.07, 5.82, "steel")
            for j in range(15):
                b.box(a + side * 0.105, south + j * 6.50, 0.09, 0.46, 0.55, 10.13, "white")
            for z in (3.31, 6.13, 9.02):
                b.box(a + side * 0.145, (south + north) / 2, z, 0.23, 91, 0.13, "silver")
            v = south + 0.14 if side == -1 else north - 0.14
            b.box(x, v, 0.66, 34, 0.26, 9.56, "cream")
            b.box(x, v + 0.144 * side, 5.4, 30, 0.08, 3.63, "reflect")
            for j in range(21):
                b.box(x - 15 + 1.5 * j, v + side * 0.22, 5.35, 0.1, 0.14, 3.75, "silver")
        b.box(right + 0.06, north - 7, 0.66, 0.15, 5.4, 2.78, "glass")
        for j in range(5):
            b.box(right + 0.175, north - 9.7 + j * 1.35, 0.66, 0.12, 0.09, 2.79, "silver")
        b.box(right + 0.8, north - 7, 3.5, 2.4, 8, 0.24, "white")
    with kit.mesh(GROUP, "游泳健身中心 · 屋架（推定）", **meta) as b:
        if light:
            for u in (x - 13, x - 6, x + 6, x + 13):
                b.box(u, south + 45.5, 8.43, 0.06, 90, 0.115, "steel")
                for k in range(14):
                    v = south + 3.25 + 6.5 * k
                    b.box(u, v, 8.33, 0.28, 3.8, 0.13, "silver")
                    b.box(u, v, 8.31, 0.21, 3.57, 0.02, "white")
                    for j in (-1, 1):
                        b.cyl(u, v + j * 1.72, 8.46, 1.81, 0.019, "zinc", 6)
        for j in range(15):
            v = south + j * 6.5
            b.box(x, v, 8.94, 34, 0.20, 0.21, "white")
            for i in range(16):
                a = x - 16.8 + i * 2.1
                b.rod(
                    (a, v, 9.06 if i % 2 == 0 else 10.21),
                    (a + 2.1, v, 10.21 if i % 2 == 0 else 9.06),
                    0.075,
                    "white",
                )
    with kit.mesh(GROUP, "游泳健身中心 · 上部体量（推定）", **meta) as b:
        if low_roof:
            from grandstand import swimming_roof

            swimming_roof(b, x, south, north)
        else:
            b.box(x, south + 45.5, 10.21, 35.46, 92, 0.44, "silver")
            for i in range(35):
                b.box(x - 17 + i, south + 45.5, 10.65, 0.062, 92, 0.065, "steel")
            # Provisional two-level upper block over the northern bays.
            b.box(x, north - 19.8, 10.65, 31.8, 38.4, 7.35, "cream")
            for z in (11.62, 15.13):
                for side in (-1, 1):
                    b.box(x + side * 15.92, north - 19.8, z, 0.12, 36, 2.29, "glass3")
                    b.box(x, north - 19.8 + side * 19.22, z, 28, 0.12, 2.29, "glass3")
                    for j in range(25):
                        b.box(x + side * 16.08, north - 37.8 + 1.5 * j, z, 0.37, 0.105, 2.42, "white")
                    for j in range(21):
                        b.box(
                            x - 14 + 1.4 * j, north - 19.8 + side * 19.34, z, 0.12, 0.3, 2.42, "white"
                        )
            b.box(x, north - 19.8, 18, 32.7, 39.2, 0.39, "cap")
            b.box(x, north - 19.8, 18.39, 31.6, 38.1, 0.06, "roof")
    report = dict(
        replaces="xiasha08",
        towers=[dict(t, footprint_m2=round(f.g.area, 1)) for f, t in buildings if f.uid in TOWERS],
        aquatics=dict(
            meta,
            bounds=list(hall.bounds),
            pools_xy_width_length=[[x, *p] for p in pools],
            excluded_trees=len(instances) - len(kept),
            footprint_m2=round(hall.area, 1),
            height_estimate_m=13.07 if low_roof else 18.45,
            scope="shell, roof trusses, deck, pool surfaces and lanes. No tanks, interiors or MEP.",
            checked="building and highway plan intersections zero, covered by r9347156",
        ),
    )
    Path("data/metadata/facilities.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
