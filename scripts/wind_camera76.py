"""Dedicated Blender worker for the four wind camera strips.

Use the already-saved camera curves, override only the in-memory markers
and run the common renderer. Do not write back to the source project.
"""

import argparse
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bpy
from wind_edit76 import FRESH, SCENE, timeline
from wind_stage76 import REPORT, open_stage, orientation, sha


def worker():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--samples", type=int, required=True)
    parser.add_argument("--device", choices=["OPTIX"], required=True)
    parser.add_argument("--denoise-device", choices=["GPU", "CPU"], required=True)
    parser.add_argument("--tile-size", type=int, required=True)
    parser.add_argument("--indices", nargs="+", required=True, type=int)
    a = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    assert a.out.is_dir() and not list(a.out.glob("*.png"))
    assert (a.width, a.samples) in ((640, 6), (1920, 72))
    assert a.indices == sorted(set(a.indices)) and a.tile_size == 4096
    s = open_stage()
    proof = json.loads(REPORT.read_bytes())
    assert not proof["issues"] and sha(SCENE) == proof["scene_sha256"]
    assert not s.cycles.use_animated_seed and not s.render.use_sequencer
    assert (
        s.render.compositor_device == "CPU" and s.render.compositor_precision == "FULL"
    )
    takes = [t for t in timeline() if t.number in FRESH]
    by_frame = {i: t for t in takes for i in range(t.first, t.last + 1)}
    assert len(by_frame) == 486 and all(i in by_frame for i in a.indices)
    for marker in list(s.timeline_markers):
        if marker.camera:
            s.timeline_markers.remove(marker)
    for t in takes:
        s.timeline_markers.new(t.camera, frame=t.first).camera = s.objects[t.camera]
    s.render.image_settings.color_depth = "8"
    finished = []

    def check(stage, *unused):
        i = stage.frame_current
        take = by_frame[i]
        cam = stage.camera
        assert (
            stage == s
            and cam == s.objects[take.camera]
            and cam["wind_take"] == take.number
        )
        assert cam["weather"] == "sun" and take.first <= i <= take.last
        p, axis, focus, _ = orientation(take, i)
        assert (cam.matrix_world.translation - p).length < 0.0001
        assert abs(cam.matrix_world.to_quaternion().dot(axis)) > 0.999999
        assert abs(cam.data.dof.focus_distance - focus) < 0.0001
        assert (
            abs(stage.render.motion_blur_shutter - 0.44) < 1e-6
            and stage.render.use_motion_blur
        )
        assert stage.cycles.device == "GPU" and stage.cycles.samples == a.samples
        assert stage.cycles.denoising_use_gpu == (a.denoise_device == "GPU")
        assert (
            stage.render.resolution_x == a.width
            and stage.render.resolution_percentage == 100
        )
        assert stage.render.use_compositing and not stage.render.use_stamp
        assert abs(stage.objects["Sun"].data.energy - 5.9) < 1e-4
        assert stage.objects["Rain"].hide_render
        print("WIND TAKE", i, cam.name, a.width, a.samples, flush=True)
        finished.append(i)

    bpy.app.handlers.render_pre.append(check)
    runpy.run_path(str(ROOT / "scripts/render.py"), run_name="__main__")
    assert finished == a.indices
    assert all((a.out / f"{i}.png").is_file() for i in a.indices)
    print("WIND COMPLETE", len(finished), proof["scene_sha256"], flush=True)


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT and bpy.app.background
    worker()
