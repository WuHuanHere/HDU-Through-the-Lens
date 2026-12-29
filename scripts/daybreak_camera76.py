"""Verify the camera sampled by Cycles, not an inactive viewport.

Use Blender's native -f with one camera per process. A separate evaluation
of the viewport via frame_set() or a Python operator duplicates the 65k
object dependency graph. Retain the actual animation and shutter samples.
The camera markers in the original campus file remain untouched.
"""

import argparse
import json
import runpy
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bpy
from daybreak_assets76 import FLIGHT
from daybreak_audit76 import read_camera
from daybreak_edit76 import OPTICS, SCENE, pickups
from daybreak_stage76 import open_stage, orientation, sha
from weather import apply
from wind_audit76 import attitude, check_light, vector


def shoot():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--samples", type=int, required=True)
    parser.add_argument("--device", choices=["OPTIX"], required=True)
    parser.add_argument("--denoise-device", choices=["GPU", "CPU"], required=True)
    parser.add_argument("--tile-size", type=int, required=True)
    parser.add_argument("--indices", type=int, nargs="+", required=True)
    a = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    assert a.out.is_dir() and not list(a.out.glob("*.png"))
    assert (a.width, a.samples) in ((960, 16), (1920, 72), (3840, 72))
    assert a.indices == sorted(set(a.indices)) and a.tile_size == 4096
    proof = json.loads(FLIGHT.read_bytes())
    assert not proof["issues"] and sha(SCENE) == proof["scene_sha256"]
    ref = Path("data/metadata/xiasha76-flight.json")
    assert sha(ref) == proof["flight_reference_sha256"]
    swatches = json.loads(ref.read_bytes())["swatches"]
    s = open_stage()
    frames = {f: t for t in pickups() for f in range(t.first, t.last + 1)}
    assert (
        len(frames) == sum(t.size for t in pickups())
        and set(a.indices) <= frames.keys()
    )
    assert "--disable-depsgraph-on-file-load" in sys.argv
    assert sys.argv[sys.argv.index("-f") + 1] == ",".join(map(str, a.indices))
    t = frames[a.indices[0]]
    assert all(frames[i] == t for i in a.indices)
    assert t.light in {"dawn", "sun", "dapple", "night"}
    original, loc, rot, dof = read_camera(s, t)
    # The negative shutter sample on the first frame is before its marker.
    # Keep the same camera active for the entire exposure and both handles.
    for marker in list(s.timeline_markers):
        if marker.camera:
            s.timeline_markers.remove(marker)
    sys.argv.append("--check")
    setup = runpy.run_path(str(ROOT / "scripts/render.py"), run_name="__main__")
    setup["fixed_environment"]()
    s.frame_current = a.indices[0]
    s.camera = original
    s.render.image_settings.color_depth = "8"
    s.render.filepath = str(a.out / "#####")
    s.render.use_file_extension = True
    s.render.use_overwrite = True
    apply(s, t.light)
    finished = []
    samples = set()
    started = {}

    def validate(stage, *unused):
        i = stage.frame_current
        assert i == a.indices[len(finished)] and i not in started
        cam = stage.camera
        assert s == stage and cam == original and cam["daybreak"] == t.key
        assert cam["weather"] == t.light
        check_light(stage, swatches, i, t.light)
        assert cam.data.dof.use_dof and abs(cam.data.lens - OPTICS[t.key][0]) < 1e-4
        assert abs(cam.data.dof.aperture_fstop - OPTICS[t.key][1]) < 1e-4
        assert (
            stage.render.use_motion_blur
            and abs(stage.render.motion_blur_shutter - 0.44) < 1e-6
            and stage.render.motion_blur_position == "CENTER"
        )
        assert stage.cycles.device == "GPU" and stage.cycles.samples == a.samples
        assert not stage.cycles.use_animated_seed and stage.cycles.seed == 70070
        assert stage.cycles.sampling_pattern == "BLUE_NOISE"
        assert stage.cycles.use_denoising and not stage.cycles.use_adaptive_sampling
        assert stage.cycles.denoiser == "OPENIMAGEDENOISE"
        assert stage.cycles.denoising_input_passes == "RGB_ALBEDO_NORMAL"
        assert stage.cycles.denoising_prefilter == "ACCURATE"
        assert stage.cycles.denoising_quality == "HIGH"
        assert stage.cycles.denoising_use_gpu == (a.denoise_device == "GPU")
        assert (
            stage.render.resolution_x == a.width
            and stage.render.resolution_percentage == 100
        )
        assert (
            stage.render.use_compositing
            and not stage.render.use_sequencer
            and not stage.render.use_stamp
        )
        assert (
            stage.render.compositor_device == "CPU"
            and stage.render.compositor_precision == "FULL"
        )
        print("DAYBREAK TAKE", i, cam.name, a.width, a.samples, t.light, flush=True)
        samples.clear()
        started[i] = time.monotonic()

    def exposure(stage, graph):
        if graph.mode != "RENDER":
            return
        i = a.indices[len(finished)]
        assert i in started and stage == s
        evaluated = graph.scene_eval
        stamp = evaluated.frame_current + evaluated.frame_subframe
        delta = stamp - i
        # These stage numbers have float32 subframe precision of 1/256.
        assert min(abs(delta - x) for x in (-0.22, 0, 0.22)) < 0.002
        cam = original.evaluated_get(graph)
        assert cam == evaluated.camera and cam.is_evaluated
        if delta:
            p, r, d = vector(loc, stamp), attitude(rot, stamp), dof.evaluate(stamp)
        else:
            p, r, d, _ = orientation(t, i)
        assert (cam.matrix_world.translation - p).length < 0.0001
        assert abs(cam.matrix_world.to_quaternion().dot(r)) > 0.999999
        assert abs(cam.data.dof.focus_distance - d) < 0.0001
        samples.add(round(delta, 2))

    def written(stage, *unused):
        i = stage.frame_current
        assert i == a.indices[len(finished)] and i in started
        assert samples == {-0.22, 0.0, 0.22}, (i, samples)
        dst = a.out / f"{i}.png"
        assert dst.is_file()
        print("DAYBREAK SHUTTER", i, "-0.22 0 +0.22", flush=True)
        print("RENDER", dst, round(time.monotonic() - started[i], 3), flush=True)
        finished.append(i)
        if finished == a.indices:
            print("DAYBREAK COMPLETE", len(finished), proof["scene_sha256"], flush=True)

    bpy.app.handlers.render_pre.append(validate)
    bpy.app.handlers.frame_change_post.append(exposure)
    bpy.app.handlers.depsgraph_update_post.append(exposure)
    bpy.app.handlers.render_write.append(written)


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT and bpy.app.background
    shoot()
