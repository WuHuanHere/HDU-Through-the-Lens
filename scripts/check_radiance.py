"""Compare all native weather swatches to measured light directions after reopening."""

import json
from math import asin, atan2, degrees
from pathlib import Path

import bpy
from mathutils import Vector
from radiance import BALANCE
from sky_maps import entries, validate
from weather import presets


def check(s):
    assert s.get("typed_skies")
    nodes = s.world.node_tree.nodes
    records = dict()
    for key, file, rec in entries():
        img = bpy.data.images[file.name]
        assert img.packed_file and validate(img.packed_file.data, rec)
        assert img.packed_files[0].filepath == "//../assets/cache/skies/" + file.name
        assert img.filepath_raw == img.packed_files[0].filepath
        assert img.colorspace_settings.interop_id == "lin_rec709_scene"
        assert img.use_half_precision and img.get("sha256") == rec["sha256"]
        assert nodes[rec["id"]].image == img
        records[key] = rec
    results = {}
    for frame, key in enumerate(presets, 1001):
        s.frame_set(frame)
        lamp = s.objects["Sun"]
        direction = (lamp.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        az = degrees(atan2(direction.x, direction.y)) % 360
        elev = degrees(asin(direction.z))
        chosen = "blue" if key == "night" else key
        assert abs(presets[key][0] - az) < 0.001
        for variant in records:
            alpha = nodes["Sky · " + variant].outputs[0].default_value
            assert abs(alpha - float(chosen == variant)) < 1e-5
        env = nodes["Skylight"].inputs[1].default_value
        ev = s.view_settings.exposure
        if key in BALANCE:
            energy, _, light, _, _, exposure, _, slope = BALANCE[key]
            assert abs(energy - lamp.data.energy) < 1e-5
            assert abs(light - env) < 1e-5 and abs(exposure - ev) < 1e-5
            rec = records[chosen]
            m = rec["measurement"]
            x, y = m["peak_pixel_xy"]
            raw = 90 + 360 * ((x + 0.5) / rec["pixels"][0] - 0.5)
            angle = nodes["Sky rotation"].inputs["Rotation"].default_value[2]
            assert abs(raw + degrees(angle) - az) < 0.001
            if key != "night":
                assert abs(90 - (y + 0.5) / rec["pixels"][1] * 180 - elev) < 0.001
        else:
            slope = 8.2
        assert abs(nodes["Horizon falloff"].inputs[1].default_value - slope) < 1e-4
        results[key] = dict(
            frame=frame,
            bearing=round(az, 5),
            elevation=round(elev, 5),
            direct=round(lamp.data.energy, 5),
            environment=round(env, 5),
            exposure=round(ev, 5),
            hdri=records[chosen]["id"] if chosen in records else "day blend",
        )
    print("NATIVE SKY", len(records), len(results))
    path = Path(__file__).resolve().parents[1] / "data/metadata" / (s["revision"] + "-lighting.json")
    path.write_text(
        json.dumps(
            dict(sources={k: v["sha256"] for k, v in records.items()}, swatches=results), indent=2
        )
        + "\n"
    )
