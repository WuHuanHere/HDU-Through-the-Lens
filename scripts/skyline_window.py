"""Acquire only the TIFF blocks intersecting the surrounding OSM context.
Keep the original two-block campus cache intact. Verify HTTP Content-Range and
the resulting sparse cache every time, with no fallback to absent pixels.
"""

import argparse
import hashlib
import json
from pathlib import Path

import rasterio
import requests
import shapely
from cnbh import ROOT, get, get_files
from geo import local
from pyproj import Transformer
from site_data import far_field, fitted, read

PART = "CNBH10m_X121Y31.tif"
TARGET = ROOT / (PART + ".ring")
DESC = Path("data/metadata/cnbh-ring.json")


def blocks(source):
    nearby = fitted(list(read()))
    shapes = [f.g for f, t in nearby + list(far_field(nearby))]
    with rasterio.open(source) as d:
        assert d.crs.to_epsg() == 32651
        tr = Transformer.from_crs(local, d.crs, always_xy=True)
        ids = set()
        h, w = d.block_shapes[0]
        for g in shapes:
            geo = shapely.transform(g, tr.transform, interleaved=False)
            a, b, c, e = geo.bounds
            i, j = d.index(a, e)
            k, l = d.index(c, b)
            assert 0 <= i <= k < d.height and 0 <= j <= l < d.width
            ids.update((y, x) for y in range(i // h, k // h + 1) for x in range(j // w, l // w + 1))
        rows = []
        for a, b in sorted(ids):
            lo, size = [
                int(d.get_tag_item(f"BLOCK_{key}_{b}_{a}", "TIFF", bidx=1))
                for key in ("OFFSET", "SIZE")
            ]
            rows.append((lo, lo + size - 1))
        return [(0, 524287), *rows]


def verify(fp, entry):
    fp.seek(entry["first"])
    data = fp.read(entry["last"] + 1 - entry["first"])
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Checksum mismatch in cached range")


def obtain(download=False):
    info = get_files()[PART]
    origin, ranges = get(info)
    expected = blocks(origin)
    if DESC.exists() and TARGET.exists():
        rec = json.loads(DESC.read_text())
        if {(r["first"], r["last"]) for r in rec["partial_ranges"]} == set(expected):
            with TARGET.open("rb") as fp:
                for span in rec["partial_ranges"]:
                    verify(fp, span)
            return TARGET, rec
    if not download:
        raise FileNotFoundError("Run skyline_window.py --download for the surrounding raster tiles")
    parts = ROOT / "cnbh-blocks"
    parts.mkdir(exist_ok=True)
    source = {(r["first"], r["last"]) for r in ranges}
    segments = []
    print(len(expected) - 1, "TIFF blocks for surrounding area", flush=True)
    for a, b in expected:
        path = parts / f"{a}-{b}.bin"
        if (a, b) in source:
            with origin.open("rb") as fp:
                fp.seek(a)
                data = fp.read(b + 1 - a)
        elif path.exists() and path.stat().st_size == b + 1 - a:
            data = path.read_bytes()
        else:
            for attempt in range(3):
                try:
                    with requests.get(
                        info["links"]["self"],
                        headers={"Range": f"bytes={a}-{b}", "Accept-Encoding": "identity"},
                        timeout=60,
                        stream=True,
                    ) as r:
                        r.raise_for_status()
                        assert (
                            r.status_code == 206
                            and r.headers["Content-Range"] == f"bytes {a}-{b}/{info['size']}"
                        )
                        data = r.content
                        assert len(data) == b + 1 - a
                    break
                except (requests.RequestException, AssertionError):
                    if attempt == 2:
                        raise
            path.write_bytes(data)
            print("Range", a, b, flush=True)
        segments.append((a, b, data))
    saved = []
    temp = TARGET.with_suffix(".building")
    with temp.open("w+b") as fp:
        fp.truncate(info["size"])
        for a, b, data in segments:
            fp.seek(a)
            fp.write(data)
            saved.append(dict(first=a, last=b, sha256=hashlib.sha256(data).hexdigest()))
            verify(fp, saved[-1])
    temp.replace(TARGET)
    out = dict(
        source="Wu, CNBH-10m 2020. https://doi.org/10.5281/zenodo.7064268",
        license="CC BY 4.0",
        file=info,
        partial_ranges=saved,
        verified_utc="2026-12-13",
        verification="GeoTIFF header and blocks for OSM near and distant context. Range checks only.",
    )
    DESC.write_text(json.dumps(out, indent=2) + "\n")
    return obtain(False)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--download", action="store_true")
    file, record = obtain(p.parse_args().download)
    print(file, len(record["partial_ranges"]))
