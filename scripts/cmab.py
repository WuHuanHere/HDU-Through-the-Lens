"""Vector comparison at the native CMAB rooftop extent. No map control or geometric substitution."""

import csv
import json
import math
from pathlib import Path

import numpy as np
import shapefile
import shapely
from cmab_download import dest, stem
from cmab_download import main as verify
from geo import local, projection
from pyproj import CRS, Transformer
from revisions import apply
from shapely.geometry import shape
from site_data import fitted, read

out = Path("data/metadata")


def roofs(bounds):
    crs = CRS.from_wkt((dest / (stem + ".prj")).read_text())
    assert crs.to_epsg() == 3857
    rect = Transformer.from_crs(local, crs, always_xy=True, allow_ballpark=False).transform_bounds(
        *bounds
    )
    to = projection(crs)
    with shapefile.Reader(str(dest / (stem + ".shp"))) as s:
        assert len(s) == 124449
        assert s.bbox[0] < rect[0] < rect[2] < s.bbox[2] and s.bbox[1] < rect[1] < rect[3] < s.bbox[3]
        for record in s.iterShapeRecords(bbox=rect):
            g = shapely.transform(
                shape(record.shape.__geo_interface__), to.transform, interleaved=False
            )
            if not g.is_valid:
                g = shapely.make_valid(g)
            if g.area < 6 or not g.intersects(shapely.box(*bounds)):
                continue
            attributes = record.record.as_dict()
            h = attributes["Height"]
            yield g, int(attributes["merged_id"]), h if h and math.isfinite(h) and h > 0 else None


def evaluate():
    verify()
    features = list(read())
    boundary = next(f.g for f in features if f.uid == "r9347156")
    buildings = fitted(features)
    apply(buildings, 13)
    cropped = [(f, t) for f, t in buildings if t["building_type"] != "context"]
    window = (-1400, -1100, 3000, 2150)
    rows = list(roofs(window))
    indexes = shapely.STRtree([g for g, *_ in rows])
    within = [(g, i, h) for g, i, h in rows if boundary.contains(g.centroid)]
    output = []
    for f, t in cropped:
        common = []
        for j in indexes.query(f.g):
            g, i, h = rows[j]
            area = f.g.intersection(g).area
            if area <= 0.1:
                continue
            common.append((area / (g.area + f.g.area - area), i, h, area, g))
        common.sort(key=lambda item: (item[0], item[1]), reverse=True)
        iou, i, h, area, g = common[0] if common else (0, None, None, 0, None)
        covered = shapely.union_all([q[-1] for q in common]).intersection(f.g).area
        dx, dy = np.round(np.array(g.centroid.coords[0]) - f.xy, 2) if g is not None else (None, None)
        match = "no common area"
        if g is not None:
            match = "weak or split"
            if iou >= 0.5 and math.hypot(dx, dy) <= 10:
                match = "candidate"
        output.append(
            dict(
                osm=f.uid,
                label=t["label"],
                model_height_m=t["height_m"],
                basis=t["height_basis"],
                overlapping_roofs=len(common),
                union_coverage=round(covered / f.g.area, 4),
                best_iou=round(iou, 4),
                best_id=i,
                best_height_m=round(h, 2) if h else None,
                dx_m=dx,
                dy_m=dy,
                height_minus_model_m=round(h - t["height_m"], 2) if h else None,
                correspondence=match,
            )
        )
    # Test roof-to-footprint ambiguity in both directions.
    candidate = [q for q in output if q["correspondence"] == "candidate"]
    ids = [q["best_id"] for q in candidate]
    for q in candidate:
        if ids.count(q["best_id"]) > 1:
            q["correspondence"] = "shared roof"
    pair = [q for q in candidate if q["correspondence"] == "candidate" and q["best_height_m"]]
    delta = lambda k: [q[k] for q in pair]
    quant = lambda a: np.round(np.percentile(a, [10, 50, 90]), 2).tolist()
    summary = dict(
        source="CMAB · Zhang et al. 2025 · Figshare v2 via mirror. See cmab-977.json, CC BY 4.0. © OpenStreetMap contributors ODbL.",
        model="xiasha13",
        algorithm="Unshifted EPSG:3857 via WGS84 to local AEQD. CMAB polygons >=6 m². Positive overlap greater than 0.1 m². Highest IoU. Candidate requires IoU >=0.5, centroid gap <=10 m and no repeated roof in candidates.",
        limits="Predictions. Rooftops can be displaced by parallax or split into several polygons. Offset and height differences are diagnostics only. Do not apply as coordinate corrections or replace heights directly.",
        window_m=window,
        source_total=124449,
        roofs_in_window=len(rows),
        centroids_in_boundary=len(within),
        valid_height_in_boundary=sum(h is not None for g, i, h in within),
        osm=len(output),
        any_overlap=sum(q["overlapping_roofs"] > 0 for q in output),
        multiple=sum(q["overlapping_roofs"] > 1 for q in output),
        median_best_iou=round(float(np.median([q["best_iou"] for q in output])), 4),
        above_half=sum(q["best_iou"] >= 0.5 for q in output),
        height_comparisons=len(pair),
        p10_p50_p90_in_matched_subset_m={
            k: quant(delta(k)) for k in ["dx_m", "dy_m", "height_minus_model_m"]
        },
        mean_absolute_height_difference_m=round(
            float(np.mean(np.abs(delta("height_minus_model_m")))), 2
        ),
        unassigned_inside_200m2=sum(
            g.area > 200 and all(g.intersection(f.g).area < 0.1 for f, t in cropped)
            for g, i, h in within
        ),
        model_input="data/metadata/buildings-xiasha13.csv. Stadium height refers to pyramids, library height to the main parapet.",
    )
    with (out / "cmab-comparison.csv").open("w", newline="") as file:
        w = csv.DictWriter(file, fieldnames=list(output[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(output)
    (out / "cmab-comparison.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary, ensure_ascii=False))
    return output


if __name__ == "__main__":
    evaluate()
