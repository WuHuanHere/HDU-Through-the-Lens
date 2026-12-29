"""In a throwaway Blender process, exercise the 76 building sidebar without saving."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import building_select76 as tool


def snapshot(scene):
    return (
        scene.camera.name,
        scene.frame_current,
        scene.frame_start,
        scene.frame_end,
        tuple(
            (o.name, tuple(map(tuple, o.matrix_world)))
            for o in scene.objects
            if o.type == "CAMERA"
        ),
        tuple((c.name, c.hide_render, c.hide_viewport) for c in bpy.data.collections),
        tuple((o.name, o.hide_render, o.hide_viewport) for o in scene.objects),
        len(bpy.data.meshes),
        len(bpy.data.materials),
    )


def verify():
    ctx = bpy.context
    scene = ctx.scene
    assert bpy.app.background and tool.supported(scene)
    saved = snapshot(scene)
    tool.register()
    wm = ctx.window_manager
    rows = tool.ROWS
    groups = tool.membership(scene)
    assert len(rows) == len(groups) == 94
    assert len(
        {o.name for parts in groups.values() for part in parts.values() for o in part}
    ) == sum(len(part) for parts in groups.values() for part in parts.values())
    assert not wm.hdu76_frame
    assert bpy.ops.hdu.building_entry(step=-1) == {"FINISHED"}
    assert wm.hdu76_page == (len(rows) - 1) // tool.LIMIT
    wm.hdu76_query = "宿舍2"
    assert wm.hdu76_page == 0
    totals = {"main": 0, "tag": 0, "linked": 0}
    examples = {}
    for key, group in groups.items():
        (main,) = group["main"]
        for field in ("label", "building_type", "height_basis", "storeys"):
            assert str(main[field]) == rows[key][field], (key, field)
        assert abs(main["height_m"] - float(rows[key]["height_m"])) < 0.0001
        assert tool.select(ctx, key, "MAIN")[:2] == (1, 0), key
        assert ctx.active_object == main
        assert [o.name for o in ctx.selected_objects] == [main.name]
        for kind, members in group.items():
            totals[kind] += len(members)
        if key in {
            "w502268386",
            "w512991385",
            "w502268388",
            "r7465404",
            "w502268396",
            "w700999811",
            "w547180569",
            "w649459022",
        }:
            examples[key] = {}
            for scope in ("TAG", "LINKED"):
                members = group["main"] + group["tag"]
                if scope == "LINKED":
                    members += group["linked"]
                result = tool.select(ctx, key, scope)
                assert result[:2] == (len(members), 0), (key, scope, result)
                assert {o.name for o in ctx.selected_objects} == {
                    o.name for o in members
                }
                examples[key][scope] = result
            ctx.view_layer.objects.active = members[-1]
            assert bpy.ops.hdu.building_entry() == {"FINISHED"}
            assert wm.hdu76_query == key
    assert totals["main"] == 94
    assert totals["tag"] > 7900 and totals["linked"] > 100
    assert examples["w547180569"]["LINKED"][2] > 1000
    assert {o.data.name for o in groups["w649459022"]["linked"]} == {
        "逸凡坡 · 兰亭台地",
        "兰亭 · 随坡石径",
        "兰亭 · 木构及斗拱",
        "兰亭 · 攒尖屋面与翘角",
    }
    assert len([o for o in groups["w700999811"]["linked"] if o.get("letter")]) == 10
    uid = "w502268388"
    assert bpy.ops.hdu.building_select(uid=uid, scope="LINKED") == {"FINISHED"}
    assert len(ctx.selected_objects) == examples[uid]["LINKED"][0]
    # Locked and hidden meshes must not be unlocked by a lookup.
    other = groups["w502268386"]["main"][0]
    prior = other.hide_select
    other.hide_select = True
    try:
        assert bpy.ops.hdu.building_select(uid="w502268386", scope="MAIN") == {
            "CANCELLED"
        }
        assert other.hide_select and ctx.active_object == groups[uid]["main"][0]
    finally:
        other.hide_select = prior
    area = next(a for a in ctx.screen.areas if a.type == "VIEW_3D")
    sidebar = next(r for r in area.regions if r.type == "UI")
    with ctx.temp_override(area=area, region=sidebar):
        space = ctx.space_data
        space.region_3d.view_perspective = "CAMERA"
        space.lock_camera = True
        assert not tool.focus(ctx) and space.region_3d.view_perspective == "CAMERA"
        space.lock_camera = False
        assert tool.focus(ctx) and space.region_3d.view_perspective == "PERSP"
    assert saved == snapshot(scene)
    tool.unregister()
    print(
        "BUILDINGS VERIFIED",
        scene["revision"],
        json.dumps([totals, examples]),
        flush=True,
    )


if __name__ == "__main__":
    verify()
