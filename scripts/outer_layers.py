"""Read-only secondary OSM snapshot. Reproject with the campus transform."""

import hashlib
import json
from pathlib import Path

import shapely as shp
from geo import project
from shapely.geometry import shape
from site_data import Feature

EXTRA = Path("data/processed/landscape-29.geojson")
DESC = Path("data/metadata/landscape-29.json")
PLAN = Path("data/metadata/horizon-29.csv")
STUDY = Path("data/metadata/horizon-29.json")
LIMIT = shp.box(-3760, -2670, 4100, 3810)
PREVIOUS = shp.box(-1010, -514, 2400, 1500)


def layers():
    data = json.loads(DESC.read_text())
    for key, expected in data["preserved"].items():
        with (EXTRA.parent / key).open("rb") as fp:
            assert hashlib.file_digest(fp, "sha256").hexdigest() == expected
    features = json.loads(EXTRA.read_text())["features"]
    assert len(features) == data["count"]
    for item in features:
        g = shp.transform(shape(item["geometry"]), project, interleaved=False)
        if not g.is_valid:
            g = shp.make_valid(g)
        if g.is_empty or not g.intersects(LIMIT):
            continue
        yield Feature(item["id"], g, item["properties"])


def half_width(f):
    if f["highway"] in ("construction", "proposed", "steps") or f["tunnel"] == "yes":
        return 0.0
    try:
        w = float(f["width"])
    except ValueError:
        w = {
            "motorway": 11.25,
            "trunk": 10.611,
            "motorway_link": 6,
            "trunk_link": 6.2,
            "primary": 11.5,
            "secondary": 9.5,
            "tertiary": 8.187,
            "unclassified": 7.2,
            "residential": 6.1,
            "service": 4.9,
            "footway": 2.18,
            "cycleway": 3,
            "path": 1.912,
            "pedestrian": 4.1,
        }.get(f["highway"], 5.12)
    return min(11.5, max(1.03, 0.5 * w))


def blocks(items, boundary):
    exclude, developed, tarmac, water, parks = [], [], [], [], []
    for f in items:
        if f["building"] and f.g.area > 5:
            exclude.append(f.g)
        elif f["highway"] and half_width(f):
            tarmac.append(f.g.buffer(half_width(f), quad_segs=3))
        elif f["water"] or f["natural"] == "water":
            water.append(f.g)
        elif f["waterway"] in ("river", "canal", "stream", "drain"):
            water.append(f.g.buffer(3.5))
        elif (
            f["leisure"] in ("pitch", "park", "garden", "stadium", "track")
            or f["landuse"] in ("forest", "grass", "farmland", "construction")
            or f["natural"] in ("wood", "scrub")
        ):
            parks.append(f.g)
        elif f["landuse"] in ("industrial", "residential", "commercial", "retail"):
            developed.append(f.g)
    return dict(
        footprints=exclude,
        streets=tarmac,
        water=water,
        park=parks,
        built=developed,
        campus=[boundary.buffer(86, quad_segs=5)],
    )
