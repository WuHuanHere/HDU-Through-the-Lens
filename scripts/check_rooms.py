"""Check built room instances, real fan hub positions and bearing elevations in a saved scene."""

import json
import sys
from pathlib import Path
from statistics import median

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from studies import models

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
rooms = [o for o in s.objects if o.get("southern", False)]
assert rooms
blocks = {}
placements = set()
for o in rooms:
    assert o.matrix_world.determinant() > 0
    # The stepped footprints have multiple independent southern rows.
    # Bay numbering restarts at every row. Check duplicate placements globally.
    loc = tuple(round(float(v), 3) for v in o.matrix_world.translation)
    assert loc not in placements
    placements.add(loc)
    if o["osm"] not in ("w512991387", "w512991385"):
        continue
    key = (o["floor"], o["bay"])
    rank = blocks.setdefault(o["osm"], {})
    assert key not in rank
    rank[key] = o
cameras = models(s["edition"])["residence"]["cameras"]
checks = {}
for uid, name, levels, bays in (("w512991387", "Wenyi4S", 7, 14), ("w512991385", "Wenyi2", 6, 12)):
    by_floor = blocks[uid]
    counts = [sum(l == floor for l, _ in by_floor) for floor in range(1, levels + 1)]
    assert counts[1:] == [bays] * (levels - 1)
    assert counts[0] == (0 if name == "Wenyi2" else bays - 1)
    floors = []
    for floor in range(2, levels + 1):
        row = [by_floor[(floor, col)] for col in range(1, bays + 1)]
        for j, r in enumerate(row):
            assert r.data.name.endswith(" R" if j % 2 else " L")
            assert (r.data.name.split()[2] == "chalk") == (floor == levels)
        floors.append(round(row[0].matrix_world.translation.z, 4))
        assert max(abs(o.location.z - floors[-1]) for o in row) < 0.001
    gaps = []
    outliers = []
    for rec in cameras[name]["observations"]:
        if not rec["point"].startswith("fan "):
            continue
        j, i = map(int, rec["point"][4:].split(" / "))
        obj = by_floor[(levels + 1 - j, i)]
        fans = [
            p
            for p in obj.data.polygons
            if len(p.vertices) == 24 and obj.data.materials[p.material_index].name == "zinc"
        ]
        assert len(fans) == 2
        centre = min(fans, key=lambda p: p.center.y).center
        gap = ((obj.matrix_world @ centre) - Vector(rec["xyz"])).length
        if gap > 0.055:
            outliers.append((j, i, round(gap, 5)))
        gaps.append(gap)
    assert len(gaps) == 3 * bays
    checks[name] = dict(
        osm=uid,
        floor_counts=counts,
        upper_slab_origins_m=floors,
        fan_centres_checked=len(gaps),
        model_vs_calibration_median_m=round(median(gaps), 5),
        model_vs_calibration_max_m=round(max(gaps), 5),
        outliers=outliers,
    )
print("ROOMS", checks, flush=True)
assert not any(q["outliers"] for q in checks.values())
report = dict(
    revision=s["revision"],
    checks=checks,
    scope="Generated southern modules only. Compare actual fan-front centres to expected 3D markers; this is not a location-accuracy test. Colour role and positive determinant checked for both hands.",
)
if s["edition"] >= 25:
    import csv

    with (
        root / "data/metadata" / f"buildings-{s['revision'].removesuffix('-explore')}.csv"
    ).open() as fp:
        rows = {r["osm"]: r for r in csv.DictReader(fp)}
    tower = [o for o in rooms if o["osm"] == "w512991374"]
    count = int(rows["w512991374"]["storeys"])
    assert len(tower) == count * 20 - 1
    assert len({(o["floor"], o["bay"]) for o in tower}) == len(tower)
    courses = []
    for i in range(1, count + 1):
        tier = [o for o in tower if o["floor"] == i]
        assert len(tier) == (20 if i > 1 else 19)
        assert all((o.data.name.split()[2] == "chalk") == (i > count - 3) for o in tier)
        z = tier[0].matrix_world.translation.z
        assert all(abs(o.location.z - z) < 0.001 for o in tier)
        courses.append(round(z, 4))
    p = courses[2] - courses[1]
    assert courses[1] - courses[0] > p + 0.58 and all(
        abs(b - a - p) < 0.001 for a, b in zip(courses[1:], courses[2:])
    )
    report["tower"] = dict(rooms=len(tower), courses_m=courses, upper_white_tiers=3)
    graduate = {
        uid: row
        for uid, row in rows.items()
        if row["parcel"] == "东侧研究生区" and row["building_type"] == "dorm"
    }
    assert len(graduate) == 6
    info = {}
    for uid, row in graduate.items():
        members = [o for o in s.objects if o.get("osm") == uid and o.get("floor")]
        bases = [
            o
            for o in s.objects
            if o.type == "MESH" and o.get("osm") == uid and o.get("building_type") == "dorm"
        ]
        assert len(bases) == 1 and members
        assert abs(bases[0].dimensions.z - 0.18 - float(row["height_m"])) < 0.002
        assert set(o["floor"] for o in members) == set(range(2, int(row["storeys"]) + 1))
        assert all(o.matrix_world.determinant() > 0 for o in members)
        locs = {tuple(round(d, 3) for d in o.location) for o in members}
        assert len(locs) == len(members)
        info[uid] = dict(
            n=len(members),
            highest=max(o["floor"] for o in members),
            nominal_height_m=float(row["height_m"]),
        )
    report["graduate"] = info
    report["scope"] += (
        " End stairs, room numbers and heights are model estimates. Check actual G-group modules and nominal roof against ledger."
    )
    print("HIGH", report["tower"], info, flush=True)

(root / "data/metadata" / (s["revision"] + "-rooms.json")).write_text(
    json.dumps(report, indent=2) + "\n"
)
