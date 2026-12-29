"""Reopen and evaluate the seasonal light, dispersion and snow meshes.

Check the nominal edit and a second native playback pass in reverse. Use the
actual Cycles node inputs rather than just examining the proposed timeline.
"""

from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from phenology import START, END, CONTROLS, time, year
from powder import DRIFT, AIR, HEIGHT
from seasons import YEAR, FROST
from weather import apply

s = bpy.context.scene
v = s["revision"]
assert s["calendar"] == YEAR and list(s["year_span"]) == [START, END]
banks = [o for o in s.objects if o.get("weather_effect") == "bank"]
flakes = [o for o in s.objects if o.get("weather_effect") == "flurry"]
caps = [o for o in s.objects if o.get("weather_effect") == "bough"]
meta = json.loads(s["winter_meshes"])
assert len(banks) == 8 and len(flakes) >= 6
keys = {o.data.shape_keys for o in caps}
assert len(caps) == sum(r["instances"] for r in meta["crowns"]) > 200
assert len(keys) == len(meta["crowns"]) and None not in keys


def placement(o, name):
    return name, tuple(o.location), tuple(o.rotation_euler), tuple(o.scale)


# The support tree and its deposit must have the same transform and species,
# including rotation and unequal horizontal scales.
support = {
    placement(o, o.data.name) for o in s.objects if o.get("verge") in {"north", "south", "outer"}
}
if s.get("edition") == 76:
    garden = {
        placement(o, o.data.name)
        for o in s.objects
        if o.get("reading_plant") == "canopy" and o.data.name.startswith(("Ginkgo ", "Camphor "))
    }
    assert len(garden) == 22 and not garden.intersection(support)
    support.update(garden)
    assert len(flakes) == 12
    local = [o for o in flakes if o.name.startswith("中轴")]
    assert len(local) == 6 and all(len(o.data.vertices) == 3540 * 8 for o in local)
    assert all(o.dimensions.y > 296 and o.dimensions.z > 36 for o in local)
assert len(support) == len(caps) and support == {placement(o, o["within_crown"]) for o in caps}
assert sum(len(o.data.vertices) // o.get("snow_vertices",4) for o in flakes) == meta["flakes"]
assert all(o.modifiers[0].type == "NODES" and o.modifiers[0].node_group.name == DRIFT for o in banks)
assert len({i.name for i in bpy.data.images if i.get("campus_cache", "").startswith("snow/")}) == 6
mats = [m for m in bpy.data.materials if m.get("season_response")]
assert len(mats) >= 50 and all(m.node_tree.nodes[FROST].outputs[0].is_linked for m in mats)
assert not any(m.get("season_response") for m in bpy.data.materials if m.name.startswith("Campus · "))
assert all(m.node_tree.nodes["Autumn"].outputs[0].is_linked for m in mats if m.get("fall_rgb"))
clock = bpy.data.node_groups[YEAR].nodes
drift = bpy.data.node_groups[DRIFT].nodes[HEIGHT].outputs[0]
snow = bpy.data.materials["snowAir"].node_tree.nodes[AIR].outputs[0]
first, last = s["winter_active"]
assert first > START and last == END
weather = s.world.node_tree.nodes
sun = s.objects["Sun"]
graph = bpy.context.evaluated_depsgraph_get()
results = []
last_pos = None


def sample():
    return np.array(
        [
            *(clock[label].outputs[0].default_value for label in CONTROLS),
            sun.data.energy,
            sun.data.angle,
            *sun.rotation_euler,
            *sun.data.color,
            weather["Skylight"].inputs[1].default_value,
            weather["Cloud"].outputs[0].default_value,
            *weather["Tint"].inputs[2].default_value,
            s.view_settings.exposure,
            drift.default_value,
            snow.default_value,
        ]
    )


for j in range(START - 1, END + 2):
    s.frame_set(j)
    hidden = j < first or j > last
    assert all(o.hide_render == o.hide_viewport == hidden for o in banks + flakes + caps), j
    assert s.objects["Rain"].hide_render
    values = sample()
    on = START <= j <= END
    control, light = year(time(j))
    assert all(
        abs(key.key_blocks["Branch snow"].value - (0 if hidden else control[4] ** 0.579)) < 0.00001
        for key in keys
    ), j
    assert np.allclose(values[: len(CONTROLS)], control if on else 0, atol=0.00001)
    if not on:
        assert drift.default_value == snow.default_value == 0
        continue
    assert s.camera["weather"] == "seasons"
    assert abs(drift.default_value - control[4]) < 0.00001
    assert abs(light[2] - sun.data.energy) < 0.00001
    assert np.allclose(light[-1], sun.data.color, atol=0.00001)
    if not hidden:
        p = np.array([o.matrix_world.translation[:] for o in flakes])
        if last_pos is not None:
            velocity = (p - last_pos) * s.render.fps
            assert np.all((velocity[:, 2] < -0.39) & (velocity[:, 2] > -2.1)), (j, velocity)
        last_pos = p
    results.append(values)
assert len(results) == 192 and np.isfinite(results).all()
series = np.asarray(results)
assert np.diff(series[:, 4]).min() > -0.00001 and np.diff(series[:, 4]).max() < 0.052
assert np.max(np.abs(np.diff(series[:, 6]))) < 0.18
observed = {}
for frame in (END, START + 153, START + 108, START + 30, START):
    s.frame_set(frame)
    expected = series[frame - START]
    assert np.allclose(sample(), expected, atol=0.00001)
    if frame == END:
        for name, o in {o.data.name: o for o in caps}.items():
            mesh = o.evaluated_get(graph).data
            a = np.empty(len(mesh.vertices) * 3, "f")
            b = np.empty_like(a)
            mesh.vertices.foreach_get("co", a)
            o.data.shape_keys.key_blocks["Branch snow"].data.foreach_get("co", b)
            assert np.allclose(a, b, atol=0.00002), name
            o.data.vertices.foreach_get("co", b)
            reach = np.linalg.norm((a - b).reshape(-1, 3), axis=1)
            assert np.isfinite(reach).all() and 0.011 < reach.max() < 0.28, (name, reach.max())
        for o in banks:
            ev = o.evaluated_get(graph)
            mesh = ev.data
            assert len(mesh.vertices) == len(o.data.vertices)
            a = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", a)
            level = a.reshape(-1, 3)[:, 2]
            assert level.max() > 0.015 and level.min() <= 0 and np.std(level) > 0.003
            assert level.max() + o.matrix_world.translation.z < 0.29
            observed[o.name] = [round(float(x), 5) for x in np.percentile(level, [1, 50, 90, 99, 100])]
    # Native keys and the batch shortcut evaluate to identical lighting.
    apply(s, "seasons")
    assert np.allclose(sample(), expected, atol=0.00001), frame
stats = dict(
    revision=v,
    first=START,
    last=END,
    season_keys=len(series),
    flakes=meta["flakes"],
    tree_caps=len(caps),
    crown_keys=len(keys),
    branch_lobes=sum(r["instances"] * r["lobes"] for r in meta["crowns"]),
    actors=sorted(o.name for o in flakes),
    deposition_mesh_percentiles_m=observed,
    surfaces=len(mats),
    sample_hash=hashlib.sha256(series.round(5).tobytes()).hexdigest(),
    peak_frame_delta_snow=float(np.diff(series[:, 4]).max()),
    verified_batch_samples=5,
)
(root / "data/metadata" / (v + "-calendar.json")).write_text(
    json.dumps(stats, indent=2, ensure_ascii=False) + "\n"
)
print("CALENDAR", v, len(results), len(observed), stats["flakes"], stats["sample_hash"])
