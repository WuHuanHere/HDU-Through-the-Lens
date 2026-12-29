"""Recover relative vertical tags for existing OSM IDs only. No new coordinates."""

import csv
import hashlib
import json
from pathlib import Path

import osmium as osm

ROOT = Path("data")
PBF = ROOT / "raw/zhejiang.osm.pbf"
HASH = "0c6e8da3f64259e4f43c5283aab2e60b1e77862ee371c4fa7145a34d871531e2"
OUT = ROOT / "metadata/levels-27.json"
if __name__ == "__main__":
    with PBF.open("rb") as fp:
        assert hashlib.file_digest(fp, "sha256").hexdigest() == HASH
    with (ROOT / "metadata/buildings-xiasha27.csv").open() as fp:
        ledger = {r["osm"] for r in csv.DictReader(fp)}
    seen = set()
    records = {}
    for kind, prefix in [(osm.osm.WAY, "w"), (osm.osm.RELATION, "r")]:
        ids = [int(k[1:]) for k in ledger if k[0] == prefix]
        for o in osm.FileProcessor(str(PBF), kind).with_filter(osm.filter.IdFilter(ids)):
            uid = prefix + str(o.id)
            tags = {
                k: v
                for k, v in o.tags
                if k
                in (
                    "layer",
                    "level",
                    "location",
                    "building:part",
                    "min_height",
                    "building:min_level",
                    "building:levels:underground",
                )
            }
            seen.add(uid)
            if tags:
                records[uid] = dict(tags=tags, version=o.version)
    assert seen == ledger
    out = dict(
        file=PBF.name,
        sha256=HASH,
        license="© OpenStreetMap contributors, ODbL 1.0",
        date_utc="2026-12-13T00:43:35Z",
        sequence=7412667,
        checked=len(seen),
        properties=records,
    )
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(len(seen), len(records))
