"""Compare only the gaps outside campus. Save editable approximate mass parameters
and a comparison ledger. No replacement of OSM outlines or source control points.
"""

import csv
import hashlib
import json
from collections import Counter
from math import atan2, degrees
from pathlib import Path

import numpy as np
import rasterio
import shapely as shp
from cmab import roofs, verify
from geo import local
from heights import CITY, GRID, audit, extract_grid
from outer_layers import LIMIT, PLAN, STUDY, blocks, layers
from pyproj import Transformer
from site_data import far_field, fitted, read
from skyline_survey import evaluate
from skyline_window import obtain

BOUNDS = (-3770, -2720, 4120, 3860)
TEMP = Path("scratch/analysis-29.npz")


def data():
    info = audit(GRID, False)
    verify()
    stamp = hashlib.sha256(
        (info["sha256"] + str(BOUNDS) + Path("data/metadata/cmab-977.json").read_text()).encode()
    ).hexdigest()
    if not TEMP.exists():
        a, _ = extract_grid(BOUNDS)
        b = list(roofs(BOUNDS))
        # No object arrays, shapefile data stays private.
        np.savez_compressed(
            TEMP,
            stamp=stamp,
            **{
                k: np.array([shp.to_wkb(o, hex=True) for o, i, h in d]) for k, d in [("g", a), ("c", b)]
            },
            **{k: np.array([(i, h or 0) for o, i, h in d]) for k, d in [("gh", a), ("ch", b)]},
        )
    with np.load(TEMP, allow_pickle=False) as a:
        assert str(a["stamp"]) == stamp
        return shp.from_wkb(a["g"].tolist()), a["gh"], shp.from_wkb(a["c"].tolist())


def pairs(a, b):
    k, j = shp.STRtree(b).query(a, predicate="intersects")
    ar = shp.area(shp.intersection(a[k], b[j]))
    ov = ar / (shp.area(a[k]) + shp.area(b[j]) - ar)
    dist = shp.distance(shp.centroid(a[k]), shp.centroid(b[j]))
    keep = (ov > 0.48) & (dist < 9)
    return k[keep], j[keep], ov[keep], dist[keep]


def proxy(x, y, w, d, yaw):
    from shapely.affinity import rotate

    return rotate(shp.box(x - w / 2, y - d / 2, x + w / 2, y + d / 2), yaw, origin=(x, y))


def stats(v):
    return np.percentile(v, [10, 50, 90]).round(2).tolist()


def compare():
    gb, meta, cm = data()
    a = list(read())
    items = list(layers())
    near = fitted(a)
    campus = next(f.g for f in a if f.uid == "r9347156")
    original = np.array(
        [f.g for f, t in near + list(far_field(near)) if f["building"] != "train_station"]
    )
    exclude = blocks(items, campus)
    placed = {key: shp.STRtree(value) for key, value in exclude.items()}
    seen, other, scores, gaps = pairs(gb, cm)
    # OSM regional checks only. Never solve or apply a bulk translation.
    primary, idx, _, delta = pairs(original, gb)
    centres = shp.centroid(original[primary])
    tests = shp.STRtree(centres)
    dx = shp.get_coordinates(shp.centroid(gb[idx])) - shp.get_coordinates(centres)
    hits = {int(j): (s, d) for j, s, d in zip(seen, scores, gaps)}
    log = Counter()
    pool = []
    width = LIMIT.buffer(-10)
    sha = audit(CITY, False)["sha256"]
    tile, header = obtain()
    ranges = {(q["first"], q["last"]) for q in header["partial_ranges"]}
    with rasterio.open(CITY) as ds, rasterio.open(tile) as cn:
        tr = Transformer.from_crs(local, cn.crs, always_xy=True).transform

        def check(g):
            # Skip windows with a single pixel in an unverified TIFF block.
            from rasterio.features import geometry_window

            geom = shp.transform(g, tr, interleaved=False)
            w = geometry_window(cn, [geom])
            h0, w0 = cn.block_shapes[0]
            for row in range(int(w.row_off // h0), int((w.row_off + w.height - 1) // h0) + 1):
                for col in range(int(w.col_off // w0), int((w.col_off + w.width - 1) // w0) + 1):
                    off, size = [
                        int(cn.get_tag_item(f"BLOCK_{key}_{col}_{row}", "TIFF", bidx=1))
                        for key in ("OFFSET", "SIZE")
                    ]
                    if (off, off + size - 1) not in ranges:
                        return False
            total, positive, mid, _, _ = evaluate(cn, geom)
            return mid if positive >= 5 and positive >= 0.68 * total and mid >= 6.5 else False

        tf = Transformer.from_crs(local, ds.crs, always_xy=True).transform
        for i, g in enumerate(gb):
            row, h = meta[i]
            if (
                g.area < 152
                or g.area > 15300
                or h < 3.6
                or h > 177
                or not width.contains(g)
                or g.geom_type != "Polygon"
            ):
                log["size or shape"] += 1
                continue
            if len(placed["campus"].query(g, predicate="intersects")):
                log["campus and margin"] += 1
                continue
            if len(placed["footprints"].query(g, predicate="dwithin", distance=4)):
                log["near OSM building"] += 1
                continue
            if any(
                len(placed[tag].query(g, predicate="dwithin", distance=1.217))
                for tag in ("streets", "water", "park")
            ):
                log["road, water or green"] += 1
                continue
            checks = tests.query(g.centroid, predicate="dwithin", distance=767)
            if len(checks) < 4 or np.median(delta[checks]) > 5.94:
                log["unsupported district"] += 1
                continue
            inside = len(placed["built"].query(g.centroid, predicate="intersects")) > 0
            iou, err = hits.get(i, (0, None))
            coverage, valid, med, high, span = evaluate(ds, shp.transform(g, tf, interleaved=False))
            panel = valid >= 4 and valid >= 0.55 * coverage and (span or 0) < max(9, 0.31 * med)
            # Where the time panel is missing, allow an additional, separately
            # flagged class only in land explicitly mapped as developed, near
            # at least eight OSM correspondences and high CNBH occupancy.
            cn_support = check(g) if inside and not (iou or panel) and len(checks) >= 8 else None
            if not (iou or panel or cn_support):
                log["no second support"] += 1
                continue
            b = g.minimum_rotated_rectangle
            ratio = g.area / b.area
            if ratio < 0.463:
                log["too irregular"] += 1
                continue
            coords = np.asarray(b.exterior.coords)
            edges = np.diff(coords, axis=0)[:2]
            scale = np.linalg.norm(edges, axis=1)
            yaw = int(round(degrees(atan2(*edges[np.argmax(scale)][::-1])))) % 180
            w, d = np.floor(np.sort(scale)[::-1] * np.sqrt(ratio) * 0.964)
            x, y = map(round, b.centroid.coords[0])
            if d < 6 or w > 149 or w / d > 7.4:
                log["slender"] += 1
                continue
            shape = proxy(x, y, w, d, yaw)
            if shape.intersection(g).area < 0.79 * shape.area:
                log["no compact box"] += 1
                continue
            if any(
                len(placed[tag].query(shape, predicate="dwithin", distance=1.625))
                for tag in ("campus", "footprints", "streets", "water", "park")
            ):
                log["approximation blocked"] += 1
                continue
            if panel:
                height = round(0.7 * h + 0.3 * med)
            elif cn_support and h < 36:
                height = round(0.68 * h + 0.32 * cn_support)
            else:
                height = round(h)
            pool.append(
                (
                    shape,
                    dict(
                        row=int(row),
                        x_m=x,
                        y_m=y,
                        width_m=int(w),
                        depth_m=int(d),
                        yaw_deg=yaw,
                        height_m=height,
                        check_n=len(checks),
                        check_gap_m=round(float(np.median(delta[checks])), 1),
                        in_developed=int(inside),
                        support="both"
                        if iou and panel
                        else "CMAB"
                        if iou
                        else "panel"
                        if panel
                        else "OSM land use + CNBH",
                        cn_p50=cn_support or "",
                        other_iou=round(float(iou), 2) if iou else "",
                        other_delta_m=round(float(err), 2) if iou else "",
                        panel_pixels=valid,
                        panel_median_m=med or "",
                        glo_height_m=round(h, 1),
                    ),
                )
            )
    tr = shp.STRtree([a for a, b in pool])
    keep = set()
    rows = []
    for i, (g, t) in sorted(
        enumerate(pool), key=lambda x: (x[1][1]["support"] != "both", -x[1][0].area, x[1][1]["row"])
    ):
        if keep.intersection(tr.query(g, predicate="dwithin", distance=2.583).tolist()):
            log["neighbouring proxy"] += 1
            continue
        keep.add(i)
        rows.append(t)
    rows.sort(key=lambda r: r["row"])
    out = dict(
        source="Che et al. Part X v3, CC BY 4.0. CMAB (verification only). Papini et al. CC0. OSM © OpenStreetMap contributors, ODbL. See SOURCES.md.",
        date="2026-12-13",
        bounds=BOUNDS,
        glo_count=len(gb),
        cmab_count=len(cm),
        panel_sha256=sha,
        paired_with_cmab=len(seen),
        osm_checks=len(delta),
        osm_median_xy_difference_m=np.median(dx, axis=0).round(3).tolist(),
        delta_q10_q50_q90_m=stats(delta),
        height_q10_q50_q90_m=stats([r["height_m"] for r in rows]),
        reason=log,
        retained=len(rows),
        support=Counter(t["support"] for t in rows),
        limitations="Selection bias, different dates and possible common data sources. Only distant generic masses, not reliable outlines. No names, no campus features and no inferred roads.",
    )
    assert sum(log.values()) + len(rows) == len(gb)
    with PLAN.open("w", newline="") as fp:
        writer = csv.DictWriter(fp, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    STUDY.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(out)


if __name__ == "__main__":
    compare()
