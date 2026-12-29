"""Probe local mesh contacts where the building ledger alone is ambiguous.

Read an actual 76 save in a background Blender process. A nonempty BVH
overlap detects a join at this scale, not structural or survey accuracy.
Do not use a ground object, vegetation or arbitrary bounding boxes as a
substitute for either side of the named join.
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import building_select76 as tool

HILL = "w649459022"
RING = "r9743568"
PODIUM = "w700999811"
SCHOOL = "w502268386"

# Match the exact mesh name within a ledger group, so a whole school or a
# nearby tree cannot accidentally count as the required end of a gallery.
JOINS = (
    (HILL, "兰亭 · 石基与坐凳", HILL, "逸凡坡 · 兰亭台地"),
    (HILL, "兰亭 · 石基与坐凳", HILL, "兰亭 · 木构及斗拱"),
    (HILL, "兰亭 · 木构及斗拱", HILL, "兰亭 · 攒尖屋面与翘角"),
    (RING, "四教 · 双层挑檐和楼板", PODIUM, "四教 · 南面 · 裙房与西廊柱网"),
    (RING, "四教 · 双层挑檐和楼板", PODIUM, "四教 · 入口架空层 · 柱与顶板"),
    ("w512993535", "信义楼 · 北廊", SCHOOL, "信义楼 · 中楼 · 高翼与纵向交通"),
    ("w512993535", "信义楼 · 北廊", SCHOOL, "信义楼 · 北楼 · 向南退台"),
    ("w512993536", "信义楼 · 南廊", SCHOOL, "信义楼 · 南楼 · 六跨与半层窗"),
    ("w512993536", "信义楼 · 南廊", SCHOOL, "信义楼 · 中楼 · 高翼与纵向交通"),
)


def verify():
    scene = bpy.context.scene
    if not __debug__ or not bpy.app.background or not tool.supported(scene):
        raise ValueError("Check an unedited 76 model with background Blender")
    groups = tool.membership(scene)
    graph = bpy.context.evaluated_depsgraph_get()

    @lru_cache(maxsize=4)
    def tree(key, name):
        (member,) = [
            obj
            for group in groups[key].values()
            for obj in group
            if obj.data.name == name
        ]
        assert not member.hide_render, name
        obj = member.evaluated_get(graph)
        matrix = obj.matrix_world
        return BVHTree.FromPolygons(
            [matrix @ v.co for v in obj.data.vertices],
            [tuple(face.vertices) for face in obj.data.polygons],
        )

    counts = []
    for uid, name, other_uid, other in JOINS:
        pairs = tree(uid, name).overlap(tree(other_uid, other))
        if not pairs:
            raise ValueError(f"No mesh contact between {name} and {other}")
        counts.append(len(pairs))
        print(name, "↔", other, len(pairs), flush=True)
    print("CONTACTS VERIFIED", scene["revision"], json.dumps(counts), flush=True)


if __name__ == "__main__":
    verify()
