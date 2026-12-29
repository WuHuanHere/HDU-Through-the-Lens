"""Build the edition 66 look-dev layer on top of xiasha65.

The source scene is never overwritten. New geometry is clearly tagged as
inferred or look-development detail so it can be audited independently from
the OSM-derived campus shell.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]


def collection(scene, name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col


def material(name, color, roughness=0.65, metallic=0.0, noise_scale=None, bump_strength=0.0):
    old = bpy.data.materials.get(name)
    if old is not None:
        return old
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1.0)
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bs = t.nodes.new("ShaderNodeBsdfPrincipled")
    bs.location = (120, 0)
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Roughness"].default_value = roughness
    if "Metallic" in bs.inputs:
        bs.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.22
    t.links.new(bs.outputs[0], out.inputs[0])
    if noise_scale:
        tex = t.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 4.0
        tex.inputs["Roughness"].default_value = 0.78
        tex.location = (-470, 40)
        coord = t.nodes.new("ShaderNodeTexCoord")
        coord.location = (-700, 40)
        t.links.new(coord.outputs["Generated"], tex.inputs["Vector"])
        ramp = t.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-220, 140)
        ramp.color_ramp.elements[0].color = (*tuple(max(0, c * 0.58) for c in color), 1)
        ramp.color_ramp.elements[1].color = (*tuple(min(1, c * 1.32 + 0.03) for c in color), 1)
        t.links.new(tex.outputs["Fac"], ramp.inputs[0])
        t.links.new(ramp.outputs[0], bs.inputs["Base Color"])
        if bump_strength:
            bump = t.nodes.new("ShaderNodeBump")
            bump.location = (-10, -180)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.012
            t.links.new(tex.outputs["Fac"], bump.inputs["Height"])
            t.links.new(bump.outputs[0], bs.inputs["Normal"])
    return m


def _mesh_object(col, name, vertices, faces, mat, loc=(0.0, 0.0, 0.0), bevel=0.0):
    me = bpy.data.meshes.new(name + " · mesh")
    me.from_pydata(vertices, [], faces)
    me.update(calc_edges=True)
    for poly in me.polygons:
        poly.use_smooth = False
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    if mat:
        me.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Soft edge", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = "ANGLE"
    return o


def cube(col, name, loc, dims, mat, bevel=0.0):
    x, y, z = (float(v) * 0.5 for v in dims)
    vertices = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return _mesh_object(col, name, vertices, faces, mat, loc, bevel)


def cylinder_between(col, name, a, b, radius, mat, vertices=12):
    a, b = Vector(a), Vector(b)
    d = b - a
    n = max(6, int(vertices))
    verts = []
    for z in (-d.length * 0.5, d.length * 0.5):
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            verts.append((radius * math.cos(ang), radius * math.sin(ang), z))
    faces = [(tuple(range(n - 1, -1, -1))), (tuple(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    o = _mesh_object(col, name, verts, faces, mat, (a + b) * 0.5)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def sphere(col, name, loc, scale, mat, segments=16, rings=8):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    me = bpy.data.meshes.new(name + " · mesh")
    bm.to_mesh(me)
    bm.free()
    me.update(calc_edges=True)
    for poly in me.polygons:
        poly.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    o.scale = scale
    if mat:
        me.materials.append(mat)
    return o

def soften_existing_materials():
    for name in ("leaf", "leafFan", "glossLeaf", "glossMid", "glossBud"):
        m = bpy.data.materials.get(name)
        if not m or not m.node_tree:
            continue
        bs = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bs:
            continue
        if "Roughness" in bs.inputs:
            bs.inputs["Roughness"].default_value = max(0.56, float(bs.inputs["Roughness"].default_value))
        if "Specular IOR Level" in bs.inputs:
            bs.inputs["Specular IOR Level"].default_value = 0.19
        if "Coat Weight" in bs.inputs:
            bs.inputs["Coat Weight"].default_value = 0.04
        m["xiasha66_softened"] = True


def strengthen_track_grain():
    for name in ("laneRed", "cinder", "runOff"):
        m = bpy.data.materials.get(name)
        if not m or not m.node_tree:
            continue
        n = m.node_tree.nodes.get("Granules")
        if n:
            n.inputs["Scale"].default_value = 185.0
            n.inputs["Detail"].default_value = 5.0
            n.inputs["Roughness"].default_value = 0.84
        bump = m.node_tree.nodes.get("Bump")
        if bump:
            if "Strength" in bump.inputs:
                bump.inputs["Strength"].default_value = max(0.32, float(bump.inputs["Strength"].default_value))
            if "Distance" in bump.inputs:
                bump.inputs["Distance"].default_value = 0.009
        m["xiasha66_granular_finish"] = "185 cycles/m procedural rubber granule"


def study_lawn(scene, mats):
    col = collection(scene, "66 · 图书馆前学习草地 | Study lawn")
    if any(o.get("xiasha66_component") == "study_lawn" for o in col.objects):
        return 0
    grass, soil, wood, metal, cloth, skin, leaf = mats
    # Two lawns leave a generous central approach to the library south portico.
    for i, (x, y, w, h) in enumerate([(-29.0, 501.0, 28.0, 26.0), (29.0, 501.0, 28.0, 26.0)]):
        o = cube(col, f"66d · 图书馆前草地 {i+1}", (x, y, 0.045), (w, h, 0.09), grass, 0.08)
        o["xiasha66_component"] = "study_lawn"
        o["basis"] = "公开图书馆改造报道与场地照片，桌椅密度为视觉推断"
    # Narrow stepping pads make the grass read as a managed study garden.
    for j, x in enumerate(range(-11, 12, 4)):
        o = cube(col, f"66d · 图书馆前踏步 {j:02d}", (x, 508.0, 0.10), (2.2, 0.65, 0.08), soil, 0.04)
        o["xiasha66_component"] = "study_lawn"

    rng = random.Random(6601)
    table_xy = [(-36, 493), (-24, 510), (-14, 494), (16, 510), (27, 493), (37, 510)]
    for i, (x, y) in enumerate(table_xy):
        top = cylinder_between(col, f"66d · 学习桌桌面 {i:02d}", (x, y, 0.74), (x, y, 0.78), 0.82, wood, 20)
        top["xiasha66_component"] = "study_furniture"
        cylinder_between(col, f"66d · 学习桌支柱 {i:02d}", (x, y, 0.10), (x, y, 0.72), 0.075, metal, 10)
        for k, angle in enumerate((0.0, math.pi / 2, math.pi, math.pi * 1.5)):
            cx = x + math.cos(angle) * 1.25
            cy = y + math.sin(angle) * 1.25
            chair = cube(col, f"66d · 椅子 {i:02d}-{k}", (cx, cy, 0.39), (0.72, 0.72, 0.08), cloth, 0.08)
            chair.rotation_euler.z = angle
            chair["xiasha66_component"] = "study_furniture"
            cylinder_between(col, f"66d · 椅腿 {i:02d}-{k}", (cx, cy, 0.08), (cx, cy, 0.37), 0.035, metal, 8)
        # A small pot breaks up the repeated table rhythm.
        if i % 2 == 0:
            pot = cylinder_between(col, f"66d · 盆栽 {i:02d}", (x + 0.55, y + 0.22, 0.78), (x + 0.55, y + 0.22, 0.96), 0.16, soil, 12)
            sphere(col, f"66d · 盆栽冠幅 {i:02d}", (x + 0.55, y + 0.22, 1.15), (0.34, 0.34, 0.42), leaf, 16, 8)
    return len(table_xy)


def student(col, name, x, y, scale, mats, heading):
    wood, metal, cloth, skin, hair, leaf = mats
    rng = random.Random(abs(hash(name)) & 0xFFFF)
    h = 1.68 * scale
    # The body is built from rounded primitives to keep the silhouette soft in
    # close FPV passes. Clothing is matte and slightly varied per person.
    torso = cube(col, name + " · 上衣", (x, y, 0.92 * scale), (0.44 * scale, 0.30 * scale, 0.72 * scale), cloth, 0.09 * scale)
    torso.rotation_euler.z = heading
    sphere(col, name + " · 头", (x, y, 1.58 * scale), (0.17 * scale, 0.17 * scale, 0.20 * scale), skin)
    sphere(col, name + " · 头发", (x, y - 0.01, 1.68 * scale), (0.18 * scale, 0.18 * scale, 0.10 * scale), hair)
    for sign in (-1, 1):
        lx, ly = x + sign * 0.12 * scale, y
        cylinder_between(col, name + f" · 腿 {sign}", (lx, ly, 0.56 * scale), (lx + 0.03 * math.sin(heading), ly + 0.04, 0.11), 0.065 * scale, cloth, 8)
        ax = x + sign * 0.26 * scale
        cylinder_between(col, name + f" · 手臂 {sign}", (ax, y, 1.13 * scale), (ax + 0.05 * math.cos(heading), y + 0.03 * sign, 0.73 * scale), 0.045 * scale, skin, 8)
    if rng.random() > 0.25:
        pack = cube(col, name + " · 背包", (x - 0.19 * math.cos(heading), y - 0.19 * math.sin(heading), 1.02 * scale), (0.18 * scale, 0.10 * scale, 0.38 * scale), wood, 0.04 * scale)
        pack.rotation_euler.z = heading
    for obj in list(col.objects):
        if obj.name.startswith(name):
            obj["xiasha66_component"] = "student_instance"
            obj["basis"] = "原创程序化人物，姿态与服装为视觉推断"
    return h


def add_students(scene, mats):
    col = collection(scene, "66 · 图书馆前学习者 | Study students")
    if any(o.get("xiasha66_component") == "student_instance" for o in col.objects):
        return 0
    cloths = [material("HDU66_cloth_blue", (0.08, 0.14, 0.22), 0.86), material("HDU66_cloth_ochre", (0.36, 0.20, 0.08), 0.82), material("HDU66_cloth_green", (0.08, 0.22, 0.12), 0.85)]
    skin = mats[3]
    hair = material("HDU66_hair", (0.018, 0.012, 0.009), 0.9)
    wood, metal, _, _, _, leaf = mats
    cloth = cloths[0]
    points = [(-36, 493, 0.98, 0.1), (-24, 510, 1.02, 2.6), (-14, 494, 0.96, 1.2), (16, 510, 1.0, 3.0), (27, 493, 1.03, 5.3), (37, 510, 0.94, 0.5)]
    for i, (x, y, sc, hd) in enumerate(points):
        student(col, f"66d · 学生 {i+1:02d}", x + 0.22 * (i % 2), y + 0.17, sc, (wood, metal, cloths[i % len(cloths)], skin, hair, leaf), hd)
    return len(points)


def corridor_trees(scene, mats):
    col = collection(scene, "66 · 文一苑林荫长廊 | Corridor trees")
    if any(o.get("xiasha66_component") == "corridor_tree" for o in col.objects):
        return 0
    bark, leaf = mats
    rng = random.Random(6602)
    rows = [((-72, 758), (-33, 844)), ((-24, 758), (15, 844))]
    count = 0
    for row, (a, b) in enumerate(rows):
        for j, t in enumerate([i / 7 for i in range(8)]):
            x = a[0] + (b[0] - a[0]) * t + rng.uniform(-1.1, 1.1)
            y = a[1] + (b[1] - a[1]) * t + rng.uniform(-1.1, 1.1)
            height = rng.uniform(5.3, 6.8)
            trunk = cylinder_between(col, f"66d · 长廊树干 {row}-{j}", (x, y, 0.06), (x + rng.uniform(-0.25, 0.25), y + rng.uniform(-0.25, 0.25), height * 0.65), rng.uniform(0.11, 0.16), bark, 10)
            crown = sphere(col, f"66d · 长廊树冠 {row}-{j}", (x, y, height * 0.78), (rng.uniform(1.8, 2.4), rng.uniform(1.6, 2.2), rng.uniform(1.8, 2.6)), leaf)
            # Three overlapping lobes avoid the faceted single blob look.
            for k in range(2):
                sphere(col, f"66d · 长廊枝叶 {row}-{j}-{k}", (x + rng.uniform(-0.8, 0.8), y + rng.uniform(-0.8, 0.8), height * (0.62 + 0.12 * k)), (1.25, 1.15, 1.1), leaf)
            for obj in (trunk, crown):
                obj["xiasha66_component"] = "corridor_tree"
                obj["basis"] = "文一苑公开照片中的长廊树列，具体树位为推断"
            count += 1
    return count


def track_patch(scene, mat):
    col = collection(scene, "66 · 运动场颗粒近景 | Track grain")
    if any(o.get("xiasha66_component") == "track_grain_patch" for o in col.objects):
        return 0
    # Small explicit close-up patch near the western track pass. Its material
    # carries dense procedural rubber granules and shallow relief.
    patch = cube(col, "66d · 西跑道颗粒试片", (-306.0, 747.0, 0.105), (3.8, 4.8, 0.11), mat, 0.02)
    patch["xiasha66_component"] = "track_grain_patch"
    patch["basis"] = "运动场公开照片与现有跑道轮廓，颗粒尺度为材质推断"
    return 1


def improve_day(scene):
    sun = scene.objects.get("Sun")
    if sun:
        sun.data.energy = max(float(sun.data.energy), 4.8)
        sun.data.angle = math.radians(0.85)
        scene["xiasha66_daylight"] = "directional sun layer, 36–42 degree elevation"
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.38
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 66066
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.005
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene["xiasha66_temporal_stability"] = "fixed Cycles seed 66066, animated seed disabled, OIDN RGB/Albedo/Normal"


def build(scene):
    mats = (
        material("HDU66_bark", (0.13, 0.055, 0.025), 0.92, noise_scale=8.0, bump_strength=0.22),
        material("HDU66_leaf_soft", (0.06, 0.22, 0.045), 0.78, noise_scale=5.2, bump_strength=0.09),
        material("HDU66_study_wood", (0.28, 0.12, 0.045), 0.72, noise_scale=16.0, bump_strength=0.12),
        material("HDU66_study_metal", (0.12, 0.14, 0.15), 0.36, metallic=0.65, noise_scale=24.0, bump_strength=0.04),
        material("HDU66_study_cloth", (0.10, 0.16, 0.24), 0.88, noise_scale=20.0, bump_strength=0.05),
        material("HDU66_skin", (0.52, 0.25, 0.14), 0.72, noise_scale=32.0, bump_strength=0.03),
    )
    grass = material("HDU66_study_lawn", (0.075, 0.22, 0.045), 0.9, noise_scale=32.0, bump_strength=0.28)
    soil = bpy.data.materials.get("soil") or mats[0]
    track = material("HDU66_track_granule", (0.25, 0.035, 0.028), 0.82, noise_scale=185.0, bump_strength=0.58)
    soften_existing_materials()
    strengthen_track_grain()
    n_tables = study_lawn(scene, (grass, soil, mats[2], mats[3], mats[4], mats[5], mats[1]))
    n_students = add_students(scene, (mats[2], mats[3], mats[4], mats[5], mats[1], mats[1]))
    n_trees = corridor_trees(scene, (mats[0], mats[1]))
    n_patch = track_patch(scene, track)
    improve_day(scene)
    scene["revision"] = "xiasha66-explore"
    scene["edition"] = 66
    scene["xiasha66_counts"] = json.dumps({"tables": n_tables, "students": n_students, "corridor_trees": n_trees, "track_patches": n_patch})
    # The camera installer lives in its own module so the audit can import it.
    sys.path.insert(0, str(ROOT / "scripts"))
    from cinema66 import install

    install(scene)
    return {"tables": n_tables, "students": n_students, "corridor_trees": n_trees, "track_patches": n_patch}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=ROOT / "scenes/xiasha65-explore.blend")
    p.add_argument("--explore", type=Path, default=ROOT / "scenes/xiasha66-explore.blend")
    p.add_argument("--master", type=Path, default=ROOT / "scenes/xiasha66.blend")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if not args.source.exists():
        raise FileNotFoundError(args.source)
    if args.explore.exists() or args.master.exists():
        raise FileExistsError("xiasha66 output already exists. Remove only the incomplete outputs before retrying.")
    counts = build(bpy.context.scene)
    args.explore.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.explore))
    # The master is a byte-identical scene state with a separate filename. It is
    # kept independent so a user can edit the exploration file freely.
    bpy.ops.wm.save_as_mainfile(filepath=str(args.master))
    print("UPGRADE66", json.dumps(counts, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
