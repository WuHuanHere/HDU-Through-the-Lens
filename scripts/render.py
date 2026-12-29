"""Reload a blend, enable the best Cycles device, render named cameras or a frame sequence."""

import argparse
import sys
import time
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
p = argparse.ArgumentParser()
p.add_argument("--cameras", nargs="*")
p.add_argument("--frames", nargs=2, type=int)
p.add_argument("--indices", nargs="+", type=int)
p.add_argument("--samples", type=int, default=8)
p.add_argument("--width", type=int, default=960)
p.add_argument("--tile-size", type=int, default=None)
p.add_argument("--out", type=Path, required=True)
p.add_argument("--weather")
p.add_argument("--calendar-frame",type=int,
    help="Still cameras only. Use the seasonal sun, snow and foliage at this frame.")
p.add_argument(
    "--flowering",
    action="store_true",
    help="Global optional flower bed planting, use a separate output directory",
)
p.add_argument("--check", action="store_true")
p.add_argument("--device", default="AUTO")
p.add_argument("--denoise-device", choices=("AUTO", "CPU", "GPU"), default="AUTO",
    help="Independent OIDN device. Auto uses the CPU at 3000 px and above.")
p.add_argument("--locked", help="Require an unmodified saved flight and a named render backend")
args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
s = bpy.context.scene
if args.calendar_frame is not None:
    assert not (args.weather or args.frames or args.indices or args.flowering)
    assert s["year_span"][0]<=args.calendar_frame<=s["year_span"][1]
    args.weather="seasons"
if args.flowering:
    from navigate import select_beds

    assert not args.frames and not args.indices and not args.weather
    select_beds(s, True)
    bpy.context.view_layer.update()
prefs = bpy.context.preferences.addons["cycles"].preferences
s.cycles.device = "CPU"
for kind in ["OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"] if args.device == "AUTO" else [args.device]:
    try:
        prefs.compute_device_type = kind
        prefs.refresh_devices()
    except TypeError:
        continue
    if any(d.type == kind for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == kind
        s.cycles.device = "GPU"
        print("DEVICE", kind, [d.name for d in prefs.devices if d.use], flush=True)
        break
if args.denoise_device == "GPU" and s.cycles.device != "GPU":
    raise RuntimeError("GPU denoising requested without a Cycles GPU")
s.cycles.denoising_use_gpu = s.cycles.device == "GPU" and (
    args.denoise_device == "GPU" or (args.denoise_device == "AUTO" and args.width < 3000)
)
print("DENOISE", "GPU" if s.cycles.denoising_use_gpu else "CPU", flush=True)
imgs = [i for i in bpy.data.images if i.source == "FILE"]
if args.locked:
    assert s["revision"] == args.locked and Path(bpy.data.filepath).stem == args.locked
    assert args.frames and not (args.indices or args.weather or args.cameras or args.flowering)
    assert s["flight_start"] <= args.frames[0] <= args.frames[1] <= s["flight_end"]
    assert s.frame_current == s.frame_start == s["flight_start"]
    assert s.frame_end == s["flight_end"] and not s["sunflowers"]
    assert s.render.fps == 24 and s.render.fps_base == 1 and not s.render.use_sequencer
    assert s.render.use_motion_blur and abs(s.render.motion_blur_shutter - 0.44) < 1e-6
    assert s.render.motion_blur_position == "CENTER" and s.render.resolution_percentage == 100
    assert s.render.engine == "CYCLES" and args.device != "AUTO"
    if args.device != "CPU":
        assert s.cycles.device == "GPU", args.device + " device is unavailable"
    assert s.cycles.samples == 96 and s.cycles.seed == 70070
    assert s.cycles.sampling_pattern == "BLUE_NOISE" and not s.cycles.use_animated_seed
    assert s.cycles.use_denoising and not s.cycles.use_adaptive_sampling
    assert s.cycles.denoiser == "OPENIMAGEDENOISE"
    assert s.cycles.denoising_input_passes == "RGB_ALBEDO_NORMAL"
    assert s.cycles.denoising_prefilter == "ACCURATE" and s.cycles.denoising_quality == "HIGH"
    from campus_edit import edit

    sheet = {f: t for t in edit() for f in range(t["first"], t["last"] + 1)}
    print("LOCKED", args.locked, args.frames, args.width, args.samples, flush=True)
assert all(i.packed_file for i in imgs)
assert all(f.packed_file or f.filepath == "<builtin>" for f in bpy.data.fonts)
cams = {o.name: o for o in s.objects if o.type == "CAMERA"}
print(
    "PROJECT",
    s.name,
    s.get("revision", Path(bpy.data.filepath).stem),
    len(s.objects),
    "objects",
    len(imgs),
    "images",
    len(cams) if args.locked else list(cams),
    flush=True,
)
args.out.mkdir(exist_ok=True, parents=True)
s.render.resolution_x = args.width
s.render.resolution_y = round(args.width * 9 / 16)
if args.tile_size is not None:
    assert 8 <= args.tile_size <= 8192
    s.cycles.tile_size = args.tile_size
    print("TILE", s.cycles.tile_size, flush=True)
s.cycles.samples = args.samples
s.render.use_persistent_data = True
s.cycles.use_animated_seed = False
s.render.image_settings.compression = 18
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
if args.locked:
    s.render.image_settings.color_depth = "8"


def render(stem):
    start = time.perf_counter()
    file = (args.out / (stem + ".png")).resolve()
    if args.locked and file.exists():
        raise FileExistsError(file)
    if file.is_file() and file.read_bytes().endswith(b"IEND\xaeB\x60\x82"):
        return
    work = file.with_suffix(".writing.png") if args.locked else file
    s.render.filepath = str(work)
    status = bpy.ops.render.render(write_still=True)
    if status != {"FINISHED"}:
        raise RuntimeError(("render cancelled", stem, status))
    if args.locked:
        work.replace(file)
    print("RENDER", file, round(time.perf_counter() - start, 2), flush=True)


def fixed_environment():
    # Disable re-evaluation of unchanged material graphs inside a cut in RAM only.
    for block in [
        s,
        s.world.node_tree,
        *bpy.data.lights,
        s.objects.get("Sun"),
        s.objects.get("Rain"),
        *bpy.data.node_groups,
        *(m.node_tree for m in bpy.data.materials),
    ]:
        if block and block.animation_data and block.name != "Rain" and not block.get("climate"):
            block.animation_data_clear()
    drops = s.objects.get("Rain")
    if drops and drops.animation_data:
        action = drops.animation_data.action
        for curve in action.layers[0].strips[0].channelbag(drops.animation_data.action_slot).fcurves:
            if curve.data_path in ["hide_viewport", "hide_render"]:
                curve.mute = True
    for m in bpy.data.materials:
        if m.name not in ("lamp", "lit", "luminaire"):
            m.cycles.emission_sampling = "NONE"


if not args.check:
    dynamic = "Sun" in s.objects
    if dynamic:
        fixed_environment()
        from weather import apply, presets
    if args.frames or args.indices:
        old = None
        for j in args.indices or range(args.frames[0], args.frames[1] + 1):
            s.frame_set(j)
            if args.locked:
                assert dynamic and s.camera.name == sheet[j]["name"]
                assert s.camera["weather"] == sheet[j]["weather"]
            if dynamic:
                weather = args.weather or (
                    list(presets)[j - 1001] if 1001 <= j <= 1008 else s.camera.get("weather", "sun")
                )
                if weather != old or weather == "seasons":
                    apply(s, weather)
                    old = weather
                if weather == "rain" and s.objects["Rain"].constraints[0].target != s.camera:
                    s.objects["Rain"].constraints[0].target = s.camera
            render(f"{j:05d}")
    else:
        for marker in list(s.timeline_markers):
            s.timeline_markers.remove(marker)
        if args.calendar_frame is not None:
            s.frame_set(args.calendar_frame)
        elif s.get("still_frame"):
            s.frame_set(s["still_frame"])
        if dynamic:
            apply(s, args.weather or "sun")
        for n in args.cameras or cams:
            s.camera = cams[n]
            s.render.resolution_x, s.render.resolution_y = tuple(
                cams[n].get("photo_size", [args.width, round(args.width * 9 / 16)])
            )
            if dynamic and args.weather == "rain":
                s.objects["Rain"].constraints[0].target = s.camera
            render(n)
