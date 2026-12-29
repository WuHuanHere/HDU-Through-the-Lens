"""Hold a baked D13 camera pose while the campus passes through the year.

Run in a fresh background process. Change only the camera in memory, never
the saved file. Render-time evaluation of actors, weather, boughs, the pond,
animated light and the shutter remains active at the requested season.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import axis_edit
import render as renderer
from phenology import CONTROLS
from seasons import YEAR
from static_view import fixed_pose, single
from weather import apply


def read_key(owner, path, at, count):
    ad = owner.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    slots = {f.array_index: f for f in curves if f.data_path == path}
    assert set(slots) == set(range(count))
    assert all(any(p.co.x == at for p in f.keyframe_points) for f in slots.values())
    return [slots[i].evaluate(at) for i in range(count)]


def photograph():
    s, opts = renderer.s, renderer.args
    assert s["revision"] == Path(bpy.data.filepath).stem == "xiasha76"
    assert opts.check and len(opts.cameras) == 1 and opts.weather == "seasons"
    assert not (opts.frames or opts.indices or opts.calendar_frame or opts.locked)
    assert s.cycles.device == "GPU" and opts.device == "OPTIX"
    assert s.cycles.denoiser == "OPENIMAGEDENOISE" and s.cycles.use_denoising
    assert s.cycles.denoising_quality == "HIGH" and not s.cycles.denoising_use_gpu
    assert s.cycles.seed == 70070 and not s.cycles.use_adaptive_sampling
    assert s.render.engine == "CYCLES" and s.render.compositor_device == "CPU"
    assert s.render.compositor_precision == "FULL" and not s.render.use_sequencer
    assert s.render.use_motion_blur and abs(s.render.motion_blur_shutter - 0.44) < 1e-6
    assert (opts.width, opts.samples) in ((960, 6), (3840, 128))
    single(s)
    key = opts.cameras[0]
    at, when = map(int, key.split("-"))
    shot = list(axis_edit.edit())[12]
    assert all(shot["first"] <= f <= shot["last"] for f in (at, when))
    cam = s.objects[shot["name"]]
    assert cam.rotation_mode == "QUATERNION" and cam.data.users == 1
    eye = Vector(read_key(cam, "location", at, 3))
    rotation = Quaternion(read_key(cam, "rotation_quaternion", at, 4))
    (focus,) = read_key(cam.data, "dof.focus_distance", at, 1)
    p, q, roll = axis_edit.pose(shot, at)
    ray = Vector(q) - Vector(p)
    planned = ray.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), roll)
    assert (eye - Vector(p)).length < 0.0001 and abs(ray.length - focus) < 0.0001
    assert abs(rotation.dot(planned)) > 0.999999
    assert cam.data.lens == shot["lens"] and cam.data.dof.use_dof
    assert abs(cam.data.dof.aperture_fstop - shot["fstop"]) < 1e-5

    renderer.fixed_environment()
    for marker in list(s.timeline_markers):
        s.timeline_markers.remove(marker)
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.location, cam.rotation_quaternion = eye, rotation
    cam.data.dof.focus_distance = focus
    s.camera = cam
    s.frame_current = when
    apply(s, "seasons")
    xyz, rot = fixed_pose(cam)
    s.cycles.use_auto_tile = True
    s.cycles.tile_size = 1536
    s.render.resolution_percentage = 100
    s.render.use_border = False
    s.render.image_settings.color_depth = "8"
    record = {
        "revision": s["revision"],
        "source": cam.name,
        "pose_at": at,
        "season_at": s.frame_current,
        "eye": list(xyz),
        "quaternion": list(rot),
        "forward": list(rot @ Vector((0, 0, -1))),
        "up": list(rot @ Vector((0, 1, 0))),
        "sensor": cam.data.sensor_width,
        "lens": cam.data.lens,
        "fstop": cam.data.dof.aperture_fstop,
        "focus": cam.data.dof.focus_distance,
        "width": s.render.resolution_x,
        "height": s.render.resolution_y,
        "samples": s.cycles.samples,
        "tile_size": s.cycles.tile_size,
        "sun": s.objects["Sun"].data.energy,
        "exposure": s.view_settings.exposure,
        "calendar": {
            name: bpy.data.node_groups[YEAR].nodes[name].outputs[0].default_value
            for name in CONTROLS
        },
    }
    with (opts.out / "pose.json").open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    print("FIXED", at, when, s.cycles.tile_size, flush=True)
    renderer.render("view")


photograph()
