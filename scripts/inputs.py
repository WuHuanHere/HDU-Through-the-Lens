"""Acquire independently published regional extracts without API credentials."""

import json
from hashlib import md5, sha256
from pathlib import Path

import requests

base = Path("data/raw")
base.mkdir(exist_ok=True, parents=True)
fr = "https://download.openstreetmap.fr/extracts/asia/china/"
tile = "Copernicus_DSM_COG_10_N30_00_E120_00_DEM"
dem = f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif"


def fetch(name, url):
    target = base / name
    if target.exists():
        return target
    tmp = target.with_suffix(target.suffix + ".part")
    with requests.get(url, timeout=180, stream=True) as r:
        r.raise_for_status()
        with tmp.open("wb") as fd:
            for chunk in r.iter_content(1048576):
                fd.write(chunk)
    tmp.replace(target)
    return target


def verify():
    records = {}
    for name in [
        "zhejiang.state.txt",
        "zhejiang.osm.pbf.md5",
        "zhejiang.osm.pbf",
        "n30e120.tif",
    ]:
        url = dem if name.endswith(".tif") else fr + name
        f = fetch(name, url)
        if name.endswith(".pbf"):
            assert md5(f.read_bytes()).hexdigest() == (base / (name + ".md5")).read_text().split()[0], (
                "Extract MD5 failed. Keep snapshot files together."
            )
        records[name] = dict(url=url, bytes=f.stat().st_size, sha256=sha256(f.read_bytes()).hexdigest())
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    verify()
