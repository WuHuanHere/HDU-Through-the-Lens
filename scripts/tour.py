"""One self-contained local panorama tour. The plan uses the ledger outlines and evaluated surfaces."""

import argparse
import base64
import hashlib
import html
import json
import os
import subprocess
from pathlib import Path

import numpy as np
import shapely as shp
from feature_master import digest, dump
from feature_master import read as read_json
from outer_clearance import actual_surfaces
from pano_views import VIEWS, WEATHER
from panoramas import folder, run
from revisions import apply
from site_data import fitted, polygons, read


def path(shape):
    def ring(r):
        return "M" + " ".join(f"{x:.1f},{-y:.1f}" for x, y in r.coords[:-1]) + "Z"

    return "".join(
        ring(poly.exterior) + "".join(map(ring, poly.interiors))
        for poly in polygons(shape)
        if poly.area > 0.25
    )


def plan(v):
    items = list(read())
    outline = next(f.g for f in items if f.uid == "r9347156")
    areas = sorted(polygons(outline), key=lambda x: -x.area)
    buildings = fitted(items)
    apply(buildings, int(v[6:]))
    campus = [f.g for f, t in buildings if t["building_type"] != "context"]
    assert len(campus) == 94 and len(areas) == 3
    with np.load(f"scratch/{v}.npz", allow_pickle=False) as npz:
        meta = json.loads(npz["manifest"].tobytes())
        assert meta["edition"] == int(v[6:])
        lake = actual_surfaces(npz, "月雅湖 · 水池", ["lake", "pond"])
        roads = actual_surfaces(npz, "道路 · 中心线", ["road", "path", "forestone"])
    # Discard triangle edges and sub-metre fragments for the diagram only.
    layers = [
        ("plots", outline),
        ("streets", shp.union_all(roads, grid_size=0.05)),
        ("lakes", shp.union_all(lake, grid_size=0.05)),
        ("blocks", shp.union_all(campus)),
    ]
    pieces = []
    for extent in [
        shp.union_all(areas[:2]).envelope.buffer(42, quad_segs=1).envelope,
        areas[2].envelope.buffer(14, quad_segs=1).envelope,
    ]:
        parts = []
        for cls, g in layers:
            d = path(g.intersection(extent).simplify(0.91))
            parts.append(f'<path class="{cls}" d="{d}" fill-rule="evenodd"/>')
        for label, tag in (("east", ""), ("west", "-west")):
            p = read_json(Path("scratch", v + tag + "-walk.json"))
            line = shp.LineString([pos[:2] for _, pos, *_ in p["route"]]).simplify(0.51)
            if line.within(extent):
                d = "M" + " ".join(f"{x:.1f},{-y:.1f}" for x, y in line.coords)
                parts.append(f'<path class="walk {label}" d="{d}" />')
        x1, y1, x2, y2 = extent.bounds
        pieces.append(
            {
                "bounds": [round(k, 3) for k in [x1, -y2, x2 - x1, y2 - y1]],
                "body": "".join(parts),
            }
        )
    return pieces


def main(v, w, n, preview):
    run(v, w, n, [k for k, *_ in VIEWS], True)
    source = folder(v, w, n)
    outfile = Path("scratch" if preview else "output") / f"HDU-360-{v}.html"
    outfile.parent.mkdir(exist_ok=True)
    if not preview:
        assert w >= 4096 and n >= 32
    context = {
        "version": v,
        "width": w,
        "samples": n,
        "plans": plan(v),
        "views": [],
        "preview": preview,
    }
    for index, (key, label, weather, area, note) in enumerate(VIEWS):
        pose = read_json(source / (key + ".json"))
        assert pose["weather"] == weather and pose["key"] == key
        x, y, z = pose["xyz"]
        side = int(x > 1500)
        sx, sy, ww, hh = context["plans"][side]["bounds"]
        assert sx < x < sx + ww and sy < -y < sy + hh, (key, x, y)
        context["views"].append(
            {
                "key": key,
                "label": label,
                "phase": WEATHER[weather],
                "area": area,
                "note": note,
                "side": side,
                "x": round(x, 2),
                "y": round(-y, 2),
                "z": round(z, 2),
                "yaw": round(pose["yaw"], 3),
                "tilt": round(pose["tilt"], 3),
            }
        )
    write_tour(source, outfile, context, [key for key, *_ in VIEWS])


def write_tour(source, outfile, context, keys, *, quality=92, extra=None):
    """Stream WebPs into a single HTML file and an optional local receipt."""
    v = context["version"]
    assert len(set(keys)) == len(keys)
    temp = outfile.with_suffix(".writing")
    template = Path("docs/tour.html").read_text()
    template = template.replace("@REV@", html.escape(v)).replace(
        "@DATA@",
        json.dumps(context, ensure_ascii=False, separators=(",", ":")).replace(
            "</", "<\\/"
        ),
    )
    first, last = template.split("@IMAGES@")
    webp = []
    with temp.open("wb") as target:
        target.write(first.encode())
        for i, key in enumerate(keys):
            src = source / (key + ".png")
            cmd = [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-threads",
                "2",
                "-filter_threads",
                "2",
                "-i",
                str(src),
                "-frames:v",
                "1",
                "-c:v",
                "libwebp",
                "-quality",
                str(quality),
                "-compression_level",
                "5",
                "-f",
                "webp",
                "-",
            ]
            image = subprocess.check_output(cmd)
            assert image.startswith(b"RIFF") and image[8:12] == b"WEBP"
            webp.append(
                {
                    "key": key,
                    "size": len(image),
                    "sha256": hashlib.sha256(image).hexdigest(),
                }
            )
            target.write(
                f'<script id="plate{i}" type="application/octet-stream">'.encode()
            )
            target.write(base64.b64encode(image))
            target.write(b"</script>\n")
            print("TOUR", i + 1, key, len(image), flush=True)
        target.write(last.encode())
        target.flush()
        os.fsync(target.fileno())
    temp.replace(outfile)
    if not context["preview"]:
        dump(
            Path("data/metadata") / (v + "-tour.json"),
            dict(
                scene=read_json(source / "source.json"),
                plates=read_json(source / "plates.json"),
                views=context["views"],
                webp=webp,
                html=digest(outfile),
                **(extra or {}),
            ),
        )
    print(outfile, outfile.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("revision")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--width", type=int)
    parser.add_argument("--samples", type=int)
    args = parser.parse_args()
    main(
        args.revision,
        args.width or (1664 if args.preview else 6144),
        args.samples or (10 if args.preview else 48),
        args.preview,
    )
