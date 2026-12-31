"""Photograph one H15 or W16 frame using the original Daybreak B scene.

Do not evaluate the viewport in addition to the render graph. Check the
actual camera on both sides of the shutter, including the two shot handles.
"""

import json
import runpy
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import wind_edit76
import wind_stage76
from daybreak_assets76 import FLIGHT
from daybreak_audit76 import read_camera
from daybreak_edit76 import SCENE, timeline
from daybreak_stage76 import open_stage, orientation, sha
from weather import apply
from wind_audit76 import attitude, check_light, vector


def expose():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(args[args.index("--out") + 1])
    assert not list(folder.glob("*.png")) and folder.resolve(strict=True) == folder
    spec = json.loads((folder.parents[1] / "source.json").read_bytes())
    key = spec["take"]
    t = next(t for t in timeline() if t.key == key)
    assert key in ("H15", "W16") and t.camera == spec["camera"]
    assert (
        folder.parents[1] == ROOT / "renders" / f"xiasha76-daybreak-{key.lower()}-3840"
    )
    frame = int(sys.argv[sys.argv.index("-f") + 1])
    assert "--disable-depsgraph-on-file-load" in sys.argv and t.first <= frame <= t.last
    assert frame in spec["frames"] and args[-2:] == ["--indices", str(frame)]
    assert spec["proof"] == sha(FLIGHT) and spec["sha256"] == sha(SCENE)
    assert spec["scripts"]["daybreak_uhd_camera76"] == sha(Path(__file__))
    proof = json.loads(FLIGHT.read_bytes())
    ref = Path("data/metadata/xiasha76-flight.json")
    assert not proof["issues"] and proof["scene_sha256"] == spec["sha256"]
    assert sha(ref) == proof["flight_reference_sha256"]
    swatches = json.loads(ref.read_bytes())["swatches"]
    s = open_stage()
    camera, loc, rot, dof = read_camera(s, t)
    if key == "H15":
        expected = orientation(t, frame)
        assert camera["daybreak"] == key and t.light == "dapple"
    else:
        full = wind_edit76.timeline()[t.number - 1]
        assert (t.first, t.last, t.camera) == (full.first, full.last, full.camera)
        expected = wind_stage76.orientation(full, frame)
        assert camera["wind_take"] == 16 and t.light == "sun"
    # Campus markers belong to the 21-shot edit. Only this process has the
    # selected camera active for the full exposure. Never save this state.
    for m in list(s.timeline_markers):
        if m.camera:
            s.timeline_markers.remove(m)
    sys.argv.append("--check")
    setup = runpy.run_path(str(ROOT / "scripts/render.py"), run_name="__main__")
    setup["fixed_environment"]()
    s.frame_current = frame
    s.camera = camera
    s.render.image_settings.color_depth = "8"
    s.render.filepath = str(folder / "#####")
    s.render.use_file_extension = True
    s.render.use_overwrite = False
    apply(s, t.light)
    samples = set()
    start = []

    def validate(scene, *unused):
        assert not start and s == scene and scene.frame_current == frame
        assert scene.camera == camera and camera["weather"] == t.light
        check_light(scene, swatches, frame, t.light)
        r, c = scene.render, scene.cycles
        assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (
            3840,
            2160,
            100,
        )
        assert r.use_motion_blur and abs(r.motion_blur_shutter - 0.44) < 1e-6
        assert r.motion_blur_position == "CENTER"
        assert r.use_compositing and not r.use_sequencer and not r.use_stamp
        assert (r.compositor_device, r.compositor_precision) == ("CPU", "FULL")
        assert (c.device, c.samples, c.seed, c.tile_size) == ("GPU", 72, 70070, 2048)
        assert c.sampling_pattern == "BLUE_NOISE" and not c.use_animated_seed
        assert (
            not c.use_adaptive_sampling and c.use_denoising and not c.denoising_use_gpu
        )
        assert c.denoiser == "OPENIMAGEDENOISE" and c.denoising_quality == "HIGH"
        assert (
            c.denoising_prefilter == "ACCURATE"
            and c.denoising_input_passes == "RGB_ALBEDO_NORMAL"
        )
        print("UHD TAKE", frame, camera.name, 3840, c.samples, t.light, flush=True)
        start.append(time.monotonic())

    def check_pose(scene, graph):
        if graph.mode != "RENDER":
            return
        assert start and scene == s
        evaluated = graph.scene_eval
        f = evaluated.frame_current + evaluated.frame_subframe
        offset = f - frame
        assert min(abs(offset - x) for x in (-0.22, 0, 0.22)) < 0.002
        cam = camera.evaluated_get(graph)
        assert cam.is_evaluated and cam == evaluated.camera
        if offset:
            p, q, focus = vector(loc, f), attitude(rot, f), dof.evaluate(f)
        else:
            p, q, focus, _ = expected
        assert (cam.matrix_world.translation - p).length < 1e-4
        assert abs(cam.matrix_world.to_quaternion().dot(q)) > 0.999999
        assert abs(cam.data.dof.focus_distance - focus) < 1e-4
        samples.add(round(offset, 2))

    def written(scene, *unused):
        assert s == scene and s.frame_current == frame and len(start) == 1
        assert samples == {-0.22, 0.0, 0.22}, samples
        dst = folder / f"{frame}.png"
        assert dst.is_file() and not dst.is_symlink()
        print("UHD SHUTTER", frame, "-0.22 0 +0.22", flush=True)
        print("RENDER", dst, round(time.monotonic() - start[0], 3), flush=True)
        print("UHD COMPLETE", frame, spec["sha256"], flush=True)

    bpy.app.handlers.render_pre.append(validate)
    bpy.app.handlers.frame_change_post.append(check_pose)
    bpy.app.handlers.depsgraph_update_post.append(check_pose)
    bpy.app.handlers.render_write.append(written)


if __name__ == "__main__":
    assert __debug__ and bpy.app.background and Path.cwd() == ROOT
    expose()
