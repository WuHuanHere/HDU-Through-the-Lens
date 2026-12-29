"""Photograph a saved Wenyi camera once. No file save or per-view geometry edits."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))

import render as renderer
from phenology import CONTROLS
from seasons import YEAR
from static_view import fixed_pose, single
from vine_views import viewpoints
from weather import apply

s = renderer.s
opts = renderer.args
assert s["revision"] == Path(bpy.data.filepath).stem == "xiasha" + str(s["edition"])
assert s["edition"] >= 73 and s["wenyi_leaf_layers"]
assert s["still_frame"] == 215 and s.frame_current == 56001 and not s["sunflowers"]
assert opts.check and len(opts.cameras) == 1
assert not (
    opts.calendar_frame or opts.frames or opts.indices or opts.locked or opts.flowering
)
assert opts.width % 4 == 0 and opts.weather in ("cloud", "dapple", "bare")
assert s.cycles.device == "GPU" and opts.device == "OPTIX"
assert s.cycles.use_denoising and s.cycles.denoising_quality == "HIGH"
assert s.cycles.seed == 70070 and not s.render.use_sequencer
single(s)
renderer.fixed_environment()
for cue in list(s.timeline_markers):
    s.timeline_markers.remove(cue)
s.frame_current = s["still_frame"]
key = opts.cameras[0]
src = s.objects[key]
assert src["wenyi_view"] and src.data.sensor_fit == "AUTO"
assert src.data.shift_x == src.data.shift_y == 0
pos, q = fixed_pose(src)
forward = q @ Vector((0, 0, -1))
field = json.loads(s["wenyi_bays"])
_, ref, aim, lens, portrait = next(t for t in viewpoints(field) if t[0] == key)
assert (pos - Vector(ref)).length < 0.00016
assert forward.dot((Vector(aim) - pos).normalized()) > 0.999999
assert abs(src.data.lens - lens) < 0.00001
s.camera = src
sky = opts.weather
apply(s, "cloud" if sky == "bare" else sky)
clock = bpy.data.node_groups[YEAR]
if sky == "bare":
    # One common calendar and one set of lights for all six views. No
    # snow cover in the field views. Keep the same surface wetness as cloud.
    assert not clock.animation_data
    wet = bpy.data.materials["road"].node_tree.nodes["Wetness"].outputs[0].default_value
    for label, value in zip(CONTROLS, (1, 0, 1, 1, 0, wet), strict=True):
        clock.nodes[label].outputs[0].default_value = value
a, b = src["photo_size"]
assert (a, b) == ((1152, 1536) if portrait else (1536, 1152))
w, h = (v * opts.width // max(a, b) for v in (a, b))
s.render.resolution_x, s.render.resolution_y = w, h
s.render.resolution_percentage = 100
s.render.use_border = False
s.render.image_settings.color_depth = "8"
record = {
    "camera": key,
    "frame": s.frame_current,
    "sky": sky,
    "revision": s["revision"],
    "xyz": list(pos),
    "orientation": list(q),
    "forward": list(forward),
    "lens": src.data.lens,
    "sensor": src.data.sensor_width,
    "width": w,
    "height": h,
    "samples": opts.samples,
    "calendar": {k: clock.nodes[k].outputs[0].default_value for k in CONTROLS},
    "exposure": s.view_settings.exposure,
}
with (opts.out / "pose.json").open("x") as f:
    json.dump(record, f, indent=2)
    f.write("\n")
print("VINE", key, sky, w, h, opts.samples, flush=True)
renderer.render("view")
