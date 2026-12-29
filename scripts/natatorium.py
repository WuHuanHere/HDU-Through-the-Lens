"""Link the actual pool luminaires to one editable rectangular light. Never adjusted per camera."""

import bpy


def install(scene, power=84):
    box = next(o for o in scene.objects if o.name == "游泳健身中心 · 池岸")
    # Derive the origin from the old pool, left edge of the deck and first truss line.
    roof = next(o for o in scene.objects if o.name == "游泳健身中心 · 屋架（推定）")
    x, y = roof.location[:2]
    group = box.users_collection[0]
    lights = bpy.data.lights.new("泳馆 · LED 阵列", "AREA")
    lights.shape = "RECTANGLE"
    lights.size = 0.21
    lights.size_y = 3.57
    lights.energy = power
    lights.color = (0.92, 0.96, 1.0)
    for dx in (-13, -6, 6, 13):
        for j in range(14):
            lamp = bpy.data.objects.new("泳馆 · 灯带", lights)
            lamp.location = (x + dx, y + (j - 6.5) * 6.5, 8.293)
            group.objects.link(lamp)
    source = roof.data.materials
    white = next(i for i, m in enumerate(source) if m.name == "white")
    emit = bpy.data.materials.new("泳馆 · 灯罩")
    emit.use_nodes = True
    n = emit.node_tree.nodes.get("Principled BSDF")
    n.inputs["Emission Color"].default_value = (0.92, 0.96, 1.0, 1.0)
    n.inputs["Emission Strength"].default_value = 3.8
    emit.cycles.emission_sampling = "NONE"
    source.append(emit)
    idx = len(source) - 1
    for p in roof.data.polygons:
        if (
            p.material_index == white
            and abs(p.center.z + roof.location.z - 8.31) < 0.002
            and p.normal.z < -0.9
        ):
            p.material_index = idx
    assert sum(p.material_index == idx for p in roof.data.polygons) == 56


if __name__ == "__main__":
    install(bpy.context.scene)
