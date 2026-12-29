"""Hash realized object placements and shared mesh buffers before and after adding the second take."""

import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
s.frame_set(1)
deps = bpy.context.evaluated_depsgraph_get()
h = hashlib.sha256()


def record(value):
    h.update(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
    h.update(b"\x00")


meshes = {}
instances = 0
fonts = 0
lights = 0
for ob in sorted(s.objects, key=lambda o: o.name):
    if ob.type not in ("MESH", "FONT", "LIGHT"):
        continue
    record([ob.name, ob.type, ob.data.name, ob.hide_render])
    if (ob.name == "Rain" or ob.get("weather_effect")) and ob.hide_render:
        # Blender skips hidden evaluation. Inspect its transform when it is actually visible below.
        h.update(np.eye(4, dtype="<f4").tobytes())
    else:
        h.update(np.asarray(ob.matrix_world, dtype="<f4").tobytes())
    if ob.type == "MESH":
        instances += 1
        meshes[ob.data.name] = ob.data
    elif ob.type == "FONT":
        fonts += 1
        record([ob.data.body, ob.data.size, ob.data.font.name])
    else:
        lights += 1
        record([ob.data.type, ob.data.energy, list(ob.data.color)])
for k, m in sorted(meshes.items()):
    record([k, len(m.vertices), len(m.loops), len(m.polygons), [q.name for q in m.materials]])
    for seq, prop, dtype, count in [
        (m.vertices, "co", "<f4", 3),
        (m.loops, "vertex_index", "<i4", 1),
        (m.polygons, "material_index", "<i4", 1),
        (m.polygons, "loop_start", "<i4", 1),
    ]:
        a = np.empty(len(seq) * count, dtype=dtype)
        seq.foreach_get(prop, a)
        if prop == "co":
            assert np.isfinite(a).all(), k
        h.update(a.tobytes())
    if s.get("edition", 0) >= 43:
        for layer in m.uv_layers:
            record([layer.name, layer.active_render])
            a = np.empty(len(m.loops) * 2, dtype="<f4")
            layer.uv.foreach_get("vector", a)
            assert np.isfinite(a).all(), k
            h.update(a.tobytes())
    if m.shape_keys:
        for key in m.shape_keys.key_blocks:
            record([key.name, key.frame, key.interpolation])
            a = np.empty(len(key.data) * 3, dtype="<f4")
            key.data.foreach_get("co", a)
            assert np.isfinite(a).all(), k
            h.update(a.tobytes())
if s.get("edition", 0) >= 18:
    for o in sorted((q for q in s.objects if q.get("walk_cycle") or q.get("athlete") or q.get("weather_effect") or q.name==s.get("starter_rig")), key=lambda q: q.name):
        if o.get("athlete") and o.parent:
            assert o.parent.name==s.get("starter_rig")
            continue
        anim = o.animation_data
        for c in anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves:
            record([o.name, c.data_path, c.array_index, [[a.type, a.mode_after] for a in c.modifiers]])
            a = np.empty(len(c.keyframe_points) * 2, dtype="<f4")
            c.keyframe_points.foreach_get("co", a)
            assert np.isfinite(a).all()
            h.update(a.tobytes())
views = 0
for cam in sorted(
    (o for o in s.objects if o.type == "CAMERA" and o.get("cut_in")), key=lambda o: o.name
):
    views += 1
    for frame in (cam["cut_in"], cam["cut_out"]):
        s.frame_set(frame)
        assert s.camera == cam
        record(
            [
                cam.name,
                frame,
                cam.data.lens,
                [list(x) for x in cam.matrix_world],
                s.view_settings.exposure,
                s.objects["Sun"].data.energy,
            ]
        )
for i in sorted((i for i in bpy.data.images if i.source == "FILE"), key=lambda q: q.name):
    assert i.packed_file
    h.update(i.packed_file.data)
assert views == (55 if s.get("edition",0)>=70 else 58 if s.get("flight_start") else 34 if s.get("feature_start") else 13)
if s.get("edition", 0) >= 12:
    s.frame_set(1004)
    rain = s.objects["Rain"]
    assert not rain.hide_render and rain.constraints[0].target == s.camera
    record([rain.name, rain.constraints[0].target.name, [list(x) for x in rain.matrix_world]])
result = dict(
    hash=h.hexdigest(),
    unique_meshes=len(meshes),
    mesh_instances=instances,
    vertices=sum(len(m.vertices) for m in meshes.values()),
    faces=sum(len(m.polygons) for m in meshes.values()),
    fonts=fonts,
    lights=lights,
    shots=views,
    # A removed actor can leave zero-user material datablocks until the second save.
    materials=len({p.material.name for o in s.objects for p in o.material_slots if p.material})
    if s.get("edition", 0) >= 18
    else len(bpy.data.materials),
)
print(result)
out = root / "data/metadata" / ("geometry-" + s["revision"] + ".json")
if s.get("geometry_version"):
    other = json.loads((out.parent / ("geometry-" + s["geometry_version"] + ".json")).read_text())
    assert other == result, (other, result)
    print("COLLECTION AND CAMERA MATCH")
out.write_text(json.dumps(result, indent=2) + "\n")
