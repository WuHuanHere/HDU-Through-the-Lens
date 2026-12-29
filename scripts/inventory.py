"""Reproducible on-site building ledger, provenance and plan validation (not a survey)."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

from geo import local, origin, project, projection
from pyproj import Transformer
from reel import cuts, total
from site_data import candidates, far_field, fitted, polygons, read

parser = argparse.ArgumentParser()
parser.add_argument("--edition", type=int, default=8)
args = parser.parse_args()
suffix = f"-xiasha{args.edition:02}" if args.edition >= 9 else ""
out = Path("data/metadata")
items = list(read())
boundary = next(f.g for f in items if f.uid == "r9347156")
parts = sorted(polygons(boundary), key=lambda p: -p.area)


def parcel(f):
    return next(
        (
            label
            for label, p in zip(["教学区", "文一苑", "东侧研究生区"], parts)
            if p.contains(f.g.centroid)
        ),
        "周边",
    )


def overlaps(records):
    ons = [f for f, t in records if t["building_type"] != "context"]
    report = []
    for i, f in enumerate(ons):
        for g in ons[:i]:
            if not f.g.intersects(g.g):
                continue
            common = f.g.intersection(g.g).area
            if common > 0.1:
                report.append([f.uid, g.uid, round(common, 2)])
    return report


before = list(candidates(items))
after = fitted(items)
if args.edition >= 9:
    from revisions import apply

    apply(after, args.edition)
far = list(far_field(after))
if args.edition >= 28:
    from skyline_height import apply as context

    context(far)
fields = [
    "osm",
    "parcel",
    "label",
    "building_type",
    "storeys",
    "height_m",
    "height_basis",
    "reference",
    "x_m",
    "y_m",
    "source_m2",
    "model_input_m2",
    "correction",
    "area_removed_m2",
    "lod",
    *(["status"] if suffix else []),
]
source = {f.uid: f.g for f, t in before + far}
rows = []
for f, t in after + far:
    x, y = f.xy
    rows.append(
        dict(
            **t,
            parcel=parcel(f),
            x_m=round(x, 2),
            y_m=round(y, 2),
            source_m2=round(source[f.uid].area, 2),
            model_input_m2=round(f.g.area, 2),
            lod="outer"
            if len(rows) >= len(after)
            else "background"
            if t["building_type"] == "context"
            else "campus",
        )
    )
with (out / f"buildings{suffix}.csv").open("w", newline="") as fp:
    writer = csv.DictWriter(fp, fieldnames=fields, lineterminator="\n" if suffix else "\r\n")
    writer.writeheader()
    writer.writerows(rows)
assert len({x["osm"] for x in rows}) == len(rows)
assert not overlaps(after)
back = Transformer.from_crs(local, 4326, always_xy=True).transform
err = max(math.dist((x, y), project(*back(x, y))) for x, y in [f.xy for f, t in after])
assert err < 0.00001
assert math.hypot(*project(*origin)) < 0.00001
for crs in ["GCJ-02", "BD-09", 4490]:
    try:
        projection(crs)
    except ValueError:
        continue
    raise AssertionError(crs)
atlas = dict(
    local_wkt=local.to_wkt(),
    areas_m2=[round(p.area, 2) for p in parts],
    by_parcel=Counter(x["parcel"] for x in rows),
    by_lod=Counter(x["lod"] for x in rows),
    height_basis=Counter(x["height_basis"] for x in rows if x["lod"] == "campus"),
    source_overlaps_above_01m2=overlaps(before),
    fitted_overlaps_above_01m2=overlaps(after),
    max_roundtrip_m=err,
)
(out / (f"plan{suffix}.json" if suffix else "geometry.json")).write_text(
    json.dumps(atlas, ensure_ascii=False, indent=2) + "\n"
)
print(atlas["by_parcel"], atlas["by_lod"], atlas["height_basis"], round(err, 8))
with (out / "shots.csv").open("w", newline="") as fp:
    w = csv.writer(fp)
    w.writerow(
        ["camera", "weather", "in", "out", "mm", "position_a", "target_a", "position_b", "target_b"]
    )
    w.writerows(cuts())
assert list(range(1, total + 1)) == [j for _, _, a, b, *cs in cuts() for j in range(a, b + 1)]
