"""Private, offline review of an authorised city package from the 2018 series.

No network, map registration or model changes. No GIS extracts in the public tree.
The first pass is geometry/field inspection. Read the supplied data dictionary and
licence before requesting a particular numeric field and a unit conversion.
"""

import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import tempfile
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from statistics import median

import shapefile
import shapely
from geo import local, projection
from heights import buildings
from pyproj import CRS, Transformer
from shapely.geometry import shape

HOME = Path("data/raw/geodata")
OUT = Path("scratch/geodata")
DOI = "10.12009/YRDR.2024.2024.ver1.db"
LIMIT = 3 * 1024**3
SUFFIXES = (".shp", ".dbf", ".shx", ".prj", ".cpg")
FOOTNOTE = (
    "Source catalogue: National Earth System Science Data Center (https://www.geodata.cn), "
    "Chen Yang and Yang Xin, 2018 city building heights. Check conditions on the actual order. "
    "Local comparison only. © OpenStreetMap contributors, ODbL 1.0. Do not redistribute records."
)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def normalize(name):
    return PurePosixPath(name.replace("\\", "/"))


def unpack(src, tmp, mask, level=0):
    """Never extract to an archive-controlled path. Only well-defined sidecars."""
    if level > 2:
        raise ValueError("Please supply the inner city package separately")
    tmp.mkdir(exist_ok=True, parents=True)
    if src.suffix.lower() == ".shp":
        files = [
            (p.name, p)
            for p in src.parent.iterdir()
            if p.is_file() and p.stem.casefold() == src.stem.casefold()
        ]
    elif zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            files = []
            for member in z.infolist():
                if member.is_dir():
                    continue
                key = member.filename
                if member.flag_bits & 0x800 == 0:
                    for enc in ("utf-8", "gb18030"):
                        try:
                            key = member.filename.encode("cp437").decode(enc)
                            break
                        except UnicodeError:
                            pass
                files.append((key, member))
            if sum(m.file_size for _, m in files) > LIMIT:
                raise ValueError("Unexpected archive size. Supply just the city package.")
            yield from members(tmp, mask, level, files, z)
        return
    else:
        raise ValueError("Supply an intact ZIP or the .shp with all sidecars in the same directory.")
    yield from members(tmp, mask, level, files, None)


def members(tmp, mask, level, files, archive):
    groups = {}
    nested = []
    for name, member in files:
        n = normalize(name)
        ext = n.suffix.lower()
        if "__MACOSX" in n.parts or n.name.startswith("._"):
            continue
        if ext == ".zip":
            nested.append((name, member))
            continue
        if ext not in SUFFIXES:
            continue
        key = n.with_suffix("").as_posix()
        slot = groups.setdefault(key.casefold(), (key, {}))[1]
        if ext in slot:
            raise ValueError("Duplicate shapefile sidecar")
        slot[ext] = member

    def copy(m, dst):
        stream = archive.open(m) if archive else m.open("rb")
        with stream, dst.open("xb") as target:
            shutil.copyfileobj(stream, target, 1024**2)

    for i, (name, g) in enumerate(groups.values()):
        if ".shp" not in g or (mask and not re.search(mask, name, re.I)):
            continue
        if not {".dbf", ".shx", ".prj"} <= g.keys():
            raise ValueError(f"{name} has no complete DBF, SHX, PRJ set. Check datum independently.")
        base = tmp / f"part{i:02}"
        for ext, m in g.items():
            copy(m, base.with_suffix(ext))
        yield name, base
    for j, (name, m) in enumerate(nested):
        if mask and len(nested) > 1 and not re.search(mask, name, re.I):
            continue
        inner = tmp / f"inside{j:02}.zip"
        copy(m, inner)
        yield from unpack(
            inner,
            inner.with_suffix(""),
            None if mask and re.search(mask, name, re.I) else mask,
            level + 1,
        )


def inspect(base, tag, records, height=None, factor=1, encoding=None):
    parts = {ext: digest(base.with_suffix(ext)) for ext in SUFFIXES if base.with_suffix(ext).is_file()}
    crs = CRS.from_wkt(base.with_suffix(".prj").read_text(encoding="utf-8-sig"))
    if not (crs.geodetic_crs and crs.geodetic_crs.equals(CRS.from_epsg(4326), ignore_axis_order=True)):
        raise ValueError(f"Do not import without a verified datum transformation: {crs.name}")
    tr = projection(crs)
    forward = Transformer.from_crs(local, crs, always_xy=True, allow_ballpark=False)
    bbox = shapely.box(*shapely.total_bounds([f.g for f, _ in records])).buffer(70).bounds
    rect = forward.transform_bounds(*bbox)
    cpg = base.with_suffix(".cpg")
    declared = cpg.read_text(errors="replace").strip().lstrip("\ufeff") if cpg.exists() else None
    enc = encoding or {"65001": "utf-8", "936": "gb18030", "ANSI 936": "gb18030"}.get(
        declared, declared or "gb18030"
    )
    recs = []
    scanned = 0
    with shapefile.Reader(
        shp=str(base) + ".shp", shx=str(base) + ".shx", dbf=str(base) + ".dbf", encoding=enc
    ) as d:
        assert d.shapeType in [5, 15, 25], "Expected a polygon layer"
        fields = [f[0] for f in d.fields[1:]]
        if height and height not in fields:
            raise ValueError(f"Unknown field {height}. Found {fields}")
        whole = shapely.box(*d.bbox)
        meta = dict(
            layer=tag,
            files=parts,
            count=len(d),
            crs=crs.to_string(),
            wkt=crs.to_wkt(),
            geodetic_epsg=4326,
            bounds=list(d.bbox),
            fields=[list(q) for q in d.fields[1:]],
            encoding=enc,
            cpg=declared,
            intersects_search_box=bool(whole.intersects(shapely.box(*rect))),
            field=height,
            unit_to_m=factor if height else None,
        )
        if meta["intersects_search_box"]:
            for s in d.iterShapeRecords(bbox=rect, fields=[height] if height else fields[:1]):
                scanned += 1
                g = shapely.transform(shape(s.shape.__geo_interface__), tr.transform, interleaved=False)
                if not g.is_valid:
                    g = shapely.make_valid(g)
                if g.area < 6:
                    continue
                h = None
                if height:
                    try:
                        h = float(s.record[height]) * factor
                    except (ValueError, TypeError):
                        pass
                    if h is not None and not (math.isfinite(h) and 0 < h < 500):
                        h = None
                recs.append((g, s.shape.oid, h))
    tree = shapely.STRtree([g for g, *_ in recs])
    rows = []
    for f, t in records:
        cand = []
        for i in tree.query(f.g):
            g, ordinal, h = recs[i]
            area = f.g.intersection(g).area
            if area > 0.1:
                cand.append((area / (f.g.area + g.area - area), ordinal, h, g))
        row = dict(
            osm=f.uid,
            parcel=t["parcel"],
            label=t["label"],
            hits=len(cand),
            row=None,
            iou=0.0,
            gap_m=None,
            value_m=None,
            status="no overlap",
        )
        if cand:
            iou, oid, h, g = max(cand, key=lambda c: (c[0], -c[1]))
            gap = g.centroid.distance(f.g.centroid)
            row.update(
                row=int(oid),
                iou=round(iou, 4),
                gap_m=round(gap, 3),
                value_m=round(h, 3) if h else None,
                status="candidate" if iou >= 0.5 and gap <= 10 else "weak or split",
            )
        rows.append(row)
    wins = Counter(q["row"] for q in rows if q["status"] == "candidate")
    for q in rows:
        if q["status"] == "candidate" and wins[q["row"]] > 1:
            q["status"] = "shared roof"
    meta.update(
        search_bbox=rect,
        scanned=scanned,
        retained=len(recs),
        counts=dict(Counter(r["status"] for r in rows)),
        with_valid_height=sum(r["status"] == "candidate" and r["value_m"] is not None for r in rows),
        method="Native declared CRS via WGS84 to AEQD, exact same IoU, distance and uniqueness gates as heights.py; no shift. Bounds intersection alone does not imply geographic coverage.",
    )
    return meta, rows


def compare(rows, ledger):
    """Interpret only unique matches. Keep the private joins off the source tree."""
    def table(name):
        with (Path("data/metadata") / name).open() as src:
            return {r["osm"]: r for r in csv.DictReader(src)}

    current = table(ledger)
    assert {u for u, t in current.items() if t["lod"] == "campus"} == {r["osm"] for r in rows}
    globe = table("globfp-2434.csv")
    raster = table("series-hangzhou.csv")
    diffs = []
    for r in rows:
        uid = r["osm"]
        b, g = current[uid], globe[uid]
        h = float(b["height_m"])
        valid = r["status"] == "candidate" and r["value_m"] is not None
        if valid:
            diffs.append(r["value_m"] - h)
        r.update(
            label=b["label"],
            model_m=h,
            basis=b["height_basis"],
            storeys=b["storeys"],
            glo_2020_m=g["best_height_m"] if g["correspondence"] == "candidate" else None,
            panel_2019_2023_median_m=raster[uid]["median_of_medians"],
            delta_to_model_m=round(diffs[-1], 3) if valid else None,
            review="inconsistent with occupied levels" if valid and b["storeys"] and
            r["value_m"] < 2.6 * int(b["storeys"]) else "compare only" if valid else "unmatched",
        )
    return dict(
        ledger=ledger,
        ledger_sha256=digest(Path("data/metadata") / ledger),
        matched=len(diffs),
        median_signed_difference_m=round(median(diffs), 3) if diffs else None,
        within_three_m=sum(abs(d) <= 3 for d in diffs),
        screening="Differences against estimates, not survey errors. 2.6 m per floor is only a review flag.",
        adopted=0,
    )


def run(path, filter_pattern=None, height=None, factor=1, encoding=None, edition=None):
    if not 0 < factor < 10000:
        raise ValueError("Check the declared unit conversion")
    src = Path(path)
    if src.is_dir():
        hits = [p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in (".zip", ".shp")]
        if len(hits) != 1:
            raise ValueError(f"{len(hits)} matching sources. Please specify one local archive or .shp.")
        src = hits[0]
    before = src.stat()
    source_digest = digest(src)
    records = buildings()
    data = {
        "catalogue": DOI,
        "access": "User-provided package, authorisation to be checked before reuse.",
        "credit": FOOTNOTE,
        "verified_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "sha256": source_digest,
        "bytes": before.st_size,
        "layers": [],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    report = Path(tempfile.mkdtemp(prefix=source_digest[:12] + "-", dir=OUT))
    with tempfile.TemporaryDirectory(dir=OUT) as d:
        for i, (name, root) in enumerate(unpack(src, Path(d), filter_pattern)):
            m, rows = inspect(root, name, records, height, factor, encoding)
            if edition:
                m["comparison"] = compare(rows, f"buildings-xiasha{edition:02d}.csv")
                print(m["comparison"])
            data["layers"].append(m)
            print(name, m["count"], m["crs"][:80], m["fields"], m["counts"], m["with_valid_height"])
            with (report / f"comparison{i:02}.csv").open("x", newline="") as f:
                cw = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                cw.writeheader()
                cw.writerows(rows)
    if not data["layers"]:
        raise ValueError(
            "No matching shapefiles. Check layer name or supply one complete city archive."
        )
    if (src.stat().st_size, src.stat().st_mtime_ns) != (before.st_size, before.st_mtime_ns):
        raise ValueError("The source changed while being read.")
    (report / "receipt.json").write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    )
    print("LOCAL", report)
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path, nargs="?", default=HOME)
    p.add_argument("--layers", help="Regular expression to select an inner city layer")
    p.add_argument("--field", help="Exact numeric field after inspecting the supplied documentation")
    p.add_argument("--factor", type=float, default=1)
    p.add_argument("--encoding")
    p.add_argument("--edition", type=int, help="Also compare against this saved inventory, read-only")
    args = p.parse_args()
    run(args.path, args.layers, args.field, args.factor, args.encoding, args.edition)
