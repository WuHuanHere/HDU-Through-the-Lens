"""Regression test in a factory-startup headless session. No saving."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

s = bpy.context.scene
if s.get("calendar"):
    group = bpy.data.node_groups[s["calendar"]]
    if s.get("edition") == 76:
        from navigate import AXIS_STOPS, search_views

        places = [key for _, _, items in search_views(s, "校内中轴", []) for key, _ in items]
        assert places == [
            "XinyiHall", "Square", "Bronze", "GardenReaders", "WinterGarden", "WinterLibrary"
        ], places
        street = [key for _, _, items in search_views(s, "沿街雪景", []) for key, _ in items]
        assert street == ["WinterAvenue", "SnowWake", "SnowBranch"], street
        print("CENTRAL AXIS STILL CAMERAS", places, "STREET SNOW", street)
        times = [s["year_span"][0] + delta for _, delta in AXIS_STOPS]
        assert times == [57161, 57213, 57237, 57280, 57314, 57338]
        for frame in times:
            assert bpy.ops.hdu.time(frame=frame) == {"FINISHED"}
            assert s.camera.name == "D13 Street" and s.frame_current == frame
            assert s.camera["section"] == "问鼎广场至图书馆 · 四季穿越"
            assert not s.use_preview_range
        print("CENTRAL AXIS BOOKMARKS", times)
    for frame, key in [(57338, "Snow"), (57178, "New leaves"), (57274, "Autumn"), (57220, "Key")]:
        assert bpy.ops.hdu.time(frame=frame) == {"FINISHED"}
        assert s.camera.name == "D13 Street" and not s.use_preview_range
        assert group.nodes[key].outputs[0].default_value > 0.95
        for view in ("WinterAvenue", "WinterLibrary", "SnowBranch", "WinterGarden", "SnowWake"):
            assert bpy.ops.hdu.bookmark(view=view) == {"FINISHED"}
            assert s.frame_current == frame and s.camera.name == "D13 Street"
    from campus_edit import LAUNCH
    from navigate import RACE_STOPS

    race_in = s.objects["D17 Sprint"]["cut_in"]
    moments = {name: race_in + delta for name, delta in RACE_STOPS}
    assert moments == {"预备": 57685, "蹬地": LAUNCH, "加速": 57708, "越肩": 57727}
    for frame in (*moments.values(), 57697):
        assert bpy.ops.hdu.time(frame=frame) == {"FINISHED"}
        assert s.camera.name == "D17 Sprint"
        for view in ("TakeYourMarks", "Forward", "SunAtTheBend"):
            assert bpy.ops.hdu.bookmark(view=view) == {"FINISHED"}
            assert s.frame_current == frame
    assert group.nodes["Key"].outputs[0].default_value == 0
    if s["edition"] >= 71:
        for view in ("SecondSashes", "SecondLights", "BellLight", "SouthLights"):
            assert bpy.ops.hdu.bookmark(view=view) == {"FINISHED"}
    print("NATIVE CALENDAR AND SPRINT BOOKMARKS OK")
if s.get("edition", 0) >= 72:
    from mathutils import Vector
    from navigate import PERGOLA, reference_groups, search_views, viewpoints
    from observatory import names
    from studies import models

    views = reference_groups()
    actual = {k: title for _, items in views for k, title in items}
    calibrated = {k for group in models(s["edition"]).values() for k in group["cameras"]}
    assert actual == names and set(names) == calibrated
    if s["edition"] == 72:
        assert len(calibrated) == sum(len(items) for _, items in views) == 86
    state = (s.frame_current, s.camera, s.render.resolution_x, s.render.resolution_y)
    all_spaces = list(viewpoints(bpy.context))
    studies = {k for k, _ in PERGOLA[1]}
    assert not studies.intersection(calibrated)
    if s["edition"] >= 73:
        assert len(studies) == 6 and s.get("wenyi_bays")
        assert {o.name for o in s.objects if o.get("wenyi_view")} == studies
        found = [k for _, _, match in search_views(s, "藤廊", views) for k, _ in match]
        assert len(studies.intersection(found)) == len(studies)
    else:
        assert all(k not in s.objects for k in studies)
        studies.clear()
    if s["edition"] >= 74:
        from library_views import VIEWS, size
        from navigate import SOUTH_HALL

        artistic = {k for k, _ in SOUTH_HALL[1]}
        assert artistic == set(VIEWS) == {o.name for o in s.objects if o.get("library_view")}
        assert not artistic.intersection(studies | calibrated)
        for key, (eye, aim, lens, _) in VIEWS.items():
            cam = s.objects[key]
            assert tuple(cam["photo_size"]) == size(key, 1440)
            assert (cam.location - Vector(eye)).length < 0.0001
            direction = (Vector(aim) - cam.location).normalized()
            assert (cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))).dot(direction) > 0.99999
            assert abs(cam.data.lens - lens) < 0.001
        print("ORIGINAL SOUTH HALL VIEWS", len(artistic), "OK")
        studies.update(artistic)
    for key in sorted(calibrated | studies):
        cam = s.objects[key]
        assert cam.type == "CAMERA" and "photo_size" in cam
        entries = [k for _, _, match in search_views(s, key.casefold(), views) for k, _ in match]
        assert entries.count(key) == 1, (key, entries)
        assert bpy.ops.hdu.bookmark(view=key) == {"FINISHED"}
        for space in all_spaces:
            v = space.region_3d
            position = v.view_location + v.view_rotation @ Vector((0, 0, v.view_distance))
            assert v.view_perspective == "PERSP"
            assert (position - cam.matrix_world.translation).length < 0.001
            assert abs(v.view_rotation.dot(cam.matrix_world.to_quaternion())) > 0.99999
        assert (s.frame_current, s.camera, s.render.resolution_x, s.render.resolution_y) == state
    print("REGISTERED BOOKMARKS", len(calibrated), "VIEWPORTS", len(all_spaces), "OK")
    if studies:
        print("INFERRED PERGOLA VIEWS", len(PERGOLA[1]), "OK")
    from navigate import free_view

    version = s["edition"]
    prefix = "HDU" + str(version) if version in (73, 74, 76) else "HDU73"
    deck = prefix + " -5.500 779.200 2.550 91.520 -1.480 72.157"
    if s["revision"] in ("xiasha72-explore", "xiasha73-explore", "xiasha74-explore", "xiasha76-explore"):
        from roam_film import check_scene

        check_scene(s)
    if version in (73, 74, 76):
        from math import atan, cos, degrees, radians, sin

        assert s["revision"] == f"xiasha{version}-explore" and all_spaces
        samples = (
            deck,
            prefix + " 2117 567 62 193 0 107.3",
            prefix + " -11 -52 4.700 0 17.000 31",
            prefix + " 15.38 78.001 1.710 359.999 -84 82",
            prefix + " -30.51 5.3 1.145 270.215 84 151.054",
        )
        for code in samples:
            x, y, z, az, tilt, field = map(float, code.split()[1:])
            a, b = radians(az), radians(tilt)
            forward = Vector((sin(a)*cos(b), cos(a)*cos(b), sin(b)))
            assert bpy.ops.hdu.roam(code=code) == {"FINISHED"}
            for space in all_spaces:
                v = space.region_3d
                eye = v.view_location + v.view_rotation @ Vector((0,0,v.view_distance))
                assert (eye - Vector((x,y,z))).length < .001
                assert (v.view_rotation @ Vector((0,0,-1))).dot(forward) > .99999
                assert (v.view_rotation @ Vector((1,0,0))).dot(Vector((cos(a), -sin(a), 0))) > .99999
                assert abs(2*degrees(atan(36/space.lens)) - field) < .001
            assert (s.frame_current,s.camera,s.render.resolution_x,s.render.resolution_y) == state
        other = "HDU74" if version == 73 else "HDU73"
        for invalid in (deck.replace(prefix, "HDU72"), deck.replace(prefix, other),
                        deck + " 4", deck + "x", deck[:-9],
                        deck.replace("2.550", "-1"), deck.replace("779.200", "1004"),
                        deck.replace("91.520", "360"), deck.replace("-5.500", "nan"),
                        deck.replace("72.157", "8"), deck.replace("-1.480", "-85")):
            assert free_view(s, invalid) is None
        print("OFFLINE 3D TO VIEWPORT", prefix, len(samples), "VIEWS AND 11 REJECTIONS OK")
    else:
        assert free_view(s, deck) is None
    if s["edition"] == 72:
        from math import atan, cos, degrees, radians, sin

        from navigate import NATIVE_TIMES, visit
        from sky_walk import PLATES

        assert NATIVE_TIMES == {p["native"] for p in PLATES.values()}
        for i, p in enumerate(PLATES.values()):
            name, frame = p["camera"], p["native"]
            az = (275.25 + i * 25) % 360
            pitch = (-89.5, -13.25, 0, 33.1, 89.5)[i % 5]
            fov = (33, 50.5, 77, 114)[i % 4]
            code = f"HDU72 {name} {frame} {az:.3f} {pitch:.3f} {fov:.3f}"
            assert visit(s, code)
            assert bpy.ops.hdu.visit(code=code) == {"FINISHED"}
            assert (
                s.frame_current,
                s.camera,
                s.render.resolution_x,
                s.render.resolution_y,
            ) == state
            a, b = radians(az), radians(pitch)
            forward = Vector((sin(a) * cos(b), cos(a) * cos(b), sin(b)))
            east = Vector((cos(a), -sin(a), 0))
            for space in all_spaces:
                v = space.region_3d
                eye = v.view_location + v.view_rotation @ Vector(
                    (0, 0, v.view_distance)
                )
                assert (eye - s.objects[name].matrix_world.translation).length < 0.001
                assert (v.view_rotation @ Vector((0, 0, -1))).dot(forward) > 0.99999
                assert (v.view_rotation @ Vector((1, 0, 0))).dot(east) > 0.99999
                assert abs(2 * degrees(atan(36 / space.lens)) - fov) < 0.001
        for frame, name in (
            (1007, "Ripples"),
            (57338, "WinterAvenue"),
            (57693, "TakeYourMarks"),
        ):
            code = f"HDU72 {name} {frame} 159.3 0 76"
            assert bpy.ops.hdu.visit(code=code, sync_time=True) == {"FINISHED"}
            assert s.frame_current == frame
        s.frame_set(state[0])
        assert s.camera == state[1]
        print("WEB TO NATIVE VIEWPORT", len(PLATES), "ANGLES AND THREE TIME LINKS OK")
    from check_positions import verify_map

    verify_map(s, export="--export-positions" in sys.argv)
assert s.sequence_editor and all(
    t.sound.packed_file for t in s.sequence_editor.strips if t.type == "SOUND"
)
for take, expected in [
    ("WEST", "West walk"),
    ("NORTH", "Long walk"),
    ("FILM", "01 Arrival"),
]:
    assert bpy.ops.hdu.take(mode=take) == {"FINISHED"}
    assert s.camera.name == expected
    print("PLAY", take, s.frame_preview_start, s.frame_preview_end)
if s.get("edition", 0) >= 63:
    marks = sorted(
        (m for m in s.timeline_markers if m.camera and m.camera.get("section")), key=lambda m: m.frame
    )
    assert len(marks) == (42 if s["edition"] >= 70 else 45 if s.get("flight_start") else 21)
    if s.get("flight_start"):
        assert bpy.ops.hdu.take(mode="FLIGHT") == {"FINISHED"}
        assert (
            (s.frame_preview_start, s.frame_preview_end)
            == (s["flight_start"], s["flight_end"])
            == (56001, 58304)
        )
        assert s.camera.name == "D01 Approach"
        for name in ("StudySeat", "VineGate", "StartBlock", "FlightCover"):
            assert bpy.ops.hdu.bookmark(view=name) == {"FINISHED"}
    for marker in marks:
        cam = marker.camera
        assert bpy.ops.hdu.shot(camera=cam.name) == {"FINISHED"}
        assert s.camera == cam and s.frame_current == marker.frame == cam["cut_in"]
        assert (s.frame_preview_start, s.frame_preview_end) == (cam["cut_in"], cam["cut_out"])
    for stop, name in (
        (1101, "Long walk"),
        (2144, "Long walk"),
        (24052, "Long walk"),
        (39800, "West walk"),
    ):
        assert bpy.ops.hdu.seek(frame=stop) == {"FINISHED"}
        assert s.camera.name == name and s.frame_current == stop
    assert bpy.ops.hdu.take(mode="FEATURE") == {"FINISHED"}
    assert s.frame_preview_end == (s["feature_end"] if s.get("edition") != 67 else 49536)
    print("NATIVE SHOT LIST", len(marks), "ROUTE SEEK OK")
    assert bpy.ops.hdu.take(mode="FEATURE") == {"FINISHED"}
    assert (
        (s.frame_preview_start, s.frame_preview_end)
        == ((s["feature_start"], s["feature_end"]) if s.get("edition") != 67 else (48001, 49536))
        == (48001, 49536)
    )
    assert s.camera.name == "F01 Dawn"
    assert bpy.ops.hdu.take(mode="WEST") == {"FINISHED"}
    assert s.frame_preview_start == s["west_start"] and s.frame_preview_end == s["west_end"]
s.frame_set(36300)
assert s.camera.name == "West walk"
for i in range(1001, 1009):
    bpy.ops.hdu.time(frame=i)
    assert s.objects["Rain"].hide_render == (i != 1004)
    if i == 1004 and s.get("edition", 0) >= 12:
        rain = s.objects["Rain"]
        assert rain.constraints[0].target == s.camera
        assert (
            rain.matrix_world.translation - s.camera.matrix_world.translation - rain.location
        ).length < 0.001
if s.get("edition", 0) >= 12:
    assert all(
        p.filepath.startswith("//../assets/cache/") for img in bpy.data.images for p in img.packed_files
    )
for name in ["Gateway", "Canopy", "Tower", "Postgrad", "Overview"]:
    assert bpy.ops.hdu.bookmark(view=name) == {"FINISHED"}
assert bpy.ops.hdu.canopy(light=True) == {"FINISHED"}
assert sum(ob.display_type == "BOUNDS" for ob in s.objects) > 3800
assert bpy.ops.hdu.canopy(light=False) == {"FINISHED"}
assert sum(ob.display_type == "BOUNDS" for ob in s.objects) == 0
if s.get("edition", 0) >= 26:
    for autumn in (False, True):
        assert bpy.ops.hdu.season(autumn=autumn) == {"FINISHED"}
        mats = [m for m in bpy.data.materials if m.get("fall_rgb") is not None]
        assert len(mats) >= 10
        assert all(m.node_tree.nodes["Autumn"].outputs[0].default_value == float(autumn) for m in mats)
        assert all(
            max(abs(x - y) for x, y in zip(m.diffuse_color, m["fall_rgb" if autumn else "summer_rgb"]))
            < 1e-5
            for m in mats
        )
    assert bpy.ops.hdu.bookmark(view="SlowLane") == {"FINISHED"}
if s.get("edition", 0) >= 57:
    assert not s["sunflowers"]
    for flowering in (True, False):
        assert bpy.ops.hdu.flowering(blooming=flowering) == {"FINISHED"}
        bpy.context.view_layer.update()
        for key in ("default", "bloom"):
            col = s.collection.children[s["planting_" + key]]
            assert len(col.objects) > 500
            assert col.hide_render == col.hide_viewport == ((key == "bloom") != flowering)
            assert col.objects[0].visible_get() != col.hide_viewport
        assert bool(s["sunflowers"]) == flowering
if s.get("edition", 0) >= 43:
    # In-memory, factory-startup headless session. No preference saving.
    p = bpy.context.preferences.addons["cycles"].preferences
    before = p.compute_device_type
    keys = (
        "device",
        "use_preview_denoising",
        "preview_denoiser",
        "preview_denoising_upscale_quality",
        "denoiser",
        "samples",
    )
    try:
        try:
            p.compute_device_type = "OPTIX"
            p.get_devices_for_type("OPTIX")
        except TypeError:
            pass
        if hasattr(p, "has_dlss_gpu_devices") and p.has_dlss_gpu_devices():
            original = [getattr(s.cycles, k) for k in keys]
            assert bpy.ops.hdu.view_quality() == {"FINISHED"}
            assert s.cycles.preview_denoiser == "DLSS" and s.cycles.device == "GPU"
            assert [s.cycles.denoiser, s.cycles.samples] == original[-2:]
            assert bpy.ops.hdu.view_quality() == {"FINISHED"}
            assert [getattr(s.cycles, k) for k in keys] == original
            print("DLSS viewport switch and restore OK", bpy.app.version_string, original[-2:])
    finally:
        p.compute_device_type = before
if s.get("edition", 0) >= 60:
    from check_radiance import check

    check(s)
print("NAVIGATION OK")
