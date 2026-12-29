"""Deterministic Cycles renderer for the edition 66 FPV cut.

Every frame is rendered from the immutable xiasha66-explore scene with a fixed
seed. This avoids the temporal grain and denoiser variation that caused the
previous cut to shimmer between frames.
"""
import argparse
import hashlib
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from feature66 import FPS, edit
from weather import apply

p = argparse.ArgumentParser()
p.add_argument("--indices", nargs="+", type=int)
p.add_argument("--frames", nargs=2, type=int)
p.add_argument("--cameras", nargs="*")
p.add_argument("--width", type=int, default=1152)
p.add_argument("--samples", type=int, default=32)
p.add_argument("--out", type=Path, required=True)
p.add_argument("--device", default="AUTO")
p.add_argument("--check", action="store_true")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
s = bpy.context.scene

# Prefer OptiX, then CUDA, with a CPU fallback that remains reproducible.
prefs = bpy.context.preferences.addons["cycles"].preferences
s.cycles.device = "CPU"
for kind in ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"] if a.device == "AUTO" else [a.device]:
    try:
        prefs.compute_device_type = kind
        prefs.refresh_devices()
    except (TypeError, RuntimeError):
        continue
    devices = [d for d in prefs.devices if d.type == kind]
    if devices:
        for d in prefs.devices:
            d.use = d.type == kind
        s.cycles.device = "GPU"
        print("DEVICE", kind, [d.name for d in devices], flush=True)
        break

s.render.resolution_x = a.width
s.render.resolution_y = round(a.width * 9 / 16)
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 18
s.render.use_persistent_data = True
s.render.use_motion_blur = True
s.render.motion_blur_shutter = 0.38
s.cycles.samples = a.samples
s.cycles.use_animated_seed = False
s.cycles.seed = 66066
s.cycles.use_denoising = True
s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = min(0.006, float(s.cycles.adaptive_threshold))

# Keep unchanged lighting graphs in memory, while leaving camera animation and
# the fixed seed untouched.
for owner in [s, s.world.node_tree, *bpy.data.lights, s.objects.get("Sun"), *bpy.data.node_groups]:
    if owner and getattr(owner, "animation_data", None):
        if owner.name not in {"Rain"} and owner is not s:
            owner.animation_data_clear()
for m in bpy.data.materials:
    if m.node_tree and m.name not in ("lamp", "lit", "luminaire"):
        node = m.node_tree.nodes.get("Wetness")
        if node:
            node.outputs[0].default_value = node.outputs[0].default_value

cams = {o.name: o for o in bpy.data.objects if o.type == "CAMERA" and o.get("feature66")}
shots = list(edit())
by_frame = []
for shot in shots:
    by_frame.append((shot["first"], shot["last"], shot["name"], shot["weather"]))

def camera_for(frame):
    item = max((row for row in by_frame if row[0] <= frame), default=None)
    if item is None or frame > item[1]:
        raise ValueError(f"frame outside feature66 edit: {frame}")
    cam = cams[item[2]]
    s.camera = cam
    return item[3]

def stable_weather(key):
    # The saved keyframes provide the shot look. Applying at a frame makes a
    # render started mid-shot independent of the previous process state.
    apply(s, key)
    if key == "sun" and s.objects.get("Sun"):
        s.objects["Sun"].data.energy = max(4.2, float(s.objects["Sun"].data.energy))
        s.objects["Sun"].data.angle = min(s.objects["Sun"].data.angle, 0.024)
        s.view_settings.look = "AgX - Medium High Contrast"
    s.render.use_motion_blur = True
    s.render.motion_blur_shutter = 0.38
    s.cycles.use_animated_seed = False
    s.cycles.seed = 66066

def complete_png(path):
    return path.is_file() and path.stat().st_size > 256 and path.read_bytes()[-8:] == b"IEND\xaeB`\x82"

def render_one(frame):
    weather = camera_for(frame)
    stable_weather(weather)
    path = (a.out / f"{frame:05d}.png").resolve()
    if complete_png(path):
        return path
    s.frame_set(frame)
    # Frame_set can select a marker camera. Restore the explicit shot camera.
    camera_for(frame)
    stable_weather(weather)
    s.render.filepath = str(path)
    started = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    if not complete_png(path):
        raise RuntimeError(f"incomplete render {path}")
    print("RENDER66", frame, round(time.perf_counter() - started, 2), path, flush=True)
    return path

if a.check:
    print("RENDER66 CHECK", s.render.use_motion_blur, s.render.motion_blur_shutter, s.cycles.seed, s.cycles.use_animated_seed)
    raise SystemExit(0)

a.out.mkdir(parents=True, exist_ok=True)
if a.indices:
    work = a.indices
elif a.frames:
    work = list(range(a.frames[0], a.frames[1] + 1))
else:
    work = [shot["first"] for shot in shots]
for frame in work:
    render_one(frame)
