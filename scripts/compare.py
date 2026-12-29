"""Independent checks. Retain only aggregate diagnostics outside private cache."""

import collections
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import rasterio
from inputs import base
from rasterio.windows import from_bounds

bounds = 120.334, 30.312, 120.344, 30.321


def report():
    items = json.load(open(base / "overture-building.geojson"))
    osm = {
        p["sources"][0]["record_id"].split("@")[0]: p
        for f in items["features"]
        if (p := f["properties"])["sources"][0]["dataset"] == "OpenStreetMap"
    }
    stats = dict(
        overture_count=len(items["features"]),
        overture_sources=collections.Counter(
            f["properties"]["sources"][0]["dataset"] for f in items["features"]
        ),
        heights=sum(f["properties"]["height"] != None for f in items["features"]),
        levels=sum(f["properties"]["num_floors"] != None for f in items["features"]),
        parts=items["inputs"],
    )
    with rasterio.open(base / "n30e120.tif") as ds:
        a = ds.read(1, window=from_bounds(*bounds, transform=ds.transform), masked=True)
        stats["DSM"] = dict(
            bbox=bounds,
            crs=str(ds.crs),
            resolution=list(ds.res),
            pixels=int(a.count()),
            percentiles_0_10_50_90_100=np.percentile(a.compressed(), [0, 10, 50, 90, 100]).tolist(),
        )
    gba = Path("references/gba_osm.part")
    if gba.exists() and gba.stat().st_size == 545969287:
        assert (
            hashlib.sha256(gba.read_bytes()).hexdigest()
            == "d44d5fc07118fdf0d4131fe0b00bfb2c95bf50e8d7c22c09c0ae5bae5c8349f4"
        )
        matches = {}
        import mmap

        with (
            gba.open("rb") as fd,
            mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_READ) as buf,
        ):
            for key, h in re.findall(rb'"osm(\d+)CHN":\s*\{"height":\s*([.\d]+)', buf):
                uid = "w" + key.decode()
                if uid in osm:
                    matches[uid] = float(h)
        stats["GBA_approx_ID_matches"] = len(matches)
        Path("references/gba_matches.json").write_text(json.dumps(matches))
    geo = Path("data/processed/xiasha.geojson")
    if geo.is_file():
        b = {f["id"] for f in json.load(geo.open())["features"] if "building" in f["properties"]}
        stats["pbf_buildings"] = len(b)
        stats["overture_common_ids"] = len(b.intersection(osm))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    report()
