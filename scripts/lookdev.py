"""Identical evaluation poses on both sides of the material revision.

The v63+ cameras are permanent. At earlier stages this harness instantiates
the same cameras in memory. It never saves to the blend.
"""

VIEWS = {
    "AsphaltChip": ((299.185, 346.796, 0.708), (299.226, 347.231, 0.074), 53),
    "AsphaltEdge": ((-30.247, 435.208, 0.801), (-29.891, 437.066, 0.073), 41),
    "RoadLight": ((299.239, 344.841, 0.665), (299.748, 356.847, 1.818), 26),
    "RoadHead": ((299.123, 345.473, 1.628), (299.519, 365.966, 4.334), 33),
    "GroveSouth": ((156.414, 183.439, 29.248), (241.11, 269.79, 13.661), 34),
    "GroveHigh": ((267.35, 225.263, 106.316), (309.45, 296.12, 6.178), 31),
    "GroveBank": ((251.823, 333.243, 4.54), (193.713, 341.141, 3.895), 33),
    "LakeCover": ((109.424, 79.258, 35.351), (39.99, 24.195, 8.331), 31),
    "LakeCoverLow": ((78.526, 55.968, 1.772), (13.297, 5.347, 11.306), 30),
}


def install(camera):
    for name, args in VIEWS.items():
        camera(name, *args)


if __name__ == "__main__":
    import bpy
    from mathutils import Vector

    s = bpy.context.scene

    def study(name, p, q, lens):
        if name not in s.objects:
            cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
            s.collection.objects.link(cam)
            cam.location = p
            cam.rotation_euler = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = lens
            cam.data.clip_start = 0.065
            cam.data.clip_end = 6500
        else:
            cam = s.objects[name]
            assert (cam.location - Vector(p)).length < 0.0001 and abs(cam.data.lens - lens) < 0.0001

    install(study)
