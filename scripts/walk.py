"""An editable walk constrained to the OSM network. Only shared way nodes create junctions."""

import json
import math

import networkx as nx
import shapely
from shapely.geometry import LineString, Point
from site_data import candidates, read


def trace(items, markers=None):
    net = nx.Graph()
    allowed = {
        "footway",
        "service",
        "path",
        "residential",
        "unclassified",
        "pedestrian",
        "cycleway",
        "secondary",
    }
    for f in items:
        if f.g.geom_type != "LineString" or f["area"] == "yes" or f["highway"] not in allowed:
            continue
        if f["tunnel"] == "yes":
            continue
        for a, b in zip(f.g.coords, f.g.coords[1:]):
            if abs(a[0]) > 510 or a[1] > 940 or a[1] < -70:
                continue
            net.add_edge(a, b, osm=f.uid, weight=math.dist(a, b))
    if markers is None:
        markers = [
            (5, 3),
            (3, 22),
            (34, 77),
            (2, 124),
            (2, 157),
            (32, 160),
            (32, 228),
            (32, 284),
            (37, 327),
            (32, 356),
            (33, 510),
            (4, 510),
            (-95, 524),
            (10, 591),
            (100, 524),
            (180, 525),
            (181, 603),
            (164, 633),
            (164, 769),
            (95, 769),
            (89, 757),
            (13, 758),
        ]
    path = []
    ids = []
    anchors = []
    for xy in markers:
        k = min(net, key=lambda a: math.dist(xy, a))
        anchors.append(k)
        if not path:
            path.append(k)
        elif k != path[-1]:
            chain = nx.shortest_path(net, path[-1], k, weight="weight")
            path += chain[1:]
    for a, b in zip(path, path[1:]):
        uid = net[a][b]["osm"]
        if not ids or ids[-1] != uid:
            ids.append(uid)
    return LineString(path), ids, anchors


if __name__ == "__main__":
    items = list(read())
    line, ids, anchors = trace(items)
    print("Length", line.length, "ways", len(ids), "simple", line.is_simple)
    print([(round(x, 1), round(y, 1)) for x, y in line.simplify(0.9).coords])
    print("intersections", [(f.name, f.uid) for f, t in candidates(items) if line.intersects(f.g)])


def save(items, kit, revision, markers=None):
    from pathlib import Path

    import numpy as np

    exact, ids, anchors = trace(items, markers)
    # Low-pass the bends within the paved section. Keep exact osm geometry separately.
    length = exact.length
    knots = np.linspace(0, length, math.ceil(length / 1.12) + 1)
    points = shapely.line_interpolate_point(exact, knots)
    from scipy.ndimage import gaussian_filter1d

    xy = shapely.get_coordinates(points)
    filtered = gaussian_filter1d(xy, 0.86, axis=0, mode="nearest")
    filtered[[0, -1]] = xy[[0, -1]]
    smoothed = LineString(filtered)

    def point(p):
        return [round(p.x, 4), round(p.y, 4), 1.71]

    def look(i):
        a, b = (
            smoothed.interpolate(max(0, i - 1.84)),
            smoothed.interpolate(min(smoothed.length, i + 2.84)),
        )
        return math.atan2(b.y - a.y, b.x - a.x) - math.pi * 0.5

    bearings = np.unwrap([look(i) for i in np.linspace(0, smoothed.length, len(knots))])
    route = [
        (1 + round(d * 24 / 1.52), point(Point(*p)), round(a, 6))
        for d, p, a in zip(knots, filtered, bearings)
    ]
    hazards = [f for f in items if f["building"] or f["natural"] == "water"]
    clearance = min(smoothed.distance(f.g) for f in hazards)
    if clearance < 0.51:
        raise ValueError("Route touches a building or water")
    close = []
    for layer, a, p, scale, angle, tags in kit.info["instances"]:
        if a == "Drain" or a == "Verge":
            continue
        if smoothed.distance(Point(*p[:2])) < 0.89:
            close.append((a, p))
    if close:
        raise ValueError(close)
    kit.info["walk"] = route
    record = {
        "length_m": length,
        "animated_length_m": smoothed.length,
        "way_ids": ids,
        "smoothed_clearance_m": clearance,
        "instance_centers_within_0.89m": close,
        "exact_local_line": list(exact.coords),
        "route": route,
        "simple": smoothed.is_simple,
    }
    Path("scratch/" + revision + "-walk.json").write_text(json.dumps(record, ensure_ascii=False))
    print("ROUTE", length, clearance, len(route), flush=True)
