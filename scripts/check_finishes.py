"""Reopen the saved Cycles project. Verify maps, material state, coverage and UV metrics."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from surface_classes import BRICK
from surfaces_install import RAIN, UV

s = bpy.context.scene
s.frame_set(1002)
version = s["revision"]
control = json.loads((root / "data/metadata/finishes.json").read_text())["surfaces"]
assets = {
    Path(item["url"]).name: (item, key)
    for record in control.values()
    for key, item in record["maps"].items()
}
masks = {
    name: json.loads(s[name])
    for name in ("streetmask", "runoff", "kiln", "veins", "chips", "epdm")
    if name in s
}
packed = {}
special = {}
if s.get("edition",0) >= 70:
    from campus_assets import manifest,validate
    special={name:row for name,row in manifest().items() if "pixels" in row}
sources=set()
for i in bpy.data.images:
    if not i.get("material_source"):
        continue
    assert i.packed_file
    data = i.packed_file.data
    if relative:=i.get("campus_cache"):
        record=special[relative]
        validate(data,record)
        assert tuple(record["pixels"])==tuple(i.size)
        assert record["colour"]==i.colorspace_settings.name
        assert i.packed_files[0].filepath==i.filepath_raw=="//../assets/cache/"+relative
        assert i.name==Path(relative).name and relative not in sources
        sources.add(relative)
    elif i.name in assets:
        record, key = assets[i.name]
        assert tuple(record["pixels"]) == tuple(i.size)
        assert hashlib.md5(data).hexdigest() == record["md5"]
        assert i.colorspace_settings.name == ("sRGB" if key == "Diffuse" else "Non-Color")
        assert i.packed_files[0].filepath == "//../assets/cache/finishes/" + i.name
    else:
        m = next((label for label in masks if i.name.endswith("-" + label + ".png")),None)
        assert m,(i.name,i.get("material_source"),i.filepath_raw)
        if m in ("kiln", "veins", "chips", "epdm"):
            assert hashlib.sha256(data).hexdigest() == masks[m]["sha256"]
        assert list(i.size) == [masks[m]["width"], masks[m]["height"]]
        assert i.colorspace_settings.name == "Non-Color"
    packed[i.name] = hashlib.sha256(data).hexdigest()
assert sources==set(special), (sources ^ set(special))
assert set(assets) <= set(packed) and len(packed) == len(assets) + len(masks) + len(sources)
if s.get("edition", 0) >= 63:
    chips = masks["chips"]
    assert chips["span_m"] == [1.28, 1.28, 10.24]
    assert 0.0004 < chips["third_channel_coverage"] < 0.015
    assert chips["percentiles"][3][1] - chips["percentiles"][1][1] > 96
    for key in ("road", "patch", "mastic"):
        if key not in bpy.data.materials:
            continue
        road = bpy.data.materials[key]
        assert road["aggregate_span_m"] == 1.28
        nodes = road.node_tree.nodes
        assert nodes["Minerals · 0.5 mm"].image == nodes["Repair seams · 4 mm"].image
        assert "Retained moisture" in nodes and "Wetness" in nodes
        asphalt = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        assert all(
            asphalt.inputs[sock].is_linked
            for sock in ("Coat Normal", "Coat Roughness", "Coat Weight", "Normal", "Roughness")
        )
active = {
    m for o in s.objects if o.type == "MESH" for m in o.data.materials if m and m.get("finish_layer")
}


def scalar(x):
    if isinstance(x, (int, float, str, bool)):
        return x
    if hasattr(x, "__len__"):
        return list(x)
    return None


def settings():
    desc = []
    for mat in sorted(active, key=lambda m: m.name):
        desc.append([mat.name, mat["finish_layer"]])
        t = mat.node_tree
        for node in sorted(t.nodes, key=lambda n: n.name):
            desc.append(
                [
                    node.name,
                    node.bl_idname,
                    *[
                        getattr(node, a, None)
                        for a in (
                            "operation",
                            "blend_type",
                            "projection",
                            "uv_map",
                            "extension",
                            "space",
                            "interpolation_type",
                        )
                    ],
                    node.image.name if node.type == "TEX_IMAGE" else None,
                    [
                        scalar(j.default_value)
                        for j in node.inputs
                        if hasattr(j, "default_value") and not j.is_linked
                    ],
                    node.outputs[0].default_value if node.type == "VALUE" else None,
                ]
            )
        desc.append(
            sorted(
                (l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier)
                for l in t.links
            )
        )
    return hashlib.sha256(json.dumps(desc, sort_keys=True, allow_nan=False).encode()).hexdigest()


graph = settings()
checks = []
for i in (1002, 1004, 1005, 1008):
    s.frame_set(i)
    checks.append(
        [
            i,
            *[
                bpy.data.materials[k].node_tree.nodes["Wetness"].outputs[0].default_value
                for k in ("road", "redBlocks", "limewash", "path", "grass")
            ],
        ]
    )
    assert np.ptp(checks[-1][1:]) < 1e-6
assert checks[0][1] < checks[2][1] <= checks[1][1]
meshes = {o.data for o in s.objects if o.type == "MESH" and UV in o.data.uv_layers}
count = 0
examples = []
for me in sorted(meshes, key=lambda m: m.name):
    # Compare actual physical edge lengths against UV deltas after moving
    # object pivots. Ignore faces below a millimetre and degenerate triangles.
    n = len(me.loops)
    uv = np.empty(n * 2, dtype="<f4")
    me.uv_layers[UV].uv.foreach_get("vector", uv)
    uv = uv.reshape(-1, 2)
    assert np.isfinite(uv).all()
    if RAIN in me.uv_layers:
        rain = np.empty(2 * n, dtype="<f4")
        me.uv_layers[RAIN].uv.foreach_get("vector", rain)
        assert np.isfinite(rain).all() and rain.min() >= 0.0 and rain.max() <= 1.0
    keys = set(i.name for i in me.materials if i) & (
        BRICK | {"road", "path", "cloudcoat", "limewash", "plinth", "hallstone"}
    )
    if not keys:
        continue
    v = np.empty(len(me.vertices) * 3, dtype="<f4")
    ids = np.empty(n, dtype="<i4")
    index = np.empty(len(me.polygons), dtype="<i4")
    start = np.empty_like(index)
    me.vertices.foreach_get("co", v)
    me.loops.foreach_get("vertex_index", ids)
    me.polygons.foreach_get("material_index", index)
    me.polygons.foreach_get("loop_start", start)
    f = np.array([m.name in keys for m in me.materials])[index]
    p = start[f]
    pts = v.reshape(-1, 3)[ids]
    t = p + 1
    d = np.linalg.norm(pts[t] - pts[p], axis=1)
    e = abs(np.linalg.norm(uv[t] - uv[p], axis=1) - d)
    ok = d > 0.1
    count += int(sum(ok))
    if ok.any() and e[ok].max() > 0.003:
        examples.append([me.name, float(e[ok].max())])
result = dict(
    revision=version,
    maps=packed,
    material_count=len(active),
    shaders_sha256=graph,
    metre_meshes=len(meshes),
    wall_meshes=sum(RAIN in me.uv_layers for me in meshes),
    checked_edges=count,
    exceptions=examples,
    weather=checks,
    masks=masks,
)
(root / "data/metadata" / (version + "-surfaces.json")).write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n"
)
print("SURFACES", len(active), len(packed), len(meshes), count, graph, len(examples), examples[:4])
assert not examples
if s.get("geometry_version"):
    ref = json.loads((root / "data/metadata" / (s["geometry_version"] + "-surfaces.json")).read_text())
    assert graph == ref["shaders_sha256"] and packed == ref["maps"]
