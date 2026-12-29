"""Supplement the context ledger. Registration and height samples are separate questions.

No raster pixels are copied to Blender. Ignore nonpositive heights and keep support
counts. A CNN prediction is not a surveyed building height.
"""

import csv
import json
from pathlib import Path

import numpy as np
import rasterio
import shapely
from geo import local
from heights import CITY, audit
from pyproj import Transformer
from rasterio.features import geometry_mask, geometry_window
from site_data import far_field, fitted, read
from skyline_window import obtain

META = Path("data/metadata")


def evaluate(d, g):
    if not shapely.box(*d.bounds).covers(g):
        return 0, 0, None, None, None
    win = geometry_window(d, [g])
    tile = d.read(window=win, masked=True)
    mask = geometry_mask([g], out_shape=tile.shape[1:], transform=d.window_transform(win), invert=True)
    centres = tile[:, mask]
    quartiles = []
    for band in centres:
        z = band.compressed()
        z = z[np.isfinite(z) & (z > 0)]
        if len(z):
            quartiles.append([len(z), *np.percentile(z, [50, 90])])
    if not quartiles:
        return int(mask.sum()), 0, None, None, None
    q = np.asarray(quartiles)
    return (
        int(mask.sum()),
        int(np.median(q[:, 0])),
        round(float(np.median(q[:, 1])), 2),
        round(float(np.median(q[:, 2])), 2),
        round(float(np.ptp(q[:, 1])), 2) if len(q) > 1 else None,
    )


def describe():
    tile, detail = obtain()
    blocks = fitted(list(read()))
    context = [(f, t) for f, t in blocks if t["building_type"] == "context"] + list(far_field(blocks))
    series = audit(CITY, False)
    with (META / "globfp-2434.csv").open() as fp:
        matches = {r["osm"]: r for r in csv.DictReader(fp) if r["lod"] != "campus"}
    assert set(matches) == set(f.uid for f, t in context)
    rows = []
    with rasterio.open(tile) as a, rasterio.open(CITY) as b:
        assert a.crs.to_epsg() == 32651 and b.crs.to_epsg() == 4326
        tr = [Transformer.from_crs(local, d.crs, always_xy=True).transform for d in [a, b]]
        for f, t in context:
            rev = matches[f.uid]
            row = dict(
                osm=f.uid,
                range=rev["lod"],
                area=round(f.g.area, 1),
                initial_m=t["height_m"],
                basis=t["height_basis"],
                match=rev["correspondence"],
                iou=rev["best_iou"],
                gap_m=rev["gap_m"],
                glo_m=rev["best_height_m"],
            )
            for tf, d, key in zip(tr, [a, b], ["cn", "panel"]):
                g = shapely.transform(f.g, tf, interleaved=False)
                stats = evaluate(d, g)
                for n, z in zip(["pixels", "positive", "p50", "p90", "span"], stats):
                    row[key + "_" + n] = z
            rows.append(row)
    tag = "context-input"
    with (META / (tag + ".csv")).open("w", newline="") as fp:
        writer = csv.DictWriter(fp, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    report = dict(
        cnbh=detail,
        panel=series,
        globfp="data/metadata/globfp-2434.json",
        total=len(rows),
        valid={k: sum(bool(r[k]) for r in rows) for k in ["cn_p50", "panel_p50"]},
        method="No resampling or alignment shifts. Complete footprint, positive centres. Over available years of panel: median positive count, median of per-year p50 and p90, range of per-year p50. Matching only for GloBFP, v3, Part X.",
        limitation="Different dates, labels, models and urban coverage. Heights at same roof need not be statistically independent. Agreement only grades input to a graphic approximation.",
    )
    (META / (tag + ".json")).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(len(rows), report["valid"])


if __name__ == "__main__":
    describe()
