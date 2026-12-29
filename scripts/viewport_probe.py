"""Optional throwaway Blender UI test. Capture the three native views around F09.

Run only in an isolated Blender process via viewport_probe.sh. Closes that
process after capture. No preferences or scene changes go to disk.
"""

import sys
from pathlib import Path

import bpy
import gpu

assert "--" in sys.argv and sys.argv[-2] == "--"
directory = Path(sys.argv[-1])
s = bpy.context.scene
revision = s["revision"]
assert revision.endswith("-explore") and s["feature_start"] == 48001
bpy.context.preferences.view.show_splash = False
print(
    "HEADLESS-RR",
    bpy.app.version_string,
    gpu.platform.renderer_get(),
    gpu.platform.backend_type_get(),
    revision,
    flush=True,
)
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
assert prefs.has_dlss_gpu_devices()
original = (s.cycles.samples, s.cycles.denoiser, s.render.resolution_x, s.render.resolution_y)
assert bpy.ops.hdu.view_quality() == {"FINISHED"}
assert s.cycles.preview_denoiser == "DLSS" and s.cycles.use_preview_denoising
s.cycles.preview_samples = 24
s.cycles.preview_denoising_start_sample = 1
s.frame_set(48655)
win = bpy.context.window
area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
region = next(r for r in area.regions if r.type == "WINDOW")
sp = area.spaces.active
sp.overlay.show_overlays = False
sp.show_gizmo = False
sp.show_region_toolbar = False
sp.show_region_ui = False
sp.region_3d.view_perspective = "CAMERA"
sp.region_3d.view_camera_zoom = 26
sp.shading.use_scene_world_render = True
sp.shading.use_scene_lights_render = True
sp.shading.type = "RENDERED"
print(
    "ENABLED",
    s.cycles.device,
    s.cycles.preview_denoiser,
    s.cycles.preview_denoising_upscale_quality,
    flush=True,
)


def capture():
    with bpy.context.temp_override(window=win, area=area, region=region):
        frame = s.frame_current
        assert s.camera.name == "F09 Sill"
        assert original == (
            s.cycles.samples,
            s.cycles.denoiser,
            s.render.resolution_x,
            s.render.resolution_y,
        )
        print("VIEW", frame - 48654, region.width, region.height, frame, flush=True)
        path = directory / f"rr-{revision}-{frame}-{frame - 48654}.png"
        assert not path.exists()
        assert bpy.ops.screen.screenshot_area(filepath=str(path)) == {"FINISHED"}
        if frame < 48657:
            s.frame_set(frame + 1)
            area.tag_redraw()
            return 38.0
    print("RR-DONE", flush=True)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(capture, first_interval=73.0)
