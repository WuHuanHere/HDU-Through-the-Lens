"""Transient HDU sidebar for Blender 5.3. Run after opening a 76 model."""

import sys
from pathlib import Path

import bpy

scripts = str(Path(__file__).resolve().parent)
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import building_index76 as index

ROWS = index.records()
LIMIT = 5


def supported(scene):
    return scene and scene.get("revision") in {"xiasha76", "xiasha76-explore"}


def membership(scene):
    collections = {
        c.name: c.objects
        for c in scene.collection.children_recursive
        if c.name in index.COLLECTIONS
    }
    return index.groups(scene.objects, ROWS, collections)


def select(ctx, uid, scope):
    """Resolve at use time so undo, renamed objects and new view layers work."""
    row = ROWS[uid]
    bits = membership(ctx.scene)[uid]
    if (
        len(bits["main"]) != 1
        or bits["main"][0].get("building_type") != row["building_type"]
    ):
        raise ValueError("主体已更改、缺失或有多个副本，原来的选择保留")
    primary = bits["main"][0]
    targets = [primary]
    if scope in {"TAG", "LINKED"}:
        targets += bits["tag"]
    if scope == "LINKED":
        targets += bits["linked"]
    layer = ctx.view_layer
    space = ctx.space_data if ctx.area and ctx.area.type == "VIEW_3D" else None
    visible = [
        o
        for o in targets
        if not o.hide_select
        and o.name in layer.objects
        and o.visible_get(view_layer=layer, viewport=space)
    ]
    # Collection selectability can also restrict individual objects. Select
    # the anchor before disturbing the existing selection.
    if primary not in visible:
        raise ValueError("主体已隐藏、不可选或不在当前视图层")
    primary.select_set(True, view_layer=layer)
    if not primary.select_get(view_layer=layer):
        raise ValueError("当前集合不允许选择主体")
    for o in tuple(ctx.selected_objects):
        if o != primary:
            o.select_set(False, view_layer=layer)
    for o in visible:
        o.select_set(True, view_layer=layer)
    layer.objects.active = primary
    picked = [o for o in visible if o.select_get(view_layer=layer)]
    return (
        len(picked),
        len(targets) - len(picked),
        sum(o.data.users > 1 for o in picked),
    )


def focus(ctx):
    """Only frame an unlocked 3D viewport. Never move the film camera."""
    if not ctx.area or ctx.area.type != "VIEW_3D":
        return False
    space = ctx.space_data
    if (
        space.lock_camera
        or space.lock_object
        or space.lock_cursor
        or space.region_quadviews
    ):
        return False
    window = next((r for r in ctx.area.regions if r.type == "WINDOW"), None)
    if window:
        with ctx.temp_override(region=window):
            if bpy.ops.view3d.view_selected.poll():
                space.region_3d.view_perspective = "PERSP"
                return "FINISHED" in bpy.ops.view3d.view_selected(use_all_regions=False)
    return False


class HDU_OT_building_select(bpy.types.Operator):
    bl_idname = "hdu.building_select"
    bl_label = "选中建筑"
    bl_description = "替换当前选择，保留隐藏状态。编辑共用网格前请先检查用户数"
    bl_options = {"REGISTER", "UNDO"}  # noqa: RUF012 Blender expects a set.
    uid: bpy.props.StringProperty(name="清单编号")
    scope: bpy.props.EnumProperty(
        name="范围",
        items=[
            ("MAIN", "主体", "只选有建筑类型的主网格"),
            ("TAG", "同编号", "主体和相同轮廓编号的细部，例如宿舍阳台"),
            (
                "LINKED",
                "含关联项",
                "另含关联的构件、局部庭院和铺装，独立编号的连桥分开",
            ),
        ],
    )

    @classmethod
    def poll(cls, ctx):
        return supported(ctx.scene) and ctx.mode == "OBJECT"

    def execute(self, ctx):
        if self.uid not in ROWS:
            self.report({"WARNING"}, "未知校内编号")
            return {"CANCELLED"}
        try:
            count, skipped, shared = select(ctx, self.uid, self.scope)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        text = f"{ROWS[self.uid]['title']} · 已选 {count} 个"
        if skipped:
            text += f" · 跳过 {skipped} 个"
        if shared:
            text += f" · {shared} 个使用共用网格"
        if ctx.window_manager.hdu76_frame and not focus(ctx):
            text += " · 视角未切换"
        self.report({"INFO"}, text)
        return {"FINISHED"}


class HDU_OT_building_entry(bpy.types.Operator):
    bl_idname = "hdu.building_entry"
    bl_label = "查看建筑清单"
    bl_description = "按清单编号或当前活动网格查看建模依据"
    uid: bpy.props.StringProperty(options={"SKIP_SAVE"})
    step: bpy.props.IntProperty(options={"SKIP_SAVE"})

    def execute(self, ctx):
        if self.step:
            wm = ctx.window_manager
            pages = (len(index.matches(ROWS, wm.hdu76_query)) + LIMIT - 1) // LIMIT
            if pages:
                wm.hdu76_page = (wm.hdu76_page + self.step) % pages
            return {"FINISHED"}
        key = self.uid
        if not key:
            obj = ctx.active_object
            if obj and obj.type == "MESH":
                cols = {
                    uid
                    for c in obj.users_collection
                    if (uid := index.collection_uid(obj, c.name))
                }
                parts = {obj.name: cols.pop()} if len(cols) == 1 else {}
                match = index.identify(obj, ROWS, parts)
                if match:
                    key = match[0]
        if key not in ROWS:
            self.report({"WARNING"}, "活动物体没有对应的校内建筑编号")
            return {"CANCELLED"}
        ctx.window_manager.hdu76_query = key
        return {"FINISHED"}


class HDU_PT_buildings76(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "HDU"
    bl_label = "查找与选择建筑"
    bl_options = {"DEFAULT_CLOSED"}  # noqa: RUF012 Blender expects a set.

    @classmethod
    def poll(cls, ctx):
        return supported(ctx.scene)

    def draw(self, ctx):
        layout = self.layout
        wm = ctx.window_manager
        layout.prop(
            wm,
            "hdu76_query",
            text="",
            icon="VIEWZOOM",
            placeholder="图书馆、九教、宿舍2…",
        )
        layout.operator(
            "hdu.building_entry", text="从活动网格查编号", icon="EYEDROPPER"
        )
        keys = index.matches(ROWS, wm.hdu76_query)
        if not keys:
            layout.label(text="没有匹配的校内轮廓")
            return
        if len(keys) > 1:
            page = wm.hdu76_page % ((len(keys) + LIMIT - 1) // LIMIT)
            first = page * LIMIT
            nav = layout.row(align=True)
            if len(keys) > LIMIT:
                nav.operator("hdu.building_entry", text="", icon="TRIA_LEFT").step = -1
            nav.label(text=f"{first + 1}–{min(first + LIMIT, len(keys))} / {len(keys)}")
            if len(keys) > LIMIT:
                nav.operator("hdu.building_entry", text="", icon="TRIA_RIGHT").step = 1
            for key in keys[first : first + LIMIT]:
                layout.operator("hdu.building_entry", text=ROWS[key]["title"]).uid = key
            return
        key = keys[0]
        r = ROWS[key]
        box = layout.box()
        box.label(text=r["title"], icon="HOME")
        box.label(text=f"{r['parcel']} · {key}")
        box.label(text=f"模型估高 {float(r['height_m']):.1f} m · {r['reason']}")
        if r["correction"]:
            box.label(text="轮廓有校正，详见楼栋清单", icon="INFO")
        layout.prop(wm, "hdu76_frame", text="选择后在自由视角中居中")
        buttons = layout.column(align=True)
        for scope, name in (
            ("MAIN", "主体"),
            ("TAG", "同编号构件"),
            ("LINKED", "含关联项与局部场地"),
        ):
            op = buttons.operator("hdu.building_select", text=name)
            op.uid = key
            op.scope = scope
        if ctx.mode != "OBJECT":
            layout.label(text="切回物体模式以选中", icon="INFO")
        layout.label(text="共用网格请先检查用户数", icon="LINKED")


CLASSES = (HDU_OT_building_entry, HDU_OT_building_select, HDU_PT_buildings76)


def reset_page(wm, ctx):
    wm.hdu76_page = 0


def register():
    manager = bpy.types.WindowManager
    manager.hdu76_page = bpy.props.IntProperty(
        name="页码", min=0, options={"SKIP_SAVE"}
    )
    manager.hdu76_query = bpy.props.StringProperty(
        name="楼名或编号", update=reset_page, options={"TEXTEDIT_UPDATE", "SKIP_SAVE"}
    )
    manager.hdu76_frame = bpy.props.BoolProperty(name="视角居中", options={"SKIP_SAVE"})
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    for key in ("hdu76_query", "hdu76_page", "hdu76_frame"):
        delattr(bpy.types.WindowManager, key)


if __name__ == "__main__":
    register()
