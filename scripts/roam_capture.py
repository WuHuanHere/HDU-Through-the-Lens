"""Inspect the evaluated daylight meshes for a compact, optional spatial preview.

This only reads a saved Blender scene. There are no visibility changes, source
photos or camera-dependent cuts. Each transform and material-slot variant is
retained. External Python handles all spatial binning and level-of-detail work.
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

import bpy
import numpy as np

root = Path.cwd()
sys.path.insert(0, str(root / "scripts"))
from check_positions import channels
from layout_view import material_id, triangles, vtx
from mathutils import Vector
from route_reader import WALKS
from walk_edition import BASE, EDITION, MODEL, NAME


def sha(path):
    with Path(path).open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def catalog(s, frame, file):
    s.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    palette = [{"name": "no slot", "rgb": [0.32, 0.32, 0.32]}]
    slots = {}
    for j, m in enumerate(bpy.data.materials, 1):
        slots[m] = j
        color = m.get("summer_rgb", m.diffuse_color)
        palette.append(
            {
                "name": m.name,
                "rgb": [float(c) for c in color[:3]],
                "leaf": bool(m.get("leaf_layer")),
                "habit": m.get("wenyi_leaf", ""),
            }
        )
    previous = {}
    records = []
    inactive = {
        obj.as_pointer()
        for col in s.collection.children
        if col.hide_render
        for obj in col.all_objects
    }
    objects = []
    serialized = 0

    def store(key, a):
        nonlocal serialized
        assert not a.dtype.hasobject and np.isfinite(a).all()
        a = np.ascontiguousarray(a)
        with file.open(key + ".npy", "w", force_zip64=True) as f:
            np.lib.format.write_array(f, a, allow_pickle=False)
        serialized += a.nbytes

    for ob in s.objects:
        if (
            ob.type not in ("MESH", "FONT", "CURVE", "SURFACE")
            or ob.hide_render
            or ob.as_pointer() in inactive
        ):
            continue
        ev = ob.evaluated_get(graph)
        convert = ob.type != "MESH"
        local = (
            tuple(material_id(slot.material, slots) for slot in ob.material_slots)
            if any(slot.link == "OBJECT" for slot in ob.material_slots)
            else ()
        )
        # Large amounts of geometry come from very small, explicitly modelled
        # bevels on flags. Use the original polygons when this is the only
        # modifier. Keep all evaluated bodies, shape keys, fonts and curves.
        source = (
            not convert
            and not ob.data.shape_keys
            and len(ob.modifiers) == 1
            and ob.modifiers[0].type == "BEVEL"
            and ob.modifiers[0].width < 0.042
        )
        key = (
            ("object", ob.as_pointer())
            if convert or (ob.modifiers and not source) or ob.data.shape_keys
            else ("mesh", ob.data.as_pointer(), local)
        )
        if key not in previous:
            me = ev.to_mesh() if convert else (ob.data if source else ev.data)
            try:
                if not me or not me.polygons:
                    continue
                tri, mid = triangles(me, slots)
                if local and not convert:
                    ids = np.empty(len(tri), "i")
                    me.loop_triangles.foreach_get("material_index", ids)
                    mid = np.array(local, "u2")[ids]
                verts = vtx(me)
                i = len(records)
                for token, values in zip("vtm", (verts, tri, mid), strict=True):
                    store(token + str(i), values)
                previous[key] = i
                records.append(
                    {
                        "name": ob.data.name,
                        "group": ob.users_collection[0].name,
                        "triangles": len(tri),
                        "vertices": len(verts),
                        "base": source,
                    }
                )
                if i % 250 == 0:
                    print("SURVEY", i, serialized // 2**20, flush=True)
            finally:
                if convert:
                    ev.to_mesh_clear()
        objects.append([previous[key], *(a for r in ev.matrix_world[:3] for a in r)])
    store("instances", np.array(objects, "<f4"))
    cameras = {}
    for obj in s.objects:
        if obj.type != "CAMERA" or obj.animation_data:
            continue
        eye = obj.matrix_world.translation
        line = obj.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        yaw = math.degrees(math.atan2(line.x, line.y))
        pitch = math.degrees(math.atan2(line.z, math.hypot(line.x, line.y)))
        cameras[obj.name] = [float(t) for t in (*eye, yaw, pitch, obj.data.lens)]
    for side, (_, name, start, stop) in WALKS.items():
        cam = s.objects[name]
        tilt, bank, _ = channels(cam, "rotation_euler")
        assert max(abs(bank.evaluate(f)) for f in range(start, stop + 1)) < 0.00001
        angles = np.array(
            [math.degrees(tilt.evaluate(f)) - 90 for f in range(start, stop + 1)],
            "<f4",
        )
        store("pitch_" + side, angles)
        cameras[side] = [start, stop, float(cam.data.lens)]
    sun = s.objects.get("Sun")
    ray = list(sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))) if sun else []
    assert len(ray) == 3 and ray[2] > 0.015
    print("SOLAR", ray, flush=True)
    assert not any(
        o.hide_render is False and o.get("weather_effect") for o in s.objects
    )
    return {
        "geometry": records,
        "materials": palette,
        "frame": frame,
        "instances": len(objects),
        "bytes": serialized,
        "revision": s["revision"],
        "cameras": cameras,
        "sun": ray,
    }


def main():
    s = bpy.context.scene
    scene = Path(bpy.data.filepath)
    key = s["revision"]
    assert Path.cwd() == root and not scene.is_symlink()
    assert s["edition"] == EDITION and scene.stem == key
    assert key == NAME and scene.resolve() == root / "scenes" / (key + ".blend")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=MODEL)
    opt = cli.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    out = opt.out
    if not __debug__ or out.parent.resolve() != root / BASE or out.suffix != ".npz":
        raise ValueError(f"Use a fresh .npz inside {BASE}")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    digest = sha(scene)
    frame = 57464
    mark = json.loads((root / "data/metadata" / (key + "-flight.json")).read_text())
    assert not mark["issues"] and mark["scene_sha256"] == digest
    temp = out.with_suffix(".partial")
    with ZipFile(temp, "x", compression=ZIP_STORED, allowZip64=True) as file:
        data = catalog(s, frame, file)
        data["sha256"] = digest
        encoded = json.dumps(
            data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode()
        with file.open("manifest.npy", "w") as entry:
            np.lib.format.write_array(
                entry, np.frombuffer(encoded, dtype="u1"), allow_pickle=False
            )
        print(
            "EXTRACTED",
            key,
            len(data["geometry"]),
            data["instances"],
            data["bytes"],
            flush=True,
        )
    assert sha(scene) == digest
    temp.rename(out)


if __name__ == "__main__":
    main()
