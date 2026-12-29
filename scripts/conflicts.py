"""Research only. Summarise unmatched candidates. Export no footprint or geographic coordinate."""

import json
from pathlib import Path

import shapely
from geo import project
from shapely.geometry import shape
from site_data import candidates, read

items = list(read())
boundary = next(f.g for f in items if f.uid == "r9347156")
pool = next(f.g for f in items if f.uid == "w512992156")
building = shapely.union_all([f.g for f, t in candidates(items)])
rows = []
for f in json.loads(Path("data/raw/overture-building.geojson").read_text())["features"]:
    source = f["properties"]["sources"][0]["dataset"]
    if source == "OpenStreetMap":
        continue
    geom = shapely.transform(shape(f["geometry"]), project, interleaved=False)
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    if boundary.contains(geom.centroid):
        rows.append((geom.area, geom.intersection(building).area, geom.intersection(pool).area, source))
summary = dict(
    method="Centroid in OSM r9347156, compare positive areas with OSM buildings and old pool. Diagnostic only.",
    sources=sorted({r[3] for r in rows}),
    count=len(rows),
    overlaps_solid=sum(x[1] > 0 for x in rows),
    larger_than_200m2=sum(x[0] > 200 for x in rows),
    largest_m2=round(max(rows)[0], 1),
    largest_overlaps_old_pool=max(rows)[2] > 0,
)
print(summary)
Path("data/metadata/conflicts.json").write_text(json.dumps(summary, indent=2) + "\n")
