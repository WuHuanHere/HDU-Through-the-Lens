"""Internal coordinate plot for reviewing cross-layer registration."""

import json
from pathlib import Path

import shapely
from geo import project
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import shape

p = Path("data/processed/xiasha.geojson")
items = json.load((p if p.exists() else Path("data/raw/overture-building.geojson")).open())["features"]
img = Image.new("RGB", (1300, 1330), "#faf7f2")
d = ImageDraw.Draw(img)
font = ImageFont.truetype("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 12)


def xy(x, y):
    return round(650 + x * 1.25), round(1250 - y * 1.25)


for i in range(-500, 1001, 50):
    d.line([xy(i, 0), xy(i, 960)], "#cccccc")
    d.line([xy(-490, i), xy(490, i)], "#cccccc")
    d.text(xy(i, -5), str(i), "#383842")
    d.text(xy(-510, i), str(i), "#383842")

order = []
for f in items:
    t = f["properties"]
    g = shapely.transform(shape(f["geometry"]), project, interleaved=False)
    name = t.get("name", "") if p.exists() else (t["names"] or {}).get("primary", "")
    fill = None
    if t.get("building") or (not p.exists() and t["sources"][0]["dataset"] == "OpenStreetMap"):
        fill = "#c87a54"
    elif t.get("natural") == "water" or t.get("water"):
        fill = "#69bece"
    elif t.get("leisure") in ["pitch", "track", "stadium"]:
        fill = "#9dc39c"
    elif t.get("amenity") == "university":
        fill = "#c5c699"
    elif t.get("highway") and g.geom_type == "LineString":
        order.append((g, t["highway"]))
        continue
    elif not p.exists():
        fill = "#bbd5de"
    else:
        continue
    for q in shapely.get_parts(g):
        if q.geom_type != "Polygon":
            continue
        d.polygon(
            [xy(*c) for c in q.exterior.coords],
            None if fill == "#c5c699" else fill,
            outline="#6e6b67",
        )
        for inner in q.interiors:
            d.polygon([xy(*c) for c in inner.coords], "#ffffff")
    if name:
        d.text(
            xy(*g.centroid.coords[0]),
            name.replace("杭州电子科技大学", "").split("（")[0],
            "#171620",
            font,
            anchor="mm",
        )
for line, kind in order:
    d.line(
        [xy(*c) for c in line.coords],
        "#767278" if kind not in ["footway", "path"] else "#bdaf97",
        width=1 if kind in ["footway", "path"] else 3,
    )
img.save("scratch/plan.png")
