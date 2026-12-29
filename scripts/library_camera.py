"""One saved, art-directed camera, in a read-only instance of the full campus."""

import json
import sys
from math import dist
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as renderer
from library_views import STUDIES, VIEWS, size
from static_view import fixed_pose, single
from weather import apply

s = renderer.s
opts = renderer.args
assert opts.check and len(opts.cameras) == 1
key, sky = opts.cameras[0], opts.weather
assert (key, sky) in STUDIES
assert s["revision"] == Path(bpy.data.filepath).stem == "xiasha" + str(s["edition"])
assert s["edition"] >= 74 and s["still_frame"] == 215 and not s["sunflowers"]
assert s.cycles.device == "GPU" and opts.device == "OPTIX"
assert s.cycles.use_denoising and s.cycles.denoising_quality == "HIGH"
assert s.cycles.seed == 70070 and not s.render.use_sequencer
assert not (
    opts.frames or opts.indices or opts.calendar_frame or opts.locked or opts.flowering
)
assert s.render.compositor_device == "CPU" and s.render.compositor_precision == "FULL"
single(s)
# The fixed still launcher sets an initial 4096 px tile. Large 4:5 frames
# exceed the available VRAM while allocating the path state on this card.
# Let Cycles stream the native passes, then denoise the assembled frame.
if opts.width == 3840:
    s.cycles.use_auto_tile = True
    s.cycles.tile_size = 1536
assert s.cycles.use_auto_tile or opts.width <= s.cycles.tile_size
print("PHOTO TILE", s.cycles.tile_size, flush=True)
renderer.fixed_environment()
for cue in list(s.timeline_markers):
    s.timeline_markers.remove(cue)
s.frame_current = s["still_frame"]
src = s.objects[key]
assert src.get("library_view") and src.data.sensor_fit == "AUTO"
assert src.data.shift_x == src.data.shift_y == 0
position, rotation = fixed_pose(src)
forward = rotation @ Vector((0, 0, -1))
ref, target, lens, _ = VIEWS[key]
assert dist(position, ref) < 0.0001 and abs(src.data.lens - lens) < 0.0001
assert forward.dot((Vector(target) - position).normalized()) > 0.999999
assert (
    src.data.dof.use_dof
    and abs(src.data.dof.focus_distance - dist(ref, target)) < 0.0001
)
s.camera = src
apply(s, sky)
w, h = size(key, opts.width)
s.render.resolution_x, s.render.resolution_y = w, h
s.render.resolution_percentage = 100
s.render.use_border = False
s.render.image_settings.color_depth = "8"
record = {
    "revision": s["revision"],
    "camera": key,
    "sky": sky,
    "frame": s.frame_current,
    "width": w,
    "height": h,
    "samples": s.cycles.samples,
    "xyz": list(position),
    "orientation": list(rotation),
    "forward": list(forward),
    "sensor": src.data.sensor_width,
    "lens": src.data.lens,
    "aperture": src.data.dof.aperture_fstop,
    "focus": src.data.dof.focus_distance,
    "exposure": s.view_settings.exposure,
    "sun": s.objects["Sun"].data.energy,
}
with (opts.out / "pose.json").open("x") as f:
    json.dump(record, f, indent=2)
    f.write("\n")
print("READING", key, sky, w, h, s.cycles.samples, flush=True)
renderer.render("view")
