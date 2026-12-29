"""CNBH-10m 2020. Evaluate heights, without changing geometry or treating pixels as storeys."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import rasterio
import requests
import shapely
from geo import local
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
from shapely.geometry import mapping
from site_data import fitted, read

ROOT = Path("data/raw")


def get_files():
    metadata = Path("references/zenodo/7064268.json")
    if not metadata.exists():
        res = requests.get("https://zenodo.org/api/records/7064268", timeout=50)
        res.raise_for_status()
        metadata.parent.mkdir(exist_ok=True, parents=True)
        metadata.write_bytes(res.content)
    return {q["key"]: q for q in json.loads(metadata.read_text())["files"]}


def get(info):
    """Fetch and hash exact tiles. Sparse cache is never presented as a verified whole raster."""
    target = ROOT / (info["key"] + ".partial")
    ROOT.mkdir(exist_ok=True, parents=True)
    log = Path("data/metadata/cnbh.json")
    if target.is_file() and log.is_file():
        saved = json.loads(log.read_text())
        with target.open("rb") as fp:
            for r in saved["partial_ranges"]:
                fp.seek(r["first"])
                data = fp.read(r["last"] + 1 - r["first"])
                assert hashlib.sha256(data).hexdigest() == r["sha256"]
        return target, saved["partial_ranges"]
    ranges = []
    with target.open("w+b") as fp:
        fp.truncate(info["size"])

        def interval(lo, n):
            end = lo + n - 1
            r = requests.get(info["links"]["self"], headers={"Range": f"bytes={lo}-{end}"}, timeout=75)
            if (
                r.status_code != 206
                or r.headers.get("Content-Range") != f"bytes {lo}-{end}/{info['size']}"
                or len(r.content) != n
            ):
                raise RuntimeError("No matching range response")
            fp.seek(lo)
            fp.write(r.content)
            fp.flush()
            ranges.append(dict(first=lo, last=end, sha256=hashlib.sha256(r.content).hexdigest()))
            print("VALID RANGE", lo, n, flush=True)

        interval(0, 524288)
        with rasterio.open(target) as d:
            tf = Transformer.from_crs(local, d.crs, always_xy=True)
            x0, y0, x1, y1 = tf.transform_bounds(-490, -40, 2270, 970)
            i, j = d.index(x0, y1)
            m, n = d.index(x1, y0)
            assert 0 <= i <= m < d.height and 0 <= j <= n < d.width
            h, w = d.block_shapes[0]
            for a in range(i // h, m // h + 1):
                for b in range(j // w, n // w + 1):
                    off, length = [
                        int(d.get_tag_item(f"BLOCK_{key}_{b}_{a}", "TIFF", bidx=1))
                        for key in ("OFFSET", "SIZE")
                    ]
                    interval(off, length)
    return target, ranges


def analyze(info):
    file, ranges = get(info)
    with rasterio.open(file) as d:
        print(d.bounds, d.crs, d.res, d.dtypes, d.nodata, d.scales, flush=True)
        x, y = Transformer.from_crs(4326, d.crs, always_xy=True).transform(120.33870, 30.31255)
        if not (d.bounds.left <= x <= d.bounds.right and d.bounds.bottom <= y <= d.bounds.top):
            return False
        rows = []
        tf = Transformer.from_crs(local, d.crs, always_xy=True).transform
        bounds = Transformer.from_crs(local, d.crs, always_xy=True).transform_bounds(
            -470, -20, 2250, 946
        )
        win = from_bounds(*bounds, transform=d.transform).round_offsets()
        win = Window(win.col_off, win.row_off, int(win.width) + 2, int(win.height) + 2)
        a = d.read(1, window=win, masked=True)
        print("percentiles", np.nanpercentile(a.compressed(), [0, 50, 95, 99, 100]), flush=True)
        for f, t in fitted(list(read())):
            if t["building_type"] == "context":
                continue
            geom = shapely.transform(f.g, tf, interleaved=False)
            mask = geometry_mask(
                [mapping(geom)], out_shape=a.shape, transform=d.window_transform(win), invert=True
            )
            values = a[mask].compressed()
            valid = values[np.isfinite(values) & (values > 0)]
            mid, hi = np.percentile(valid, [50, 90]) if len(valid) else [None, None]
            rows.append(
                [f.uid, f.name, int(mask.sum()), len(valid), mid, hi, t["height_m"], t["height_basis"]]
            )
        out = Path("data/metadata")
        with (out / "cnbh.csv").open("w", newline="") as fp:
            writer = csv.writer(fp)
            writer.writerow(
                ["osm", "label", "pixel_centers", "positive", "p50_raw", "p90_raw", "model_m", "basis"]
            )
            writer.writerows(rows)
        (out / "cnbh.json").write_text(
            json.dumps(
                dict(
                    source="Wanben Wu CNBH-10m, 2020. https://doi.org/10.5281/zenodo.7064268",
                    license="CC BY 4.0",
                    transform="positive pixel centre quantiles over fitted OSM polygons, no resampling",
                    partial_ranges=ranges,
                    info=info,
                    crs=str(d.crs),
                    res=d.res,
                    bounds=list(d.bounds),
                    n=len(rows),
                    with_pixels=sum(r[3] > 0 for r in rows),
                    at_least_five=sum(r[3] >= 5 for r in rows),
                ),
                indent=2,
            )
            + "\n"
        )
        return True


if __name__ == "__main__":
    fs = get_files()
    assert analyze(fs["CNBH10m_X121Y31.tif"])
