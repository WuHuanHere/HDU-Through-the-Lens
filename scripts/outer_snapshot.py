"""Additional dated OSM selection for low-detail ground cover at the horizon.
Retain the existing campus extraction bit for bit. Only external Python uses Osmium.
"""

import hashlib
import json
from pathlib import Path

import osmium
import shapely as shp
from geo import local
from osm_levels import HASH, PBF
from pyproj import Transformer
from shapely.geometry import mapping

TARGET = Path("data/processed/landscape-29.geojson")
INFO = Path("data/metadata/landscape-29.json")
TAGS = set(
    "highway landuse bridge waterway water name natural leisure area tunnel lanes surface width layer building sport railway".split()
)
RECT = (-4030, -3020, 4390, 4220)


def checksum(file):
    with file.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def collect():
    if TARGET.exists() or INFO.exists():
        raise FileExistsError("Keep the dated selection. Use a new revision for new data.")
    assert checksum(PBF) == HASH
    tf = Transformer.from_crs(local, 4326, always_xy=True)
    bounds = tf.transform_bounds(*RECT)
    window = shp.box(*bounds)
    out = []
    fac = osmium.geom.WKBFactory()

    def add(o, uid, raw):
        try:
            g = shp.from_wkb(raw(o))
        except (RuntimeError, ValueError):
            return
        if g.is_empty or not window.intersects(g):
            return
        tags = {
            k: v
            for k, v in o.tags
            if k in TAGS and (k != "name" or "highway" in o.tags or "water" in o.tags)
        }
        out.append(
            dict(type="Feature", id=uid, version=o.version, properties=tags, geometry=mapping(g))
        )

    def close(loc):
        return loc.valid() and bounds[0] <= loc.lon <= bounds[2] and bounds[1] <= loc.lat <= bounds[3]

    for f in osmium.FileProcessor(str(PBF)).with_locations().with_areas():
        if f.is_way() and any(k in f.tags for k in ("highway", "waterway", "railway")):
            if any(close(n.location) for n in f.nodes):
                add(f, "w" + str(f.id), fac.create_linestring)
        elif f.is_area() and any(
            k in f.tags for k in ("natural", "leisure", "water", "landuse", "building")
        ):
            if any(close(r[0].location) for r in f.outer_rings()):
                add(f, ("w" if f.from_way() else "r") + str(f.orig_id()), fac.create_multipolygon)
    assert len(out) > 1900
    source = "© OpenStreetMap contributors. ODbL 1.0. https://www.openstreetmap.org/copyright"
    state = Path("data/raw/zhejiang.state.txt").read_text()
    log = dict(
        type="FeatureCollection",
        source=source,
        state=state,
        selection_window=list(bounds),
        features=out,
    )
    TARGET.write_text(json.dumps(log, ensure_ascii=False, separators=(",", ":")) + "\n")
    record = dict(
        source=source,
        state=state,
        selection_window=list(bounds),
        count=len(out),
        extraction="2026-12-13",
        pbf_sha256=HASH,
        crs="EPSG:4326",
        filter=sorted(TAGS),
        preserved={k.name: checksum(k) for k in sorted(TARGET.parent.glob("*.geojson"))},
        purpose="Extended context only. OSM land use, vegetation, open water and roads. Exclude all building outlines during inference checks.",
    )
    INFO.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    print(len(out), record["preserved"])


if __name__ == "__main__":
    collect()
