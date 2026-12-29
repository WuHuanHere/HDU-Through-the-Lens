"""Reopen the actual starting action. Units are metres, times are native 24 fps.

Probe evaluated skin at both shutter limits and the centre. The camera test
uses nearest surfaces at close range, not only the path of each actor root.
The longer check of all periods is on saved F-curves, plus key seam checks.
No NumPy object arrays, generation plug-ins or external animation callbacks.
"""

from collections import Counter
import json
from math import floor
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from campus_edit import LAUNCH, FIRST, LAST, edit
from race_actions import curve_channels
import track_course as oval

s = bpy.context.scene
v = s["revision"]
movie = next(r for r in edit() if r["source"] == 18)
shot_camera = s.objects[movie["name"]]
previous = [m for m in s.timeline_markers if m.camera and m.frame < movie["first"]]
incoming = max(previous, key=lambda m: m.frame).camera if previous else shot_camera
handle = {}
graph = bpy.context.evaluated_depsgraph_get()
athletes = {o["athlete"]: o for o in s.objects if o.get("athlete")}
hero = athletes["runner4"]
rig = hero.parent
(blocks,) = [o for o in s.objects if o.get("blocks")]
(cones,) = [o for o in s.objects if o.get("practice")]
assert len(athletes) == 16 and len(s.objects[s["starter_rig"]].pose.bones) == 70
assert rig == s.objects[s["starter_rig"]] and len(hero.data.vertices) > 20000
assert hero.modifiers[0].object == rig and hero.modifiers[0].use_deform_preserve_volume
assert not any(t.use_module for t in bpy.data.texts)
with np.load(root / "scratch" / (v.removesuffix("-explore") + ".npz"), allow_pickle=False) as src:
    data = json.loads(src["manifest"].tobytes())
    references = {int(k[len("contact") :]): src[k] for k in src.files if k.startswith("contact")}
    weights = src["rig_weights"]
    target = src["rig_matrices"]
    schedule = src["runner4time"][: len(target)]
    paths = {k: src[k + "path"] for k in athletes}
    joints = [n for n, _ in data["rig_joints"]]
    records = {a["code"]: a for a in data["runners"]}
    oval.validate(data["athletics"]["grounds"][0])

assert set(records) == set(athletes) and len(joints) == 23
assert {k for k in references} == {-19, 0, 3, 8, 12, 22, 48}
assert np.allclose(weights.sum(axis=1), 1, atol=0.0003)
assert {g.name for g in hero.vertex_groups} == {"DEF-" + n for n in joints}
assert np.allclose(target[:, :, :, 3][:, :, 3], 1)
assert np.max(abs(np.linalg.det(target[:, :, :3, :3]) - 1)) < 0.0002


def coords(seq):
    arr = np.empty((len(seq), 3), dtype="f")
    seq.foreach_get("co", arr.ravel())
    return arr


def subset(*parts):
    return np.flatnonzero(weights[:, [joints.index(k) for k in parts]].sum(axis=1) > 0.72)


def carrier(o):
    return rig if o == hero else o


def at(o):
    return sorted(
        [c for c in curve_channels(o) if c.data_path == "location"], key=lambda c: c.array_index
    )


def world(o):
    p = coords(o.data.vertices)
    a = np.asarray(o.matrix_world)
    return p @ a[:3, :3].T + a[:3, 3]


s.frame_set(LAUNCH)
timesteps = np.arange(FIRST, LAST + 1)
offsets = (-s.render.motion_blur_shutter * 0.5, 0.0, s.render.motion_blur_shutter * 0.5)
times = (timesteps[:, None] + offsets).ravel()
tracks = {}
loops = {}
track_error = {}
for name, o in athletes.items():
    assert o.visible_get() and not o.hide_render and len(o.data.vertices) >= 14000
    assert o.data.uv_layers and all(m.name.startswith("Campus · ") for m in o.data.materials)
    assert any("Iris" in m.name for m in o.data.materials)
    assert any("shoes" in m.name for m in o.data.materials)
    a = carrier(o)
    cx, cy = at(a)
    qa = next(c for c in curve_channels(a) if c.data_path == "rotation_euler")
    ref = paths[name]
    sampled = np.array([[c.evaluate(t) for c in (cx, cy, qa)] for t in times])
    reference = np.column_stack([np.interp(times, ref[:, 0], ref[:, k]) for k in range(1, 4)])
    max_error = float(np.max(abs(reference - sampled)))
    assert max_error < 0.0004, (name, max_error)
    assert np.abs(np.diff(sampled[:, 2])).max() < 0.01
    track_error[name] = round(max_error, 7)
    tracks[name] = sampled[:, :2]
    if o != hero:
        keys = o.data.shape_keys
        assert not keys.use_relative
        seq = keys.key_blocks
        loop = len(seq) - (13 if records[name]["mode"] != "lap" else 17)
        gap = float(np.max(abs(coords(seq[loop].data) - coords(seq[-1].data))))
        assert gap < 0.0001, (name, gap)
        (c,) = curve_channels(keys)
        t = np.array([k.co[:] for k in c.keyframe_points])
        jumps = np.flatnonzero(np.diff(t[:, 1]) < 0)
        # No smear through the entire cycle at rollover.
        assert len(jumps) > 0 and np.max(np.diff(t[:, 0])[jumps]) < 0.021, (name, len(jumps))
        assert all(c.keyframe_points[int(i)].interpolation == "CONSTANT" for i in jumps)
        loops[name] = [len(jumps), round(gap, 7)]

closest = (1e6, "", "", 0)
for i, (name, pts) in enumerate(tracks.items()):
    for other in list(tracks)[:i]:
        d = np.linalg.norm(pts - tracks[other], axis=1)
        k = int(np.argmin(d))
        closest = min(closest, (float(d[k]), name, other, float(times[k])))
assert closest[0] > 0.94, closest
modes = Counter(a["mode"] for a in records.values())
assert modes == {"sprint": 4, "lap": 6, "exercise": 6}
# Check all four sets of two footrests against the shoes and the real oval.
hardware = world(blocks.evaluated_get(graph))
assert len(hardware) > 400 and -0.001 < float(hardware[:, 2].min() - oval.GRADE) < 0.001
markers = world(cones.evaluated_get(graph))
assert len(markers) > 300 and np.isfinite(markers).all()
pads = {}
for k, rec in records.items():
    if rec["mode"] != "sprint":
        continue
    x, y, a = oval.oval(rec["lane"], oval.ORIGIN)
    local = hardware - [x, y, oval.GRADE]
    local = local[np.abs(local[:, 0]) < 0.49]
    assert len(local) > 100 and -0.998 < local[:, 1].min() < -0.7 and local[:, 1].max() < 0.08
    assert 0.1 < local[:, 2].max() < 0.245
    assert abs(float(carrier(athletes[k]).location.z) - oval.GRADE) < 0.0002
    pads[k] = np.round(np.ptp(local, axis=0), 5).tolist()
print("ACTORS", modes, "nearest roots", closest, "gear", pads, flush=True)
hands = [subset(*(n + "." + side for n in ("palm", "tips", "fingers", "thumb"))) for side in "LR"]
feet = [subset("shoe." + side) for side in "LR"]
shoulders = subset("rib", "arm.L", "arm.R")
assert min(len(g) for g in [*hands, *feet, shoulders]) > 60
errors = {}
contact = []
min_z = (1e6, 0)
min_camera = (1e6, "", 0)
min_shoulder = (1e6, 0)
min_to_gear = (1e6, 0)
world_error = 0.0
positions = {int(t): int(idx) for t, idx in schedule if t == int(t)}
assert set(range(LAUNCH - 27, LAUNCH + 61)) <= set(positions)
shots_checked = 0
samples = 0
nearby = 0
for f in range(movie["first"], movie["last"] + 1):
    for j, dt in enumerate(offsets):
        time = f + dt
        s.frame_set(floor(time), subframe=time - floor(time))
        # At the opening shutter sample Blender's integer timeline marker
        # still points to the outgoing shot. The incoming film camera has a
        # physical one-frame handle. Evaluate that object at all 720 times.
        before_cut = time < movie["first"]
        assert s.camera == (incoming if before_cut else shot_camera), (
            time,
            s.camera.name,
        )
        eye = shot_camera.evaluated_get(graph).matrix_world.translation
        if f == movie["first"]:
            handle[str(j)] = dict(
                frame=float(s.frame_current_final),
                marker=s.camera.name,
                camera=shot_camera.name,
                eye_m=list(eye),
            )
            assert np.linalg.norm(np.asarray(eye) - movie["entry"]) < 0.32
        samples += 1
        h = hero.evaluated_get(graph)
        p = coords(h.data.vertices)
        assert np.isfinite(p).all()
        row = (f - FIRST) * len(offsets) + j
        base = np.array(h.matrix_world.translation)
        world_error = max(world_error, np.linalg.norm(base[:2] - tracks["runner4"][row]))
        min_z = min(min_z, (float(p[:, 2].min()), float(time)))
        if j == 1:
            q = f - LAUNCH
            if q in references:
                err = float(np.linalg.norm(p - references[q], axis=1).max())
                errors[str(q)] = round(err, 7)
                assert err < 0.003, (q, err)
            if f in positions:
                index = positions[f]
                r = rig.evaluated_get(graph)
                for bone, ref in zip(joints, target[index]):
                    ctrl = r.pose.bones["DEF-" + bone]
                    mat = np.array(ctrl.matrix @ ctrl.bone.matrix_local.inverted())
                    assert np.max(abs(mat - ref)) < 0.0003, (f, bone, np.max(abs(mat - ref)))
                    shots_checked += 1
            if -27 <= q <= 48:
                z = [float(p[g, 2].min()) for g in (*hands, *feet)]
                contact.append([q, *[round(t, 6) for t in z]])
                if q <= 0:
                    assert max(abs(x) for x in z) < 0.003, (q, z)
                if 4 <= q <= 7:
                    assert abs(z[2]) < 0.004 and z[3] > 0.007, (q, z)
                if q == 8:
                    assert min(z) > 0.009, (q, z)
                if q == 9:
                    assert abs(z[3]) < 0.004, (q, z)
                assert max(z[:2]) < 1.95
        if -1.0 < time - LAUNCH < 19:
            matrix = blocks.evaluated_get(graph).matrix_world
            prox = matrix.inverted() @ eye
            near = BVHTree.FromObject(blocks, graph).find_nearest(prox)
            min_to_gear = min(min_to_gear, (float(near[-1]), float(time)))
        for code, o in athletes.items():
            if np.linalg.norm(tracks[code][row] - eye.xy) > 4.0:
                continue
            surf = o.evaluated_get(graph)
            transform = surf.matrix_world
            local = transform.inverted() @ eye
            nearest = BVHTree.FromObject(o, graph).find_nearest(local)
            nearby += 1
            min_camera = min(min_camera, (float(nearest[-1]), code, float(time)))
            if code == "runner4":
                distance = np.linalg.norm(p[shoulders] - np.array(local), axis=1)
                min_shoulder = min(min_shoulder, (float(distance.min()), float(time)))
        if f % 32 == 0 and j == 1:
            print("SHUTTER", f, min_camera, min_shoulder, min_z, flush=True)
assert len(errors) == 7 and shots_checked == len(positions) * len(joints)
assert world_error < 0.0005, world_error
assert min_z[0] > -0.001, min_z
assert min_to_gear[0] > 0.32 and min_camera[0] > 0.18 and min_shoulder[0] < 1.4, (
    min_camera,
    min_shoulder,
    min_to_gear,
)
report = dict(
    revision=v,
    scene=s.name,
    flight=movie["name"],
    launch=LAUNCH,
    mode_counts=modes,
    frames=movie["last"] - movie["first"] + 1,
    shutter_offsets=offsets,
    opening_shutter=handle,
    mesh_samples=samples,
    closest_mesh_samples=nearby,
    bones=len(rig.pose.bones),
    controls=len(joints),
    hero_vertices=len(hero.data.vertices),
    matrices=shots_checked,
    checkpoints_max_error_m=errors,
    hero_floor_m=min_z,
    min_camera_m=min_camera,
    min_shoulder_m=min_shoulder,
    min_blocks_m=min_to_gear,
    hero_track_max_error_m=round(float(world_error), 7),
    closest_athlete_roots_m=closest,
    inspected_root_times=len(times),
    root_path_max_error=track_error,
    contacted_sole_hand_m=contact,
    contact_columns=["launch_offset", "L palm", "R palm", "L sole", "R sole"],
    shape_action_wraps_and_seam_max_m=loops,
    blocks_bounds_m=pads,
    limits="Actual 3 shutter samples per frame in D17. Closest surface computed for roots within 4 metres. Relative floor uses the lane grade, without embedded spikes. Root separation alone does not rule out self intersection or garment clipping.",
)
(root / "data/metadata" / (v + "-race.json")).write_text(
    json.dumps(report, indent=2, ensure_ascii=False) + "\n"
)
print(
    "START",
    v,
    min_camera,
    min_shoulder,
    min_z,
    "samples",
    samples,
    "matrices",
    shots_checked,
    flush=True,
)
