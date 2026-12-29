"""Build a small reprojection-ready ODbL snapshot. No OSM account data."""

import json
import pathlib

import osmium
import shapely
from inputs import base
from shapely.geometry import box, mapping

bounds = 120.327, 30.307, 120.365, 30.327
window = box(*bounds)
keys = set(
    "name building building:part building:levels building:material roof:shape height min_height levels highway area bridge landuse leisure sport amenity natural water waterway barrier entrance surface width lanes footway tunnel man_made historic garden:type tourism artwork_type place".split()
)
factory = osmium.geom.WKBFactory()
features = []


def in_box(loc):
    return loc.valid() and bounds[0] <= loc.lon <= bounds[2] and bounds[1] <= loc.lat <= bounds[3]


def add(o, uid, wkb):
    t = {k: v for k, v in o.tags if k in keys}
    if not t:
        return
    try:
        g = shapely.from_wkb(wkb(o))
    except RuntimeError:
        return
    if not window.intersects(g):
        return
    if g.geom_type == "MultiPolygon" and g.area > 0.001:
        return
    features.append(dict(type="Feature", id=uid, properties=t, geometry=mapping(g)))


def process(name="extent", selection=None, buildings_only=False):
    global bounds, window
    if selection is not None:
        bounds = selection
        window = box(*bounds)
    features.clear()
    for o in osmium.FileProcessor(str(base / "zhejiang.osm.pbf")).with_locations().with_areas():
        if buildings_only and (not o.is_area() or not o.tags.get("building")):
            continue
        if not len(o.tags):
            continue
        if o.is_node() and in_box(o.location):
            if any(
                k in o.tags
                for k in (
                    "natural",
                    "barrier",
                    "entrance",
                    "tourism",
                    "leisure",
                    "man_made",
                    "highway",
                    "amenity",
                )
            ):
                add(o, "n" + str(o.id), factory.create_point)
        if o.is_way() and (
            o.tags.get("highway")
            or o.tags.get("waterway")
            or o.tags.get("barrier")
            or o.tags.get("leisure") == "track"
            or o.tags.get("natural") == "tree_row"
        ):
            if any(in_box(n.location) for n in o.nodes):
                add(o, "w" + str(o.id), factory.create_linestring)
        if o.is_area() and any(in_box(r[0].location) for r in o.outer_rings()):
            add(
                o,
                ("w" if o.from_way() else "r") + str(o.orig_id()),
                factory.create_multipolygon,
            )
    out = pathlib.Path(f"data/processed/{name}.geojson")
    record = dict(
        type="FeatureCollection",
        source="© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright",
        state=(base / "zhejiang.state.txt").read_text(),
        selection_window=bounds,
        features=features,
    )
    if not any("图书馆" in f["properties"].get("name", "") for f in features):
        raise RuntimeError("AOI empty")
    if out.exists():
        raise FileExistsError("Archive snapshot before replacing it")
    out.write_text(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    print(len(features), out)


if __name__ == "__main__":
    process()
