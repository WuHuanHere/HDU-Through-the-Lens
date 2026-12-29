"""Independent perspectives. Inferred eyes only. Do not register as measured control."""

from math import cos, sin


def viewpoints(info):
    # Fit the field of view to the longer edge. Blender AUTO fits a 36 mm
    # horizontal sensor along the image's long axis, including portrait.
    x, y = info["spine"][-1]
    a = info["spine_angle"]
    step = info["pitch"]

    def to_world(p):
        u, v, z = p
        return x + cos(a) * u - sin(a) * v, y + sin(a) * u + cos(a) * v, z

    for key, p, aim, focal, portrait in (
        (
            "VineNorthEast",
            (13.594, 14.851, 1.796),
            (5.113, 9.705, 3.061),
            16.027,
            False,
        ),
        (
            "VineEast",
            (17.38612, -2.27359, 1.80316),
            (9.1315, -7.7439, 3.1947),
            15.7048,
            False,
        ),
        ("VineInside", (3.076, 0.151, 2.656), (-6.921, 0.042, 2.871), 23.921, True),
        ("VinePlatform", (-0.357, 3.517, 2.534), (-9.614, 1.177, 5.463), 16.104, True),
        (
            "VineSouth",
            (-5.5 * step + 3.37, -7.983, 2.038),
            (-5.5 * step - 4.662, -2.119, 3.077),
            16.033,
            True,
        ),
        ("VineScript", (14.511, -5.677, 2.371), (10.97, -4.966, 0.79), 41.0, False),
    ):
        yield key, to_world(p), to_world(aim), focal, portrait


def cameras(camera, info):
    for key, p, aim, focal, portrait in viewpoints(info):
        obj = camera(key, p, aim, focal)
        obj["basis"] = "Field study only, camera position inferred"
        obj["wenyi_view"] = True
        obj["photo_size"] = [1152, 1536] if portrait else [1536, 1152]
