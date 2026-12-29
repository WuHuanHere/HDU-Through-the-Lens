"""Cache selected CC0 maps and verify against locally recorded digests."""

import concurrent.futures
import hashlib
import json
import sys
from pathlib import Path

import requests

base = Path("assets/cache")
base.mkdir(parents=True, exist_ok=True)
catalog = Path("data/metadata/surfaces.json")


def md5(data):
    return hashlib.md5(data).hexdigest()


def cache(item):
    dest = base / item["url"].split("/")[-1]
    if dest.is_file() and md5(dest.read_bytes()) == item["md5"]:
        return
    r = requests.get(item["url"], timeout=180)
    r.raise_for_status()
    assert md5(r.content) == item["md5"], dest
    dest.write_bytes(r.content)
    print("OK", dest, flush=True)


def index():
    records = {}
    for slug in (
        "kloofendal_48d_partly_cloudy_puresky",
        "overcast_soil_puresky",
        "asphalt_02",
        "concrete_floor_02",
        "grass_path_2",
        "brick_wall_001",
        "bark_brown_02",
    ):
        r = requests.get(
            "https://api.polyhaven.com/files/" + slug,
            headers={"User-Agent": "HDU-Through-the-Lens/0.1 local art study"},
            timeout=45,
        )
        if not r.ok:
            print(slug, r.status_code)
            continue
        defs = r.json()
        records[slug] = {}
        for k in ("hdri", "Diffuse", "Displacement", "Rough"):
            rec = (
                defs.get(k, {})
                .get("2k" if k == "hdri" else "1k", {})
                .get("hdr" if k == "hdri" else "jpg")
            )
            if rec:
                records[slug][k] = rec
        print(slug, list(records[slug]), flush=True)
        catalog.write_text(json.dumps(records, indent=2))


if __name__ == "__main__":
    if "--index" in sys.argv:
        index()
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                cache,
                [f for rec in json.loads(catalog.read_text()).values() for f in rec.values()],
            )
        )
