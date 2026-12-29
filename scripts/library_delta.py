"""Local and campus-wide differences between the two saved construction inputs.

Convex crown envelopes give a geometric comparison of the two plantings. The
values are not leaf coverage, a forest inventory or a measurement of the site.
"""

import argparse
import json
import re
from collections import Counter
from math import cos, sin
from pathlib import Path

import numpy as np
from east_copse import NAME, ZONE
from produce_sky import digest
from shapely import MultiPoint, Polygon, contains_xy, union_all
from vine_delta import hashed, shapes

TREES = ("Tree ", "Ginkgo ", "Maple ", "Willow", "Camphor ")


def coverage(manifest, data):
    tops = {}
    for i, (group, name, _, _) in enumerate(manifest["objects"]):
        if group == "MASTER" and name.startswith(TREES):
            xyz = data["v" + str(i)]
            crown = xyz[xyz[:, 2] > xyz[:, 2].max() * 0.45]
            hull = MultiPoint(crown[:, :2]).convex_hull
            tops[name] = np.array(hull.exterior.coords)
    patches = []
    roots = 0
    kinds = Counter()
    for _, name, (x, y, _), scale, turn, props in manifest["instances"]:
        if props.get("grove") == NAME:
            kinds[name] += 1
        if name not in tops or not (70 <= x <= 375 and 80 <= y <= 304):
            continue
        if contains_xy(ZONE, x, y):
            roots += 1
        s = scale[:2] if isinstance(scale, list) else scale
        c, t = cos(turn), sin(turn)
        boundary = (tops[name] * s) @ [[c, t], [-t, c]] + [x, y]
        patch = Polygon(boundary)
        if patch.intersects(ZONE):
            patches.append(patch.intersection(ZONE))
    surface = union_all(patches).area
    return {
        "trunks": roots,
        "approximate_crown_envelope_m2": round(surface, 2),
        "envelope_fraction": round(surface / ZONE.area, 5),
        "additions": dict(kinds),
    }


def snapshot(root, revision):
    import shapely

    # Baseline and update use the same local projection window.
    shapely.prepare(ZONE)
    path = root / "scratch" / (revision + ".npz")
    with np.load(path, allow_pickle=False) as src:
        m = json.loads(src["manifest"].tobytes())
        assert revision == "xiasha" + str(m["edition"])
        placed = Counter()
        for group, key, p, scale, angle, tags in m["instances"]:
            if isinstance(tags.get("exposed"), str):
                tags = {**tags, "exposed": hashed(src[tags["exposed"]])}
            row = json.dumps(
                [group, key, p, scale, angle, tags], sort_keys=True, ensure_ascii=False
            )
            placed[row] += 1
        return {
            "version": revision,
            "sha256": digest(path),
            "geometry": shapes(m["objects"], src),
            "instances": placed,
            "canopy": coverage(m, src),
            "walk": m["walk"],
            "strides": {
                name: hashed(src[name])
                for name in src.files
                if re.fullmatch(r"stride\d+", name)
            },
            "lights": m.get("library_lights"),
        }


def compare(a, b):
    assert a["walk"] == b["walk"] and a["strides"].keys() == b["strides"].keys()
    assert a["canopy"]["trunks"] < b["canopy"]["trunks"]
    assert a["canopy"]["envelope_fraction"] < b["canopy"]["envelope_fraction"]
    x, y = a["geometry"], b["geometry"]
    changed = sorted(k for k in x.keys() & y.keys() if x[k] != y[k])
    stable = sorted(k for k in x.keys() & y.keys() if x[k] == y[k])
    before, after = a["instances"], b["instances"]
    outside = []

    def group(diff):
        counts = Counter()
        for row, count in diff.items():
            _, name, (x, y, _), _, _, _ = json.loads(row)
            counts[name] += count
            if not (-64 < x < 65 and 483 < y < 546 or 99 < x < 341 and 110 < y < 258):
                outside.append([name, round(x, 3), round(y, 3), count])
        return dict(counts.most_common())

    return {
        "scope": "NPZ numeric buffers and material names by mesh occurrence. Excludes shaders, UV layers and animation keys. Plant envelopes are clipped plan-view convex hulls of the upper 55 per cent of each tree, allowing overlap. Not a survey, foliage density or ground cover.",
        "source": {d["version"]: d["sha256"] for d in (a, b)},
        "area_m2": round(ZONE.area, 2),
        "canopies": {d["version"]: d["canopy"] for d in (a, b)},
        "meshes_equal": len(stable),
        "changed": changed,
        "removed": sorted(x.keys() - y.keys()),
        "added": sorted(y.keys() - x.keys()),
        "placements_equal": (before & after).total(),
        "lost_or_moved": group(before - after),
        "new_or_moved": group(after - before),
        "outside_both_windows": outside,
        "walk_unchanged": True,
        "walkers": len(a["strides"]),
        "paths_changed": sorted(
            key for key in a["strides"] if a["strides"][key] != b["strides"][key]
        ),
        "lamp_plan": b["lights"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, default=Path("."))
    p.add_argument("--revision", default="xiasha74")
    args = p.parse_args()
    assert re.fullmatch(r"xiasha[0-9]+", args.revision) and int(args.revision[6:]) >= 74
    a = snapshot(args.base, "xiasha73")
    b = snapshot(Path("."), args.revision)
    print(json.dumps(compare(a, b), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
