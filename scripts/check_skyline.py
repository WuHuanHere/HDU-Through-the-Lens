"""Read each actual context mesh after reopening and check elevations against the height ledger."""

import csv
import json
from pathlib import Path

import bpy
import numpy as np

s = bpy.context.scene
root = Path(__file__).resolve().parents[1]
meta = root / "data/metadata"
e = s["edition"]
summary = json.loads((meta / f"skyline-{e}.json").read_text())
with (meta / f"buildings-xiasha{e}.csv").open() as fp:
    wanted = {r["osm"]: r for r in csv.DictReader(fp) if r["lod"] != "campus"}
with (meta / "context-input.csv").open() as fp:
    previous = {r["osm"]: r for r in csv.DictReader(fp)}
seen = set()
issues = []
subway = []
heights = []
tagged = 0
tower = None
for o in s.objects:
    uid = o.get("osm")
    if o.type != "MESH" or uid not in wanted:
        continue
    assert uid not in seen and not o.hide_render and np.isfinite(o.location.z)
    seen.add(uid)
    row = wanted[uid]
    assert int(row["storeys"]) == o["storeys"]
    h = float(row["height_m"])
    assert h == o["height_m"] and row["height_basis"] == o["height_basis"]
    if previous[uid]["basis"].startswith("OSM"):
        assert abs(h - float(previous[uid]["initial_m"])) < 0.001
        tagged += 1
    mesh = o.data
    v = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", v)
    z = v[2::3].astype(float) + o.location.z
    assert np.isfinite(z).all()
    bottom, top = float(z.min()), float(z.max())
    if not o["storeys"]:
        subway.append(dict(osm=uid, name=row["label"], top=round(top, 2)))
        if h != 0 or top >= 0:
            issues.append([uid, h, top])
        continue
    floor = min(abs(z - h))
    # Main parapet vs. roof of the equipment room and the 0.786 m package on top.
    equipment = min(3.08, h * 0.091) + 0.786
    if floor > 0.001 or top > h + equipment + 0.001 or bottom > 0.2:
        issues.append([uid, h, top, bottom, float(floor)])
    if uid == "w515743564":
        tower = dict(
            height=round(top, 3), storeys=o["storeys"], materials=[m.name for m in mesh.materials]
        )
        assert "studioYellow" in tower["materials"] and abs(top - 106.7) < 0.015
    heights.append(h)
assert set(wanted) == seen == set(previous)
assert len(seen) == summary["total"] == 1347 and len(subway) == summary["underground"] == 6
assert not summary["overlaps_above_001m2"] and tower and tagged == 64
rec = dict(
    revision=s["revision"],
    source_ids=len(seen),
    tagged=tagged,
    underground=subway,
    height_q10_q50_q90_m=np.round(np.percentile(heights, [10, 50, 90]), 2).tolist(),
    tower=tower,
    issues=issues,
)
(meta / (s["revision"] + "-skyline.json")).write_text(
    json.dumps(rec, ensure_ascii=False, indent=2) + "\n"
)
print("SURROUNDINGS", len(seen), tagged, len(issues), issues[:5], tower)
assert not issues
