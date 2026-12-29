"""Project cleaned OSM features. Never infer a storey count silently."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import shapely
from geo import project
from mesh import polygons
from shapely.geometry import shape


@dataclass
class Feature:
    uid: str
    g: object
    tags: dict

    @property
    def name(self):
        return self.tags.get("name", "")

    @property
    def xy(self):
        return self.g.centroid.coords[0]

    def __getitem__(self, key):
        return self.tags.get(key, "")


def read(early=False, distant=False):
    p = Path(
        "data/processed/surroundings.geojson"
        if distant
        else "data/raw/overture-building.geojson"
        if early
        else "data/processed/extent.geojson"
    )
    for f in json.loads(p.read_text())["features"]:
        t = f["properties"]
        if early:
            if t["sources"][0]["dataset"] != "OpenStreetMap":
                continue
            k = t["sources"][0]["record_id"].split("@")[0]
            t = {
                "name": (t["names"] or {}).get("primary", ""),
                "building": "yes",
                "building:levels": t.get("num_floors") or "",
            }
        else:
            k = f["id"]
        g = shapely.transform(shape(f["geometry"]), project, interleaved=False)
        if not g.is_valid:
            g = shapely.make_valid(g)
        if g.geom_type == "MultiPolygon" and len(g.geoms) == 1:
            g = g.geoms[0]
        yield Feature(k, g, t)


# Principal building heights for block-out in metres. Values inferred, never surveyed.
special = {
    "w649459022": (1, 5.29, "shelter", "HDU 十景, OSM shelter"),
    "w502268388": (11, 46.2, "library", "15,6"),
    "r7465404": (2, 21, "arena", "7,6"),
    "r7465405": (2, 11, "annex", "7"),
    "w362975663": (9, 34, "admin", "4,6"),
    "r9743568": (6, 26.8, "fins", "0,14"),
    "w700999811": (2, 8.0, "podium", "0,14"),
    "w502268395": (4, 17, "student", "1,6"),
    "w648631612": (10, 36, "science", "1"),
    "w502268390": (7, 26, "hotel", "1"),
    "w547180569": (2, 10, "stand", "18"),
    "w502268385": (6, 23.1, "school", "2,6"),
    "w502268386": (6, 23.1, "school", "2,6"),
    "w502268384": (6, 23.1, "school", "6,14"),
    "w502268387": (6, 23.1, "school", "12,14"),
    "w362975664": (6, 23.1, "school", "5,12"),
    "w502268389": (5, 19.5, "school", "6"),
    "w502268394": (4, 15.6, "school", "6"),
}


def properties(f, inside):
    name = f.name
    kind = "school"
    basis = "typology estimate"
    ref = ""
    if f.uid in special:
        n, h, kind, ref = special[f.uid]
        basis = "photo inference"
    elif not inside:
        kind = "context"
        n = (
            1
            if f.g.area < 160
            else (3 + int(f.uid[1:]) % 5 if f.g.area < 1050 else 7 + int(f.uid[1:]) % 12)
        )
        h = n * 3.3
        basis = "artistic background"
    elif "餐厅" in name or "食堂" in name:
        n, h, kind = 3, 13.5, "canteen"
    elif f["building"] == "dormitory" and f.g.area < 350:
        n, h, kind = 2, 7.4, "link"
    elif "宿舍" in name or f["building"] in ("dormitory", "apartments"):
        n, h, kind = 6, 19.8, "dorm"
    elif "教研楼" in name:
        n, h, kind = 6, 23.1, "school"
    elif f.uid in ("w512993538", "w514960926", "w514960907", "w514960908", "w512993535"):
        n, h, kind = 2, 8.5, "link"
    else:
        n = 1 if f.g.area < 450 else 3
        h = n * 3.75
        kind = "service"
    if f["building:levels"]:
        try:
            n = int(float(f["building:levels"]))
            basis = "OSM levels × estimated floor height"
            h = n * (3.6 if kind == "science" else 3.25)
        except ValueError:
            pass
    if f["height"]:
        try:
            h = float(str(f["height"]).strip(" m"))
            basis = "OSM height tag"
        except ValueError:
            pass
    return dict(
        osm=f.uid,
        label=name,
        building_type=kind,
        storeys=n,
        height_m=round(h, 2),
        height_basis=basis,
        reference=ref,
    )


def candidates(features, early=False):
    boundary = next((f.g for f in features if f.uid == "r9347156"), None)
    for f in features:
        if (
            not f["building"]
            or f["building"] == "no"
            or f.g.area < 12
            or f.g.geom_type not in ("Polygon", "MultiPolygon")
        ):
            continue
        x, y = f.xy
        if not (-1010 < x < 2400 and -514 < y < 1510):
            continue
        inside = (-410 < x < 440 and 0 < y < 605) or (-406 < x < 256 and 630 < y < 924)
        if boundary is not None:
            inside = boundary.contains(f.g.centroid)
        yield f, properties(f, inside)


def far_field(buildings):
    seen = {f.uid for f, t in buildings}
    for f in read(distant=True):
        if f.uid in seen or f.g.area < 124 or f["building"] == "no":
            continue
        x, y = f.xy
        if -1010 < x < 2400 and -514 < y < 1510:
            continue
        if math.dist((x, y), (0, 370)) > 3940:
            continue
        yield f, properties(f, False)


def fitted(features, early=False):
    records = list(candidates(features, early))
    if early:
        return records
    # Two retail strips and a canteen intersect seven dormitory footprints. Keep the mapped tower
    # outlines and remove the shared area from the lower retail volumes.
    priority = shapely.union_all([f.g for f, t in records if t["building_type"] == "dorm"])
    for i, (f, t) in enumerate(records):
        if f.uid not in ("w515737242", "w515737243", "w1124671972"):
            continue
        trimmed = f.g.difference(priority.buffer(0.03, quad_segs=1))
        trimmed = shapely.union_all([g for g in polygons(trimmed) if g.area > 6])
        t["correction"] = "trimmed at dorm contact"
        t["area_removed_m2"] = round(f.g.area - trimmed.area, 3)
        records[i] = (Feature(f.uid, trimmed, f.tags), t)
    return records
