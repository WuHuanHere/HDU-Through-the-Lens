"""Fetch optional independent height predictions and test coverage of the HDU site.

The numeric comparisons have no effect on the map or the Blender build. Neither
remote dataset contains a ground survey. Repeat against a fixed input revision.
"""

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import shapely
from geo import local, projection
from pyproj import Transformer
from site_data import far_field, fitted, read

META = Path("data/metadata")
RAW = Path("data/raw")
CITY = RAW / "series/Hangzhou.tiff"
GRID = RAW / "globfp/2434.zip"
SOURCES = {
    CITY: dict(
        name="Hangzhou.tiff",
        bytes=52150817,
        md5="45544105cc07cddde44e2ec4d9be2160",
        source="Papini, Rao & Egger. Building Volume Panel of 106 Chinese Cities 2018-2023. Harvard Dataverse V4.1",
        doi="https://doi.org/10.7910/DVN/3LTFEW",
        published="2025-11-05",
        file="https://dataverse.harvard.edu/api/access/datafile/11989524",
        metadata="https://dataverse.harvard.edu/api/datasets/:persistentId/versions/4.1?persistentId=doi:10.7910/DVN/3LTFEW",
        license="CC0 1.0",
    ),
    GRID: dict(
        name="2434_120.0_30.0_121.25_31.25_jiangsuCN_shanghaiCN_zhejiangCN.zip",
        bytes=211427601,
        md5="0064bde44a196048bd7dbaecabee9853",
        source="Che et al. 3D-GloBFP, Part X v3. Grid ID 2434. 2020 estimate.",
        doi="https://doi.org/10.6084/m9.figshare.28906499.v3",
        published="2025-11-01",
        file="https://ndownloader.figshare.com/files/54116888",
        metadata="https://api.figshare.com/v2/articles/28906499/versions/3",
        license="CC BY 4.0 according to the versioned DataCite record. The Figshare v2 JSON license object was null.",
        rights_record="https://api.datacite.org/dois/10.6084/m9.figshare.28906499.v3",
    ),
}
OUT = "xiasha24"


def audit(path, download=False):
    spec = SOURCES[path]
    if not path.exists() and download:
        path.parent.mkdir(exist_ok=True, parents=True)
        temp = path.with_suffix(".fetch")
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "--connect-timeout",
                "18",
                "--max-time",
                "1800",
                "--output",
                str(temp),
                spec["file"],
            ],
            check=True,
        )
    else:
        temp = path
    assert temp.stat().st_size == spec["bytes"]
    with temp.open("rb") as fp:
        assert hashlib.file_digest(fp, "md5").hexdigest() == spec["md5"]
    with temp.open("rb") as fp:
        hash256 = hashlib.file_digest(fp, "sha256").hexdigest()
    if path != temp:
        if path.exists():
            raise FileExistsError(path)
        temp.rename(path)
    return dict(spec, sha256=hash256, verified_utc="2026-12-13")


def buildings():
    with (META / f"buildings-{OUT}.csv").open() as fp:
        items = {r["osm"]: r for r in csv.DictReader(fp) if r["lod"] == "campus"}
    records = [(f, items[f.uid]) for f, t in fitted(list(read())) if f.uid in items]
    assert len(records) == len(items)
    return records


def write(name, summary, rows):
    prefix = META / name
    with prefix.with_suffix(".csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary.update(
        footprints=f"data/metadata/buildings-{OUT}.csv",
        credit="© OpenStreetMap contributors · ODbL 1.0. Estimated, not an as-built survey.",
    )
    prefix.with_suffix(".json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    print(name, summary["results"])


def series(download):
    import rasterio
    from rasterio.features import geometry_mask, geometry_window

    source = audit(CITY, download)
    rows = []
    with rasterio.open(CITY) as d:
        assert d.crs.to_epsg() == 4326 and d.descriptions == ("2019", "2020", "2021", "2022", "2023")
        bounds = shapely.box(*d.bounds)
        tr = Transformer.from_crs(local, d.crs, always_xy=True, allow_ballpark=False)
        back = projection(d.crs)
        xy = np.array(back.transform(*d.xy(1622, 4088)))
        size = [
            float(np.linalg.norm(np.array(back.transform(*d.xy(r, c))) - xy))
            for r, c in ((1622, 4089), (1623, 4088))
        ]
        for f, t in buildings():
            g = shapely.transform(f.g, tr.transform, interleaved=False)
            cover = "full" if bounds.covers(g) else "partial" if bounds.intersects(g) else "outside"
            leading = dict(
                osm=f.uid,
                parcel=t["parcel"],
                label=f.name,
                model_height_m=t["height_m"],
                coverage=cover,
            )
            obs = None
            if cover != "outside":
                win = geometry_window(d, [g.__geo_interface__])
                tile = d.read(window=win, masked=True)
                mask = geometry_mask(
                    [g.__geo_interface__],
                    out_shape=tile.shape[1:],
                    transform=d.window_transform(win),
                    invert=True,
                )
                obs = tile[:, mask]
            row = dict(leading, centres=obs.shape[1] if obs is not None else 0)
            mids = []
            for i, y in enumerate(d.descriptions):
                samples = obs[i].compressed() if obs is not None else np.array([])
                samples = samples[np.isfinite(samples) & (samples > 0)]
                row["positive_" + y] = len(samples)
                quantiles = [None, None]
                if len(samples):
                    quantiles = np.percentile(samples, [50, 90]).round(3).tolist()
                    mids.append(quantiles[0])
                row["p50_" + y], row["p90_" + y] = quantiles
            row["median_of_medians"] = round(float(np.median(mids)), 3) if mids else None
            row["annual_median_range"] = round(float(np.ptp(mids)), 3) if len(mids) > 1 else None
            rows.append(row)
        full = [r for r in rows if r["coverage"] == "full"]
        results = dict(
            total=len(rows),
            full=len(full),
            partial=sum(r["coverage"] == "partial" for r in rows),
            outside=sum(r["coverage"] == "outside" for r in rows),
            positive_2023=sum(r["positive_2023"] > 0 for r in rows),
            five_every_year=sum(all(r["positive_" + y] >= 5 for y in d.descriptions) for r in full),
        )
        write(
            "series-hangzhou",
            dict(
                source=source,
                results=results,
                grid=dict(
                    crs=str(d.crs),
                    size_wh=[d.width, d.height],
                    bounds=list(d.bounds),
                    degrees=d.res,
                    metres_at_gate=list(np.round(size, 5)),
                    labels=d.descriptions,
                ),
                method="Unshifted native pixel centres inside each footprint. Count strictly positive finite values. Per-year median and 90th percentile of height estimates. No filling or reprojection of pixel values.",
                caveats="Five bands here. No 2018 band in this city despite the panel title. Near the eastern edge the data end before the separate parcel. Zero may indicate open space or a missed building. The number of usable samples varies. Nominal model heights may refer to a parapet or an apex, while a pixel can conflate roof and ground.",
            ),
            rows,
        )


def extract_grid(bounds):
    """Read the verified fixed-name members in temporary storage. Index bboxes in batches."""
    import shutil
    import tempfile
    import zipfile

    import shapefile
    from pyproj import CRS
    from shapely.geometry import shape

    stem = Path(SOURCES[GRID]["name"]).stem
    with tempfile.TemporaryDirectory(dir=GRID.parent) as folder:
        base = Path(folder) / stem
        with zipfile.ZipFile(GRID) as z:
            for suffix in [".prj", ".shp", ".shx", ".dbf", ".cpg"]:
                with z.open(stem + suffix) as src, open(str(base) + suffix, "xb") as dst:
                    shutil.copyfileobj(src, dst, 1024**2)
        crs = CRS.from_wkt(Path(str(base) + ".prj").read_text())
        assert crs.to_epsg() == 4326
        rect = Transformer.from_crs(local, crs, always_xy=True, allow_ballpark=False).transform_bounds(
            *bounds
        )
        tr = projection(crs)
        rows = []
        box = shapely.box(*bounds)
        # An unpacked SHP record starts with 8 bytes for index and length, 4 for type, 32 for bbox.
        with shapefile.Reader(
            shp=str(base) + ".shp", shx=str(base) + ".shx", dbf=str(base) + ".dbf", encoding="latin1"
        ) as reader:
            n = len(reader)
            assert n == 2722800 and reader.shapeType == 5
            assert (
                reader.bbox[0] < rect[0] < rect[2] < reader.bbox[2]
                and reader.bbox[1] < rect[1] < rect[3] < reader.bbox[3]
            )
            locs = np.memmap(str(base) + ".shx", dtype=">i4", mode="r", offset=100, shape=(n, 2))
            contents = np.memmap(str(base) + ".shp", dtype="<u1", mode="r")
            for i in range(0, n, 32768):
                offsets = locs[i : i + 32768, 0].astype(np.int64) * 2
                selected = contents[offsets[:, None] + np.arange(8, 44)]
                assert (selected[:, :4].copy().view("<i4") == 5).all()
                x1, y1, x2, y2 = selected[:, 4:].copy().view("<f8").T
                indices = np.flatnonzero(
                    (x1 < rect[2]) & (x2 > rect[0]) & (y1 < rect[3]) & (y2 > rect[1])
                )
                for ordinal in indices:
                    ordinal = int(ordinal) + i
                    r = reader.shapeRecord(ordinal)
                    g = shapely.transform(
                        shape(r.shape.__geo_interface__), tr.transform, interleaved=False
                    )
                    if not g.is_valid:
                        g = shapely.make_valid(g)
                    if g.area < 6 or not g.intersects(box):
                        continue
                    h = r.record["Height"]
                    rows.append((g, ordinal, float(h) if h and np.isfinite(h) and h > 0 else None))
            return rows, dict(
                size=n,
                record_key="zero-based file row",
                crs="EPSG:4326",
                bounds=list(reader.bbox),
                local_window_m=bounds,
                records_in_window=len(rows),
            )


def grid(download):
    source = audit(GRID, download)
    with (META / f"buildings-{OUT}.csv").open() as fp:
        ledger = {r["osm"]: r for r in csv.DictReader(fp)}
    nearby = fitted(list(read()))
    records = [(f, ledger[f.uid]) for f, t in nearby + list(far_field(nearby)) if f.uid in ledger]
    assert len(records) == len(ledger)
    bounds = shapely.box(*shapely.total_bounds([f.g for f, t in records])).buffer(100).bounds
    roofs, metadata = extract_grid(bounds)
    tree = shapely.STRtree([g for g, *_ in roofs])
    pairs = []
    for f, t in records:
        hit = []
        for index in tree.query(f.g):
            g, i, h = roofs[index]
            a = f.g.intersection(g).area
            if a > 0.1:
                hit.append((a / (g.area + f.g.area - a), i, h, g))
        best, i, h, g = max(hit, key=lambda r: (r[0], -r[1])) if hit else (0, None, None, None)
        if g is not None:
            dx, dy = np.array(g.centroid.coords[0]) - f.g.centroid.coords[0]
            gap = float(np.hypot(dx, dy))
            covered = shapely.union_all([g for *_, g in hit]).intersection(f.g).area / f.g.area
            status = "candidate" if best >= 0.5 and gap <= 10 else "weak or split"
        else:
            status = "no common area"
            dx = dy = gap = None
            covered = 0

        def field(v):
            return round(float(v), 3) if v is not None else None

        pairs.append(
            dict(
                osm=f.uid,
                parcel=t["parcel"],
                label=t["label"],
                model_height_m=t["height_m"],
                basis=t["height_basis"],
                overlapping_roofs=len(hit),
                union_coverage=round(covered, 4),
                best_iou=round(best, 4),
                best_row=i,
                best_height_m=field(h),
                dx_m=field(dx),
                dy_m=field(dy),
                gap_m=field(gap),
                height_minus_model_m=field(h - float(t["height_m"])) if h else None,
                correspondence=status,
                lod=t["lod"],
            )
        )
    ids = [r["best_row"] for r in pairs if r["correspondence"] == "candidate"]
    for r in pairs:
        if r["correspondence"] == "candidate" and ids.count(r["best_row"]) > 1:
            r["correspondence"] = "shared roof"

    def stats(lod):
        sub = [r for r in pairs if r["lod"] == lod]
        good = [r for r in sub if r["correspondence"] == "candidate" and r["best_height_m"]]

        def quart(k):
            return (
                np.round(np.percentile([r[k] for r in good], [10, 50, 90]), 3).tolist()
                if good
                else None
            )

        return dict(
            total=len(sub),
            any_overlap=sum(r["overlapping_roofs"] > 0 for r in sub),
            candidate_positive=len(good),
            iou_p10_p50_p90=quart("best_iou"),
            gap_m_p10_p50_p90=quart("gap_m"),
            delta_m_p10_p50_p90=quart("height_minus_model_m"),
        )

    summary = dict(
        source=source,
        grid=metadata,
        results={label: stats(label) for label in ["campus", "background", "outer"]},
        method="No translation or fitting. Native WGS84 polygons to local AEQD. At least 6 m². Best IoU with each model input among overlaps above 0.1 m². Candidates require IoU >= 0.5, centroid gap <= 10 m, no repeated winning roof among candidates.",
        caveats="2020 predictions, not measurements. Explicitly retain weak and missing matches. Tower, podium, overhang, composite buildings and date differences all complicate interpretation. Height deltas are diagnostics only. No source coordinates copied into the scene.",
    )
    write("globfp-2434", summary, pairs)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("layer", choices=["series", "grid"])
    args.add_argument("--download", action="store_true")
    arg = args.parse_args()
    if arg.layer == "series":
        series(arg.download)
    else:
        grid(arg.download)
