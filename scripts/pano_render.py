"""Render complete equirectangular panoramas from the saved studio. Never save."""

import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
# Use the same device, image encoding, exposure and scene as film and stills.
# The caller passes --check so importing render cannot trigger a second job.
import render as renderer
from pano_views import VIEWS
from weather import apply

s = renderer.s
args = renderer.args
assert args.check and args.cameras and not args.weather
assert s["revision"] == os.environ["HDU_PANO_SCENE"]
assert s.get("feature_start") and s.get("still_frame")
s.render.resolution_y = args.width // 2
s.render.resolution_percentage = 100
s.render.use_border = False
if args.width >= 5000:
    s.cycles.use_auto_tile = True
    s.cycles.tile_size = 1536
renderer.fixed_environment()
for m in list(s.timeline_markers):
    s.timeline_markers.remove(m)
s.frame_set(s["still_frame"])
lens = bpy.data.cameras.new("360 observation")
cam = bpy.data.objects.new("360 observation", lens)
s.collection.objects.link(cam)
lens.type = "PANO"
lens.panorama_type = "EQUIRECTANGULAR"
lens.clip_start = 0.036
lens.clip_end = 6500
lens.dof.use_dof = False
cam.rotation_euler = (math.pi / 2, 0, 0)
s.camera = cam
old = None
views = {k: w for k, _, w, *_ in VIEWS}
for key in args.cameras:
    source = s.objects[key]
    assert source.type == "CAMERA" and source.name == key
    origin = source.matrix_world.translation
    ray = source.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    yaw = math.degrees(math.atan2(ray.x, ray.y))
    tilt = math.degrees(math.asin(ray.z))
    cam.location = origin
    phase = views[key]
    if phase != old:
        apply(s, phase)
        old = phase
    bpy.context.view_layer.update()
    assert (source.matrix_world.translation - cam.matrix_world.translation).length < 1e-5
    pose = dict(
        key=key,
        weather=phase,
        xyz=list(origin),
        yaw=yaw,
        tilt=tilt,
        frame=s.frame_current,
        revision=s["revision"],
        width=args.width,
        samples=args.samples,
    )
    dst = args.out / (key + ".json")
    if dst.exists():
        assert json.loads(dst.read_text()) == pose
    else:
        dst.write_text(json.dumps(pose, ensure_ascii=False, indent=2) + "\n")
    print("SPHERE", pose, flush=True)
    renderer.render(key)
