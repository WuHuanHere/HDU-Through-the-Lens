"""Exercise the *saved* editor's cut, camera transform and weather.

Check interpolated camera locations on every frame. Geometry near the lens
is tested against the visible mesh with its original instances. Walkers use
their evaluated motion, independent of the static geometry acceleration.
"""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from feature import FIRST, FPS, LAST, TOTAL, edit
from sightlines import LocalRays
from weather import presets

s = bpy.context.scene
revision = s["revision"]
assert s.render.fps == FPS and s.render.fps_base == 1 and not s.render.use_sequencer
if s.get("flight_start"):
    assert (s.frame_start, s.frame_end) == (s["flight_start"], s["flight_end"])
    assert s.frame_current == s["flight_start"] and s.camera.name == "D01 Approach"
    s.frame_set(FIRST)
else:
    assert (s.frame_start, s.frame_end) == (FIRST, LAST)
assert (s["feature_start"], s["feature_end"]) == (FIRST, LAST)
assert s.frame_current == FIRST and s.camera.name == "F01 Dawn"
assert s.cycles.samples == 96 and not s["sunflowers"]
assert len(s["wave_controls"]) == 2
scores = {}
for track in s.sequence_editor.strips:
    if track.type != "SOUND":
        continue
    name = track.sound.filepath
    if s.get("flight_start") and name in ("//../audio/through-rise/master.wav", "//../audio/through-sky/master.wav"):
        # The third, independent timeline is verified by check_flight.py.
        assert track.channel == 3 and track.sound.packed_file
        continue
    assert name in ("//../audio/through-01/master.wav", "//../audio/through-02/master.wav")
    assert track.sound.packed_file
    digest = hashlib.sha256(track.sound.packed_file.data).hexdigest()
    assert digest == hashlib.sha256((root / name[5:]).read_bytes()).hexdigest(), name
    duration = track.duration if hasattr(track, "duration") else track.frame_final_duration
    scores[str(track.channel)] = dict(
        path=name,
        start=round(track.start if hasattr(track, "start") else track.frame_start),
        duration=round(duration),
        sha256=digest,
    )
assert len(scores) == 2 and scores["2"]["duration"] == TOTAL and scores["2"]["start"] == FIRST
assert scores["1"]["start"] == 1 and scores["1"]["duration"] == 768


def state():
    n = s.world.node_tree.nodes
    return [
        round(v, 5)
        for v in (
            s.view_settings.exposure,
            s.objects["Sun"].data.energy,
            *s.objects["Sun"].rotation_euler,
            n["Skylight"].inputs[1].default_value,
            bpy.data.materials["road"].node_tree.nodes["Wetness"].outputs[0].default_value,
            bpy.data.materials["lamp"].node_tree.nodes["Night light"].outputs[0].default_value,
        )
    ]


swatches = {}
for j, key in enumerate(presets, 1001):
    s.frame_set(j)
    swatches[key] = state()
for j in (1101, s["walk_end"], 26001, s["west_end"], FIRST - 1):
    s.frame_set(j)
    assert state() == swatches["sun"], (j, state(), swatches["sun"])
for cam in (s.objects["Long walk"], s.objects["West walk"]):
    assert not cam.data.dof.use_dof
s.frame_set(FIRST)
controls = [s.objects[name] for name in s["wave_controls"]]
for ctrl in controls:
    assert ctrl.location.length < 0.0002
tests = Counter()
issues = []
meta = []
first = FIRST
walkers = [o for o in s.objects if o.get("walk_cycle")]
assert len(walkers) == s["walkers"] > 0
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-405, -154, -6, 222, 907, 170), pitch=10)
for key, bucket in rays.cells.items():
    bucket[:] = [rec for rec in bucket if not rec[6].get("walk_cycle")]


def probe(item, a, b, frame):
    tests[item] += 1
    name, pt = rays.hit(a, b, 5)
    if name:
        issues.append([item, frame, list(a), list(b), name, pt])


for shot in edit():
    a, b = shot["first"], shot["last"]
    assert a == first
    first = b + 1
    samples = []
    distance = 0.0
    high = 0.0
    closest = 1e4
    last = None
    turn = 0.0
    prev = None
    for frame in range(a, b + 1):
        s.frame_set(frame)
        cam = s.camera
        assert cam.name == shot["name"] and cam["weather"] == shot["weather"]
        assert cam["cut_in"] == a and cam["cut_out"] == b
        assert cam.data.dof.use_dof and abs(cam.data.lens - shot["lens"]) < 1e-4
        where = cam.matrix_world.translation.copy()
        direction = -(cam.matrix_world.col[2].xyz).normalized()
        if prev:
            turn = max(turn, direction.angle(prev))
        prev = direction
        w = state()
        assert max(abs(u - v) for u, v in zip(w, swatches[shot["weather"]])) < 0.00003, (
            frame,
            w,
            shot["weather"],
        )
        assert s.objects["Rain"].hide_render and not s["sunflowers"]
        tests["camera"] += 1
        tests["weather"] += 1
        for ctrl in controls:
            target = Vector(ctrl["speed_xy_mps"]) * ((frame - FIRST) / FPS)
            assert (ctrl.location.xy - target).length < 3e-5, (frame, ctrl.name)
            tests["water"] += 1
        if last is not None:
            gap = (last - where).length
            high = max(high, gap)
            distance += gap
            assert gap < 0.632
            probe("span", last, where, frame)
        last = where
        for axis in (Vector((0.139, 0, 0)), Vector((0, 0.139, 0)), Vector((0, 0, 0.127))):
            probe("body", where - axis, where + axis, frame)
        for uv in ((0, 0), (-0.47, 0.251), (0.47, 0.251), (-0.47, -0.251), (0.47, -0.251)):
            direction_cam = Vector((uv[0] * 36 / cam.data.lens, uv[1] * 36 / cam.data.lens, -1))
            probe("lens", where, where + cam.matrix_world.to_3x3() @ direction_cam * 0.432, frame)
        if where.z < 4:
            for o in walkers:
                p = o.matrix_world.translation
                d = (where.xy - p.xy).length
                closest = min(d, closest)
                tests["walkers"] += 1
                if d < 0.45 and abs(where.z - p.z) < 2:
                    issues.append(["walker", frame, o.name, d])
        if frame in (a, (a + b) // 2, b):
            if frame in (a, b):
                entering = frame == a
                p = Vector(shot["entry" if entering else "exit"])
                q = Vector(shot["start_target" if entering else "end_target"])
                assert (where - p).length < 0.029
                assert abs((q - where).length - cam.data.dof.focus_distance) < 0.037
                assert (q - where).angle(direction) < 0.0015
            samples.append(
                dict(
                    frame=frame,
                    location=list(where),
                    look=list(direction),
                    focus=cam.data.dof.focus_distance,
                    exposure=w[0],
                )
            )
    assert distance > 0.23 and turn < 0.035
    meta.append(
        dict(
            **shot,
            distance_m=distance,
            max_step_m=high,
            max_turn_rad=turn,
            nearest_actor_xy_m=closest if closest < 1e4 else None,
            samples=samples,
        )
    )
assert tests["camera"] == TOTAL and first == LAST + 1
for ctrl in controls:
    assert (ctrl.location.xy - Vector(ctrl["speed_xy_mps"]) * ((LAST - FIRST) / FPS)).length < 0.0003
result = dict(
    revision=revision,
    fps=FPS,
    tests=dict(tests),
    scores=scores,
    issues=issues,
    swatches=swatches,
    shots=meta,
)
(root / "data/metadata" / (revision + "-feature.json")).write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n"
)
print("FEATURE AUDIT", tests, len(issues), issues[:3])
assert not issues
