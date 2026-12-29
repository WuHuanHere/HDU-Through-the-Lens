"""Optional STAC / GeoParquet cross-check. Never feed an empty layer to the builder."""

import json
import pathlib
from concurrent.futures import ThreadPoolExecutor
from functools import partial

import duckdb
import pyarrow.parquet as pq
import requests
import shapely
from shapely.geometry import mapping

root = pathlib.Path("data/raw")
root.mkdir(exist_ok=True, parents=True)
release = "2026-11-18.0"
west, south, east, north = 120.33, 30.310, 120.346, 30.328
stac = root / "collections.parquet"
if not stac.is_file():
    r = requests.get(f"https://stac.overturemaps.org/{release}/collections.parquet", timeout=60)
    r.raise_for_status()
    stac.write_bytes(r.content)


def get_range(url, start, end):
    for k in range(3):
        try:
            r = requests.get(url, headers={"Range": f"bytes={start}-{end - 1}"}, timeout=120)
            if r.status_code != 206 or len(r.content) != end - start:
                raise ValueError((r.status_code, len(r.content)))
            return start, r.content
        except (ValueError, requests.RequestException):
            if k == 2:
                raise


def fetch(collection):
    features = []
    sources = []
    for (
        part,
        d,
    ) in duckdb.sql(f"""select id,assets from '{stac}' where collection='{collection}'
        and bbox.xmin<{east} and bbox.xmax>{west} and bbox.ymin<{north} and bbox.ymax>{south}""").fetchall():
        asset = d["aws"]
        url = asset["href"]
        size = asset["file:size"]
        fetch_chunk = partial(get_range, url)
        print(url, flush=True)
        # Local sparse file. Only fill the footer and selected geographic row groups.
        tmp = root / f".{collection}-{part}.part"
        with tmp.open("w+b") as fd:
            fd.write(b"PAR1")
            start, footer = fetch_chunk(size - 65536, size)
            length = int.from_bytes(footer[-8:-4], "little") + 8
            if length > len(footer):
                start, footer = fetch_chunk(size - length, size)
            fd.seek(start)
            fd.write(footer)
            fd.flush()
            pf = pq.ParquetFile(tmp)
            matches = []
            ranges = []
            for i in range(pf.num_row_groups):
                group = pf.metadata.row_group(i)
                cols = [group.column(j) for j in range(group.num_columns)]
                box = {
                    c.path_in_schema: c.statistics for c in cols if c.path_in_schema.startswith("bbox.")
                }
                if (
                    box["bbox.xmin"].min > east
                    or box["bbox.ymin"].min > north
                    or box["bbox.xmax"].max < west
                    or box["bbox.ymax"].max < south
                ):
                    continue
                matches.append(i)
                a = cols[0].dictionary_page_offset or cols[0].data_page_offset
                b = cols[-1].dictionary_page_offset or cols[-1].data_page_offset
                ranges.append((a, b + cols[-1].total_compressed_size))
            print(part, pf.num_row_groups, matches, ranges, flush=True)
            sources.append(dict(url=url, groups=matches))
            with ThreadPoolExecutor(3) as pool:
                for a, content in pool.map(lambda p: fetch_chunk(*p), ranges):
                    fd.seek(a)
                    fd.write(content)
            fd.flush()
            cols = [
                "id",
                "bbox",
                "names",
                "geometry",
                "height",
                "num_floors",
                "roof_shape",
                "class",
                "subtype",
                "sources",
            ]
            table = pf.read_row_groups(matches, columns=cols)
            geo_records = table  # noqa: F841  DuckDB resolves this variable as a replacement scan
            rows = duckdb.sql(
                f"select * from geo_records where bbox.xmin <{east} and bbox.xmax>{west} and bbox.ymin<{north} and bbox.ymax>{south}"
            ).fetchall()
            for row in rows:
                props = dict(zip(table.column_names, row))
                geom = shapely.from_wkb(props.pop("geometry"))
                features.append(dict(type="Feature", geometry=mapping(geom), properties=props))
        tmp.unlink()
    (root / f"overture-{collection}.geojson").write_text(
        json.dumps(
            dict(type="FeatureCollection", features=features, inputs=sources),
            ensure_ascii=False,
            default=str,
        )
    )
    print(
        collection,
        len(features),
        sum(bool(f["properties"].get("height")) for f in features),
    )


if __name__ == "__main__":
    fetch("building")
