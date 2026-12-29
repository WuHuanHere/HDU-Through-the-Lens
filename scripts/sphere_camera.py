"""One temporary equirectangular camera in an open 72 master. Never save it."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))

import render as renderer
from sky_walk import PLATES, STILL
from static_view import fixed_pose, single
from weather import apply

s = renderer.s
opts = renderer.args
assert s["revision"] == Path(bpy.data.filepath).stem == "xiasha72"
assert s["still_frame"] == STILL and s.frame_current == 56001 and not s["sunflowers"]
assert (
    opts.check and opts.cameras and not (opts.weather or opts.flowering or opts.locked)
)
assert opts.width % 32 == 0 and len(set(opts.cameras)) == len(opts.cameras)
assert not s.render.use_sequencer and s.render.engine == "CYCLES"
assert s.cycles.use_denoising and s.cycles.denoising_quality == "HIGH"
assert s.cycles.denoiser == "OPENIMAGEDENOISE" and s.cycles.seed == 70070
assert s.cycles.device == "GPU" and opts.device == "OPTIX"
s.render.resolution_y = opts.width // 2
s.render.resolution_percentage = 100
s.render.use_border = False
s.render.image_settings.color_depth = "8"
assert len(opts.cameras) == 1
single(s)
renderer.fixed_environment()
for marker in list(s.timeline_markers):
    s.timeline_markers.remove(marker)
lens = bpy.data.cameras.new("Full sphere · observation")
lens.type = "PANO"
lens.panorama_type = "EQUIRECTANGULAR"
lens.clip_start = 0.036
lens.clip_end = 6500
lens.dof.use_dof = False
cam = bpy.data.objects.new(lens.name, lens)
s.collection.objects.link(cam)
# North at the centre; east a quarter-turn to the right. Keep the sphere level.
cam.rotation_euler = (math.pi / 2, 0, 0)
s.camera = cam
assert lens.longitude_min < -3.14 and lens.longitude_max > 3.14
assert lens.latitude_min < -1.57 and lens.latitude_max > 1.57
for key in opts.cameras:
    view = PLATES[key]
    src = s.objects[view["camera"]]
    assert src.type == "CAMERA" and src.data.type == "PERSP"
    assert src.data.shift_x == src.data.shift_y == 0
    if view["light"] == "seasons":
        assert s["year_span"][0] <= view["frame"] <= s["year_span"][1]
    # The render operation evaluates the time-dependent scene. A separate
    # viewport evaluation for a static observation point would duplicate it.
    loc, q = fixed_pose(src)
    s.frame_current = view["frame"]
    assert s.camera == cam
    apply(s, view["light"])
    cam.location = loc
    front = q @ Vector((0, 0, -1))
    assert (loc - cam.location).length < 1e-5
    info = {
        **view,
        "revision": s["revision"],
        "xyz": list(loc),
        "yaw": math.degrees(math.atan2(front.x, front.y)),
        "tilt": math.degrees(math.asin(front.z)),
        "forward": list(front),
        "right": list(q @ Vector((1, 0, 0))),
        "up": list(q @ Vector((0, 1, 0))),
        "lens_mm": src.data.lens,
        "sensor_mm": src.data.sensor_width,
        "width": opts.width,
        "samples": opts.samples,
        "exposure": s.view_settings.exposure,
    }
    with (opts.out / (key + ".json")).open("x", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("SPHERE", key, view["frame"], view["light"], flush=True)
    renderer.render(key)
