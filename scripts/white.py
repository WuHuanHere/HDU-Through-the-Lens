"""First independent massing checkpoint before façade construction."""

import sys

from mesh import Kit
from site_data import candidates, read

early = "--overture" in sys.argv
kit = Kit()
items = list(read(early))
with kit.mesh("01", "Terrain datum") as m:
    m.box(0, 350, -3, 3600, 3600, 3, "grass")
for f, t in candidates(items, early):
    typ = t["building_type"]
    with kit.mesh("04 · Context" if typ == "context" else "03 · Volumes", f.name or f.uid, **t) as m:
        m.solid(f.g, 0, t["height_m"], "context" if typ == "context" else "clay")
for f in items:
    if f["highway"] and f.g.geom_type == "LineString":
        with kit.mesh("02 · Network", f.name or f.uid, osm=f.uid) as m:
            m.plane(f.g.buffer(1.25 if f["highway"] in ("footway", "path") else 3), 0.075, "road")
    if f.g.area > 5 and (f["natural"] == "water" or f["leisure"] in ["pitch", "track"]):
        with kit.mesh("02 · Network", f.name or f.uid, osm=f.uid) as m:
            m.plane(f.g, 0.04, "lake" if f["natural"] == "water" else "court")
kit.write("scratch/white00.npz" if early else "scratch/white01.npz")
