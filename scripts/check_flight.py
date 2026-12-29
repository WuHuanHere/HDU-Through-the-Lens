"""Check the native edit as saved. No changes to cameras, visibility or geometry.

A broad grid of evaluated solid meshes feeds local BVHs. A moving person is
checked independently using both evaluated location curves. Markers, keys and
actual transforms must agree. Test the centre, four corners, and the camera
body throughout the move, including intermediate shutter positions.
"""

import hashlib
import json
import sys
from collections import Counter
from math import degrees, isfinite, radians,cos,sin
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from flight_edit import BEAT, FIRST, FPS, LAST, TOTAL, edit, pose
from sightlines import LocalRays
from weather import presets

s = bpy.context.scene
v = s["revision"]
if s.get("edition",0)>=70:
    from campus_edit import edit,pose
    from clear_day import PROFILES,LIFT,WIDTH
    from phenology import year,time,CONTROLS
if s.get("edition") == 76:
    from axis_edit import edit, pose
shots = list(edit())
assert (s.frame_start, s.frame_end, s.frame_current, s.camera.name) == (
    FIRST,
    LAST,
    FIRST,
    shots[0]["name"],
)
assert s["flight_start"] == FIRST and s["flight_end"] == LAST
assert s.render.fps == FPS and s.render.fps_base == 1 and not s.render.use_sequencer
assert s.render.use_motion_blur and abs(s.render.motion_blur_shutter - 0.44) < 1e-6
assert s.render.motion_blur_position == "CENTER"
assert (
    s.cycles.samples == 96
    and s.cycles.seed == (70070 if s["edition"]>=70 else 68068 if s["edition"] >= 68 else 66066)
    and not s.cycles.use_animated_seed
)
assert s.cycles.use_denoising and not s.cycles.use_adaptive_sampling and not s["sunflowers"]
assert s.cycles.denoising_input_passes == "RGB_ALBEDO_NORMAL"
assert all(i.packed_file for i in bpy.data.images if i.source == "FILE")
assert all(f.packed_file or f.filepath == "<builtin>" for f in bpy.data.fonts)
markers = sorted(
    (m.frame, m.camera.name) for m in s.timeline_markers if m.camera and FIRST <= m.frame <= LAST
)
assert markers == [(r["first"], r["name"]) for r in shots]
assert len([o for o in s.objects if o.get("flight")]) == len(markers)


def channels(owner, prop):
    ad = owner.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    return sorted([c for c in curves if c.data_path == prop], key=lambda c: c.array_index)


def sample(curves, t):
    return tuple(c.evaluate(t) for c in curves)


def weather():
    n = s.world.node_tree.nodes
    return [
        round(x, 5)
        for x in (
            s.view_settings.exposure,
            s.objects["Sun"].data.energy,
            s.objects["Sun"].data.angle,
            *s.objects["Sun"].rotation_euler,
            n["Skylight"].inputs[1].default_value,
            n["Cloud"].outputs[0].default_value,
            bpy.data.materials["road"].node_tree.nodes["Wetness"].outputs[0].default_value,
            bpy.data.materials["lamp"].node_tree.nodes["Night light"].outputs[0].default_value,
        )
    ]


def audio():
    if not v.endswith("-explore"):
        return {}
    folder = "through-rise" if s["edition"] >= 68 else "through-flight"
    if s["edition"]>=70:folder="through-sky"
    path = f"//../audio/{folder}/master.wav"
    clips = [
        clip
        for clip in s.sequence_editor.strips
        if clip.type == "SOUND" and clip.sound.filepath == path
    ]
    assert len(clips) == 1
    clip = clips[0]
    file = clip.sound.packed_file
    assert file and clip.sound.filepath == path
    digest = hashlib.sha256(file.data).hexdigest()
    if s["edition"] == 67:
        # Historic v67 packed the uncorrected score before it was re-scored externally.
        assert digest == "b3d0971c8c230a87739e2820cdadb2901d4e4f14e88673a172fe01440b448d73"
    else:
        assert digest == hashlib.sha256((root / path[5:]).read_bytes()).hexdigest()
        cues = json.loads((root / path[5:]).with_name("score.json").read_text())
        assert (
            cues["sha256"]["master"] == digest and cues["bpm"] == 60 * FPS / BEAT and clip.channel == 3
        )
        assert cues["cut_samples"] == [(r["first"] - FIRST) * 2000 for r in shots]
    assert round(clip.duration if hasattr(clip, "duration") else clip.frame_final_duration) == TOTAL
    assert round(clip.start if hasattr(clip, "start") else clip.frame_start) == FIRST
    return dict(frames=TOTAL, sha256=digest)


audio_record = audio()
tests = Counter()
issues = []
report = []
looks = {}
for frame, key in enumerate(presets, 1001):
    s.frame_set(frame)
    looks[key] = weather()
if s.get("edition",0)>=70:
    assert s.cycles.sampling_pattern=="BLUE_NOISE" and not s.cycles.caustics_reflective
    assert not s.cycles.caustics_refractive and s.cycles.denoising_quality=="HIGH"
    for key,((watts,angle,environment,cloud,ev),*_) in PROFILES.items():
        look=looks["sun"].copy()
        look[0:3]=[round(x,5) for x in (ev,watts,radians(angle))]
        look[6:8]=[environment,cloud]
        if key=="sun":assert looks[key]==look,(looks[key],look)
        looks[key]=look
else:
    assert looks["sun"][1] > 6 and looks["sun"][6] < 0.75 and looks["sun"][7] < 0.06


def lighting(key,frame):
    if s.get("edition",0)<70:return looks[key]
    if key in PROFILES or key=="seasons":
        _,gain,_,knee=PROFILES.get(key,PROFILES["sun"])
        tree=s.compositing_node_group
        assert abs(tree.nodes[LIFT].outputs[0].default_value-gain)<1e-5
        assert abs(tree.nodes[WIDTH].outputs[0].default_value-1/knee)<.0001
    controls,light=year(time(frame))
    nodes=bpy.data.node_groups[s["calendar"]].nodes
    for label,value in zip(CONTROLS,controls):
        expected=value if key=="seasons" else 0.
        assert abs(nodes[label].outputs[0].default_value-expected)<.00001
    if key!="seasons":return looks[key]
    az,elev,power,angle,env,cloud,ev,_,tint,direct=light
    a,h=radians(az),radians(elev)
    vec=Vector((sin(a)*cos(h),cos(a)*cos(h),sin(h)))
    angles=(-vec).to_track_quat("-Z","Y").to_euler()
    return [round(x,5) for x in (ev,power,radians(angle),*angles,env,cloud,.05,0.)]


s.frame_set(FIRST)
walkers = [(o.name, channels(o, "location"), o.location.z) for o in s.objects if o.get("walk_cycle")]
assert len(walkers) == s["walkers"] and all(len(c) == 2 for _, c, _ in walkers)
water = [(o, channels(o, "location")) for o in [s.objects[n] for n in s["wave_controls"]]]
assert len(water) == 2
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-500, -300, -10, 600, 1000, 270), pitch=9)
for bucket in rays.cells.values():
    # Animated athletes are checked against the evaluated mesh in check_race.
    bucket[:] = [rec for rec in bucket if not (rec[6].get("walk_cycle") or rec[6].get("athlete"))]


def probe(label, p, q, j):
    tests[label] += 1
    name, point = rays.hit(p, q, 5)
    if name:
        issues.append([label, j, name, point])


expected = FIRST
for shot in shots:
    a, b = shot["first"], shot["last"]
    cam = s.objects[shot["name"]]
    assert (
        cam["flight"] and cam.rotation_mode == "QUATERNION" and not cam.constraints and not cam.parent
    )
    assert cam["weather"] == shot["weather"] and cam["section"] == shot["section"]
    assert (
        a == expected == cam["cut_in"]
        and b == cam["cut_out"]
        and (a - FIRST) % BEAT == 0
        and b - a + 1 == shot["beats"] * BEAT
    )
    expected = b + 1
    assert cam.data.dof.use_dof and abs(cam.data.lens - shot["lens"]) < 0.0005
    loc, rot, focus = (
        channels(cam, "location"),
        channels(cam, "rotation_quaternion"),
        channels(cam.data, "dof.focus_distance"),
    )
    assert (len(loc), len(rot), len(focus)) == (3, 4, 1)
    assert all(
        len(f.keyframe_points) == b - a + 3
        and f.keyframe_points[0].co.x == a - 1
        and f.keyframe_points[-1].co.x == b + 1
        and all(k.interpolation == "LINEAR" for k in f.keyframe_points)
        for f in loc + rot + focus
    )
    prev = None
    prevrot = None
    dist = turn = highest = 0
    minimum = 1000
    keyframes = []
    lastpoint = None
    for j in range(a, b + 1):
        where = Vector(sample(loc, j))
        angle = Quaternion(sample(rot, j)).normalized()
        lens = sample(focus, j)[0]
        p, q, bank = pose(shot, j)
        ray = Vector(q) - Vector(p)
        assert all(isfinite(x) for x in (*where, *angle, lens))
        assert (Vector(p) - where).length < 0.0001 and abs(ray.length - lens) < 0.0001, (
            j,
            p,
            where,
            ray.length,
            lens,
        )
        ref = ray.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), bank)
        assert abs(ref.dot(angle)) > 0.999999
        if prev is not None:
            step = (where - prev).length
            dist += step
            highest = max(step, highest)
            turn = max(turn, degrees(prevrot.rotation_difference(angle).angle))
            assert step < 1.31 and prevrot.dot(angle) > 0.99977, (j, step, turn)
        prev = where
        prevrot = angle
        for o, curves in water:
            target = Vector(o["speed_xy_mps"]) * ((j - FIRST) / FPS)
            assert (Vector(sample(curves, j)).xy - target).length < 0.00006
            tests["water"] += 1
        if where.z < 2.59:
            for name, curves, level in walkers:
                d = (Vector(sample(curves, j)) - where.xy).length
                tests["moving people"] += 1
                minimum = min(d, minimum)
                if d < 0.63 and where.z - level < 2.09:
                    issues.append(["walker", j, name, d])
        for sub in (-0.22, 0, 0.22):
            t = j + sub
            here = Vector(sample(loc, t))
            orientation = Quaternion(sample(rot, t)).normalized()
            if lastpoint != None:
                probe("span", lastpoint, here, t)
            lastpoint = here
            for axis in [Vector((0.22, 0, 0)), Vector((0, 0.22, 0)), Vector((0, 0, 0.15))]:
                probe("body", here - axis, here + axis, t)
            for dx, dy in [(0, 0), (-0.49, 0.274), (0.49, 0.274), (-0.49, -0.274), (0.49, -0.274)]:
                dv = orientation @ Vector((dx * 36 / cam.data.lens, dy * 36 / cam.data.lens, -1))
                probe("lens", here, here + dv * 0.312, t)
        if j in (a, (a + b) // 2, b):
            s.frame_set(j)
            assert s.camera == cam and (cam.matrix_world.translation - where).length < 0.0001
            assert abs(cam.matrix_world.to_quaternion().dot(angle)) > 0.999999
            light=lighting(shot["weather"],j)
            actual=weather()
            assert s.objects["Rain"].hide_render and max(abs(x-y) for x,y in zip(actual,light))<.00002,(j,actual,light)
            keyframes.append(
                dict(frame=j, position=list(where), focus=lens, bank_degrees=degrees(bank))
            )
            tests["evaluated markers and weather"] += 1
        tests["camera"] += 1
    report.append(
        dict(
            **shot,
            samples=keyframes,
            distance_m=dist,
            max_speed_mps=highest * FPS,
            max_turn_deg=turn,
            minimum_actor_xy=minimum if minimum < 1000 else None,
        )
    )
    print(shot["name"], round(dist, 2), round(turn, 3), len(issues), issues[-1:], flush=True)
assert expected == LAST + 1 and tests["camera"] == TOTAL and tests["span"] == TOTAL * 3 - len(shots)
record = dict(
    revision=v,
    scene_sha256=hashlib.file_digest(Path(bpy.data.filepath).open("rb"), "sha256").hexdigest(),
    fps=FPS,
    tests=dict(tests),
    issues=issues,
    swatches=looks,
    shots=report,
    audio=audio_record,
    limit="Three shutter times per rendered frame, rays along path, camera body axes and short frustum. Moving walkers use root separation. Weather and marker evaluation at entry, middle and exit. Not a universal collision guarantee.",
)
(root / "data/metadata" / (v + "-flight.json")).write_text(
    json.dumps(record, ensure_ascii=False, indent=2) + "\n"
)
print("FLIGHT AUDIT", tests, len(issues), issues[:5])
assert not issues
