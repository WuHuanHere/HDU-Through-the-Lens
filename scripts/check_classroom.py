"""Check the real No. 2 facade after reopening. No render-time geometry fixes."""

import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
s.frame_set(56480)
version = s["revision"]
with np.load(
    root / "scratch" / (version.removesuffix("-explore") + ".npz"), allow_pickle=False
) as src:
    expected = json.loads(src["manifest"].tobytes())["classrooms"]
assert len(expected) == 2
glass = bpy.data.materials["classGlass"]
assert any(n.type == "BSDF_TRANSPARENT" for n in glass.node_tree.nodes)
assert any(n.type == "FRESNEL" for n in glass.node_tree.nodes)
assert "Enamel · age" in bpy.data.materials["vermilion"].node_tree.nodes
report = {}
for label, meta in expected.items():
    body, inner = (s.objects[label + suffix] for suffix in ("", " · 窗内"))
    assert inner["classroom"] and body["host"] == inner["host"]
    assert not inner.hide_render and not body.hide_render
    assert inner.visible_get() and body.visible_get()
    slot = inner.data.materials.find(glass.name)
    assert slot >= 0
    panes = [
        f
        for f in inner.data.polygons
        if f.material_index == slot and f.normal.y < -0.86 and f.area > 0.11
    ]
    assert len(panes) == 2 * meta["lights"], (label, len(panes))
    assert sum(abs(f.normal.z) > 0.08 for f in panes) == meta["vents"]
    d = Vector((0, 1, 0))
    inverse = body.matrix_world.inverted()
    inside = inner.matrix_world.inverted()
    depths = []
    for p in panes:
        centre = inner.matrix_world @ p.center
        eye = centre - d * 0.496
        ob_hit, _, _, _ = body.ray_cast(inverse @ eye, d, distance=0.504)
        assert not ob_hit, (label, "pane buried in masonry", centre)
        hit, surface, _, k = inner.ray_cast(inside @ eye, d, distance=0.504)
        assert hit and k == p.index, (label, k, p.index, centre)
        assert (inner.matrix_world @ surface - centre).length < 0.00012
        hit, surface, _, _ = body.ray_cast(
            inverse @ (centre + d * 0.018), d, distance=2.2
        )
        assert hit, (label, "missing back wall", centre)
        depths.append((body.matrix_world @ surface - centre).length)
    assert min(depths) > 1.68 and max(depths) < 2.1
    report[label] = dict(
        **meta,
        tested_panes=len(panes),
        pane_to_shell_range_m=[round(min(depths), 4), round(max(depths), 4)],
    )

assert sum(v["rooms"] for v in report.values()) == 66
result = {
    "revision": version,
    "method": "Ray to every outer glass face centre. First hit by inner mesh, no early masonry hit. Distance through window pocket to body.",
    "limits": "Furnishings, shade style, open vents and interior depth are inferred. Aperture-centre rays do not inspect the whole building.",
    "fronts": report,
}
out = root / "data/metadata" / (version + "-classrooms.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print("CLASSROOM CHECK", sum(r["tested_panes"] for r in report.values()))
