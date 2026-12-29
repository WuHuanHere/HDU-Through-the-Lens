"""Transfer each edited frame to the matching 16:9 view in the daylight model.

The flight trajectory and cut order are the ones checked against Blender.
These numbers are camera coordinates, not pixels, geometry or lighting.
"""

import hashlib
import json
import math

import campus_edit
from campus_edit import FIRST, LAST


def optical_table(script=campus_edit):
    """Ordered by scene frame. Each record has x, y, z, azimuth, tilt, bank, lens."""
    rows = []
    for take in script.edit():
        for frame in range(take["first"], take["last"] + 1):
            assert len(rows) == frame - FIRST
            origin, target, bank = script.pose(take, frame)
            dx, dy, dz = (v - u for u, v in zip(origin, target, strict=True))
            distance = math.hypot(dx, dy)
            assert distance > 0.01 and math.isfinite(dz)
            az = math.degrees(math.atan2(dx, dy)) % 360
            tilt = math.degrees(math.atan2(dz, distance))
            assert abs(tilt) <= 84 and abs(bank) < math.pi / 4
            rows.append(
                [
                    *(round(c, 6) for c in origin),
                    round(az, 5) % 360,
                    round(tilt, 5),
                    round(math.degrees(bank), 5),
                    take["lens"],
                ]
            )
    assert len(rows) == LAST - FIRST + 1 == 2304
    return rows


def timeline(earlier, later):
    """Match the film reference and evaluated trajectory for this specific edition."""
    assert earlier["fps"] == later["fps"] == 24
    if later["revision"] == "xiasha76-explore":
        import axis_edit

        # This take departs from the historic avenue. Use the flight audit
        # of this exact .blend as the optical source for its viewer.
        assert earlier["revision"] == later["revision"] and not earlier["issues"]
        assert earlier["scene_sha256"] == later["scene_sha256"]
        for planned, saved in zip(axis_edit.edit(),earlier["shots"],strict=True):
            assert all(planned[k] == saved[k] for k in ("name","section","first","last","lens"))
        rows = optical_table(axis_edit)
    else:
        assert earlier["revision"] == "xiasha72-explore"
        assert later["revision"] in ("xiasha73-explore", "xiasha74-explore")
        assert earlier["flight"] == later["flight"]
        rows = optical_table()
    for n, (row, ref) in enumerate(zip(rows, later["flight"], strict=True)):
        assert n + FIRST == ref[0] and math.dist(row[:3], ref[1:4]) < 0.0001
        assert row[3] == ref[4] % 360
    return {"first": FIRST, "last": LAST, "frames": rows}


def signature(rows):
    # Whole micro-units keep Python and JS in agreement over 1, 1.0 and -0.
    ints = [[round(v * 1_000_000) for v in row] for row in rows]
    blob = json.dumps(ints, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(blob).hexdigest()


def check_scene(scene):
    """Check Blender's own evaluated centre rays, including bank and sensor width."""
    from layout_view import shutter

    assert scene["revision"] in (
        "xiasha72-explore",
        "xiasha73-explore",
        "xiasha74-explore",
        "xiasha76-explore",
    )
    script = campus_edit
    if scene["revision"] == "xiasha76-explore":
        import axis_edit as script
    rows = optical_table(script)
    peak = [0.0, 0.0, 0.0, 0.0]
    for take in script.edit():
        cam = scene.objects[take["name"]]
        assert cam.data.sensor_width == 36 and cam.data.lens == take["lens"]
        assert not cam.constraints and not cam.parent
        for n in range(take["first"], take["last"] + 1):
            ray = shutter(cam, n, 1, 0)[0]
            row = rows[n - FIRST]
            a, b, c = map(math.radians, row[3:6])
            forward = [
                math.cos(b) * math.sin(a),
                math.cos(a) * math.cos(b),
                math.sin(b),
            ]
            horiz = [math.cos(a), -math.sin(a), 0]
            vertical = [
                -math.sin(a) * math.sin(b),
                -math.cos(a) * math.sin(b),
                math.cos(b),
            ]
            span = 36 / row[6]
            dx = [
                span * (x * math.cos(c) + y * math.sin(c))
                for x, y in zip(horiz, vertical)
            ]
            dy = [
                span * (y * math.cos(c) - x * math.sin(c))
                for x, y in zip(horiz, vertical)
            ]
            for j, (u, v) in enumerate(
                (
                    (row[:3], ray[:3]),
                    (forward, ray[3:6]),
                    (dx, ray[6:9]),
                    (dy, ray[9:12]),
                )
            ):
                peak[j] = max(peak[j], math.dist(u, v))
    assert peak[0] < 0.0001 and max(peak[1:]) < 0.00003, peak
    print(
        "FILM VIEW",
        scene["revision"],
        len(rows),
        signature(rows),
        "errors (m, vectors)",
        peak,
        flush=True,
    )
