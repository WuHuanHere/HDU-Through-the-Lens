"""Compare actual Blender cameras with external solver and ray-test feature visibility."""

import json
import sys
from math import dist
from pathlib import Path
from statistics import median

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

root = Path(__file__).resolve().parents[1] / "data/metadata"
s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
deps = bpy.context.evaluated_depsgraph_get()
report = {}
sys.path.insert(0, str(root.parents[1] / "scripts"))
from studies import models

for bld, model in models(s.get("edition", 12)).items():
    for name, p in model["cameras"].items():
        if name not in s.objects and s.get("edition", 0) < model.get("since", 12):
            continue
        cam = s.objects[name]
        w, h = cam["photo_size"]
        assert list(cam["photo_size"]) == p["dimensions"]
        s.render.resolution_x = w
        s.render.resolution_y = h
        rows = []
        for obs in p["observations"]:
            point = Vector(obs["xyz"])
            x, y, z = world_to_camera_view(s, cam, point)
            assert z > 0
            view = [round(x * w, 4), round((1 - y) * h, 4)]
            from_solver = dist(obs["prediction"], view)
            ray = point - cam.location
            ok, hit, n, face, obj, matrix = s.ray_cast(
                deps, cam.location, ray.normalized(), distance=ray.length + 4
            )
            delta = (hit - cam.location).length - ray.length if ok else None
            rows.append(
                dict(
                    point=obs["point"],
                    role=obs["role"],
                    blender_uv=view,
                    blender_vs_solver_px=round(from_solver, 5),
                    error_px=round(dist(obs["uv"], view), 4),
                    first_surface=obj.name if ok else None,
                    depth_delta_m=round(delta, 3) if ok else None,
                )
            )
        worst = max(r["blender_vs_solver_px"] for r in rows)
        val = [r["error_px"] for r in rows if r["role"] == "review"]
        report[name] = dict(
            source=p["reference"],
            frame=s.frame_current,
            max_solver_difference_px=worst,
            review_median_px=median(val),
            review_max_px=max(val),
            observations=rows,
        )
        print(
            "REGISTRATION",
            name,
            "matrix",
            worst,
            "held-out",
            len(val),
            median(val),
            max(val),
            "intervening",
            [
                (r["point"], r["first_surface"])
                for r in rows
                if r["depth_delta_m"] is not None and r["depth_delta_m"] < -2.5
            ],
        )
        assert worst < 0.02, (name, worst)
(root / (s["revision"] + "-reproject.json")).write_text(
    json.dumps(report, indent=2, ensure_ascii=False) + "\n"
)
