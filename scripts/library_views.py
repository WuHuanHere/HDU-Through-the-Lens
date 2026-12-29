"""Original architectural pictures, separate from registered observation cameras.

Coordinates in the local campus layout. These are framing choices, not
measured camera positions. The same cameras appear in both editable files.
"""

from math import dist

VIEWS = {
    # eye, aim, focal length on a 36 mm long edge, aspect ratio
    "StudySouth": ((-33.71, 448.32, 26.93), (3.4, 528.41, 25.42), 33.4, (4, 5)),
    "ShallowArc": ((17.39, 502.17, 3.8), (2.7, 531.19, 7.56), 28.1, (16, 9)),
    "BronzeHand": ((-2.512, 513.27, 6.44), (3.17, 528.22, 13.696), 32.8, (16, 9)),
    "GlassEye": ((-10.39, 496.139, 52.21), (3.0, 528.3, 48.475), 55.4, (16, 9)),
    "EyeReturn": ((22.11, 511.0, 33.05), (3.0, 528.32, 47.315), 51.9, (3, 2)),
    "UnderPorch": ((-0.721, 526.56, 3.661), (3.84, 534.22, 5.438), 19.71, (3, 2)),
    "BetweenClasses": ((5.19, 531.17, 5.471), (8.14, 535.955, 5.305), 54.61, (4, 5)),
    "EastLine": ((115.37, 114.27, 38.51), (250.39, 271.54, 13.03), 42.0, (16, 9)),
}
STUDIES = (
    ("StudySouth", "sun"),
    ("StudySouth", "blue"),
    ("ShallowArc", "sun"),
    ("BronzeHand", "after"),
    ("GlassEye", "sun"),
    ("EyeReturn", "after"),
    ("UnderPorch", "sun"),
    ("BetweenClasses", "cloud"),
    ("EastLine", "sun"),
)


def size(key, edge):
    x, y = VIEWS[key][3]
    return tuple(round(edge * q / max(x, y)) for q in (x, y))


def install(camera):
    for name, (p, aim, focal, _) in VIEWS.items():
        obj = camera(name, p, aim, focal)
        obj["basis"] = "Original camera. Not used to fit the building."
        obj["library_view"] = True
        obj["photo_size"] = list(size(name, 1440))
        dof = obj.data.dof
        dof.use_dof = True
        dof.focus_distance = dist(p, aim)
        dof.aperture_fstop = 5.6 if name == "BetweenClasses" else 8
        dof.aperture_blades = 9
