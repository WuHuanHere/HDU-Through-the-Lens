"""Recheck in plan. Project in the geographic environment, never inside Blender."""

import json
import sys
from pathlib import Path

import numpy as np
import shapely as shp
from district import District
from outer_layers import blocks
from site_data import read


def actual_surfaces(archive, name, materials):
    data = json.loads(archive["manifest"].tobytes())
    k = next(str(i) for i, t in enumerate(data["objects"]) if t[1].startswith(name))
    palette = data["objects"][int(k)][3]
    v, i, o, f = [archive[key + k] for key in "viof"]
    count = np.diff(np.r_[o, len(i)])
    q = o[np.isin(f, [palette.index(m) for m in materials if m in palette]) & (count == 3)]
    tri = v[i[q[:, None] + np.arange(3)]]
    # All these layers are CDT caps extruded on level ground. Negative bases
    # excluded. Select wet top separately from land skins.
    z = tri[:, :, 2]
    top = np.all(abs(z + 0.326) < 0.01, axis=1) if "lake" in materials else np.min(z, axis=1) > 0
    assert top.any()
    return shp.polygons(tri[top, :, :2])


def check(version):
    district = District(list(read()))
    core = district.core
    g = blocks(district.features, core)
    with np.load(f"scratch/{version}.npz", allow_pickle=False) as archive:
        model = json.loads(archive["manifest"].tobytes())
        # The high-detail kerb has its own weathered aggregate surface.
        # Use the attribute actually emitted by landscape rather than skipping it.
        edge = "kerb" if model["edition"] >= 64 else "cap"
        caps = actual_surfaces(archive, "道路 · 中心线", [edge])
        area = shp.area(caps)
        length = shp.length(caps)
        radius = np.divide(2 * area, length, out=np.zeros_like(area), where=length > 0)
        curb = dict(
            total_m2=round(float(area.sum()), 2),
            triangles=len(caps),
            max_inradius_m=round(float(radius.max()), 4),
            excess_triangle_count=int((radius > 0.156).sum()),
            excess_area_m2=round(float(area[radius > 0.156].sum()), 2),
        )
        wet = actual_surfaces(archive, "月雅湖 · 水池", ["lake", "pond"])
        inner = actual_surfaces(archive, "道路 · 中心线", ["road", "path", "forestone", edge])
        outer = actual_surfaces(archive, "外围道路及水系", ["road"])
    xy = [
        p[:2] for _, _, p, _, _, tags in model["instances"] if tags.get("basis") == "regional inferred"
    ]
    points = shp.points(xy)
    proxies = [q for q, r, h in district.additions]

    def gap(target, features):
        tree = shp.STRtree(features)
        return round(float(tree.query_nearest(target, return_distance=True)[1].min()), 4)

    pt_clearance = {
        k: gap(points, fs)
        for k, fs in dict(
            core=[core], road=district.street_shapes, water=district.water, built=district.solid
        ).items()
    }
    rendered = {}
    for lab, target, threshold in [
        ("water", wet, 1.79),
        ("near_road", inner, 0.41),
        ("outer_road", outer, 0.41),
        ("all_water_sources", district.water, 1.79),
    ]:
        t = shp.STRtree(target)
        ids = np.unique(t.query(points, predicate="dwithin", distance=threshold)[0])
        print(lab, len(ids), "samples", points[ids[:3]])
        rendered[lab] = dict(minimum=gap(points, target), axis_limit=threshold, below_limit=len(ids))
    boxes = {
        k: gap(proxies, fs)
        for k, fs in dict(
            core=[core], road=g["streets"], water=g["water"], built=g["footprints"], green=g["park"]
        ).items()
    }
    spare = shp.STRtree(proxies)
    twice = spare.query(proxies, predicate="dwithin", distance=2.58)
    assert (twice[0] == twice[1]).all()
    report = dict(
        version=version,
        stems=len(xy),
        proxies=len(proxies),
        minimum_stem_axis_m=pt_clearance,
        minimum_wall_m=boxes,
        triangles_and_sources=rendered,
        curb=curb,
        assumptions="Centre at grade. Crown extent, guard rails, ramps, bus stops and off-map paths not tested.",
    )
    Path("data/metadata", version + "-outer.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)
    assert min(boxes.values()) > 1.62 and boxes["core"] >= 86
    if model["edition"] >= 30:
        assert min(pt_clearance.values()) >= 1.798
        assert not any(t["below_limit"] for t in rendered.values())
        assert not curb["excess_triangle_count"]


if __name__ == "__main__":
    check(sys.argv[1])
