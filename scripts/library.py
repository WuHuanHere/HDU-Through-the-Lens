"""Create an editable, non-georeferenced Blender Asset Browser collection."""

import json
import sys
import uuid
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from shaders import material

folder = root / "assets/library"
folder.mkdir(parents=True, exist_ok=True)
file = folder / "Courtyard-03.blend"
if file.exists():
    raise FileExistsError(file)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = "Courtyard · Components"
s.unit_settings.system = "METRIC"
s.render.engine = "CYCLES"
s.cycles.samples = 32
s.view_settings.view_transform = "AgX"
world = bpy.data.worlds.new("Studio")
s.world = world
world.color = (0.58, 0.64, 0.72)
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.59, 0.69, 0.83, 1)
s.render.resolution_x = 1600
s.render.resolution_y = 900
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
collection = {}
catalog = {}
for name in ["Plants", "Furniture", "Figures", "Architecture", "Materials"]:
    c = bpy.data.collections.new(name)
    collection[name] = c
    s.collection.children.link(c)
    catalog[name] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "HDU-Through-the-Lens/" + name))


def asset(data, kind):
    data.asset_mark()
    data.asset_data.catalog_id = catalog[kind]
    data.asset_data.description = "Procedural " + kind.lower() + " | metres | editable mesh or material"
    data.asset_data.tags.new("Courtyard")
    data.asset_data.tags.new(kind)


n = {key: 0 for key in catalog}
data = np.load(root / "scratch/components.npz", allow_pickle=False)
source = json.loads(data["manifest"].tobytes())
for i, (_, title, props, mats) in enumerate(source["objects"]):
    plant = title.startswith("Tree") or title in ("Willow", "Verge", "Azalea", "Photinia", "Laurel")
    category = (
        "Plants"
        if plant
        else "Architecture"
        if title.startswith("Bay")
        else "Figures"
        if title.startswith("Walker")
        else "Furniture"
    )
    ix = n[category]
    n[category] += 1
    v, loop, off, f = (data[ch + str(i)] for ch in "viof")
    me = bpy.data.meshes.new(title)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(len(loop))
    me.loops.foreach_set("vertex_index", loop)
    me.polygons.add(len(off))
    me.polygons.foreach_set("loop_start", off)
    for m in mats:
        me.materials.append(material(m))
    me.polygons.foreach_set("material_index", f)
    me.polygons.foreach_set("use_smooth", np.zeros(len(f), np.bool_))
    me.update(calc_edges=True)
    if me.validate():
        raise ValueError(title)
    obj = bpy.data.objects.new(title, me)
    collection[category].objects.link(obj)
    obj.location = {
        "Plants": (-20 + ix * 10 if ix < 5 else -11 + (ix - 5) * 6, 2 if ix < 5 else -7, 0),
        "Furniture": (-16 + ix * 4, -11, 0),
        "Figures": (7 + ix * 1.3, -11, 0),
        "Architecture": (-15 + (ix % 2) * 30, 11 + 16 * (ix // 2), 0),
    }[category]
    asset(obj, category)
for k in (
    "road",
    "patch",
    "granite",
    "grass",
    "turf",
    "lake",
    "track",
    "pale",
    "path",
    "truss",
    "scarlet",
    "brick2",
):
    material(k)
for m in bpy.data.materials:
    if m.node_tree:
        for node in m.node_tree.nodes:
            if node.name == "Night light":
                node.outputs[0].default_value = 0.045
            if node.name == "Wetness":
                node.outputs[0].default_value = 0.12
        asset(m, "Materials")
        n["Materials"] += 1
cam = bpy.data.objects.new("Inspection", bpy.data.cameras.new("Inspection"))
s.collection.objects.link(cam)
cam.location = (28, -81, 42)
cam.data.lens = 36
cam.rotation_euler = (Vector((0, 11, 9.8)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
s.camera = cam
sun = bpy.data.lights.new("Key", "SUN")
sun.energy = 3
o = bpy.data.objects.new("Key", sun)
s.collection.objects.link(o)
o.rotation_euler = (0.52, -0.41, -0.12)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        a = area.spaces.active
        a.shading.color_type = "MATERIAL"
        a.overlay.show_overlays = False
        a.region_3d.view_perspective = "CAMERA"
bpy.ops.mesh.primitive_plane_add(size=320, location=(0, 0, -0.055))
plinth = bpy.context.object
plinth.name = "Display ground · not an asset"
plinth.data.materials.append(material("concrete"))
notes = bpy.data.texts.new("Notes")
notes.write(
    "Non-geographic components. Original meshes and procedural code distributed with the project, PBR files from Poly Haven (CC0). No map data.\n"
)
bpy.ops.file.pack_all()
for image in bpy.data.images:
    if image.source == "FILE":
        for packed in image.packed_files:
            packed.filepath = "//../cache/" + Path(packed.filepath).name
assert all(t.packed_file for t in bpy.data.images if t.source == "FILE")
(folder / "blender_assets.cats.txt").write_text(
    "VERSION 1\n"
    + "\n".join(uid + ":Courtyard/" + cat + ":" + cat for cat, uid in catalog.items())
    + "\n"
)
bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True)
print("ASSETS", n)
