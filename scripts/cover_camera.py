"""Photograph one of the four saved still cameras without a viewport copy."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as renderer
from seasons import YEAR
from static_view import fixed_pose, single
from weather import apply

s, opts = renderer.s, renderer.args
assert opts.check and len(opts.cameras) == 1 and s["edition"] >= 74
assert s["revision"] == Path(bpy.data.filepath).stem == "xiasha" + str(s["edition"])
assert not (
    opts.frames or opts.indices or opts.locked or opts.flowering or opts.calendar_frame
)
assert not s.render.use_sequencer and not s["sunflowers"]
assert opts.device == "OPTIX" and s.cycles.device == "GPU"
assert s.cycles.seed == 70070 and s.cycles.use_denoising
assert s.cycles.denoising_quality == "HIGH" and s.cycles.denoiser == "OPENIMAGEDENOISE"
assert s.render.compositor_device == "CPU" and s.render.compositor_precision == "FULL"
assert s.render.engine == "CYCLES" and opts.width == 3840 and opts.samples == 128
single(s)
renderer.fixed_environment()
for marker in list(s.timeline_markers):
    s.timeline_markers.remove(marker)
key = opts.cameras[0]
winter = opts.weather == "seasons"
assert opts.weather in {"seasons", "blue"}
assert (
    (key in {"WinterGarden", "WinterLibrary"})
    if winter
    else (key in {"Ripples", "BellLight"})
)
s.frame_current = 57338 if winter else s["still_frame"]
if winter:
    assert s["year_span"][0] <= s.frame_current <= s["year_span"][1]
s.camera = src = s.objects[key]
pos, orientation = fixed_pose(src)
apply(s, opts.weather)
s.cycles.use_auto_tile = True
s.cycles.tile_size = 1536
s.render.resolution_percentage = 100
s.render.use_border = False
s.render.image_settings.color_depth = "8"
assert src.data.shift_x == src.data.shift_y == 0
record = {
    "revision": s["revision"],
    "camera": key,
    "sky": opts.weather,
    "frame": s.frame_current,
    "snow": bpy.data.node_groups[YEAR].nodes["Snow"].outputs[0].default_value,
    "width": s.render.resolution_x,
    "height": s.render.resolution_y,
    "tile_size": s.cycles.tile_size,
    "samples": s.cycles.samples,
    "xyz": list(pos),
    "forward": list(orientation @ Vector((0, 0, -1))),
    "up": list(orientation @ Vector((0, 1, 0))),
    "lens": src.data.lens,
    "sensor": src.data.sensor_width,
    "exposure": s.view_settings.exposure,
    "sun": s.objects["Sun"].data.energy,
}
with (opts.out / "pose.json").open("x") as f:
    json.dump(record, f, indent=2)
    f.write("\n")
print("COVER", key, opts.weather, s.frame_current, s.cycles.tile_size, flush=True)
renderer.render("view")
