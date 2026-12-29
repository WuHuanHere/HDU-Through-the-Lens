"""Diagnostic angles, unsaved. Use before render.py in a factory-startup session."""

import bpy
from mathutils import Vector

views = {
    "GateBack": ((38, 73, 24), (7, 3, 11), 28),
    "GateSide": ((93, -9, 14), (27, 6, 14), 32),
    "LibraryBack": ((-47, 638, 51), (1, 549, 18), 25),
    "LibrarySide": ((102, 509, 42), (2, 543, 21), 31),
    "DingNW": ((-34, 365, 32), (4, 313, 7.5), 29),
    "DingEast": ((49, 357, 14), (5, 318, 8), 38),
    "GymBack": ((-404, 598, 49), (-309, 521, 10), 29),
    "GymSide": ((-283, 643, 48), (-307, 517, 11), 28),
    "Faculties": ((186, 61, 70), (272, 318, 3), 33),
    "East": ((467, 399, 60), (254, 333, 4), 34),
    "Wenyi": ((40, 664, 60), (-35, 797, 4), 33),
    "Stands": ((-184, 791, 37), (-332, 750, 6), 30),
    "LakeEast": ((244, 145, 33), (100, 45, 4), 38),
    "Alley": ((38, 329, 2.2), (-51, 320, 9), 44),
    "DormHigh": ((291, 801, 71), (142, 878, 26), 29),
    "Flat": ((12, 372, 1450), (12, 372, 0), 30),
}
s = bpy.context.scene
for title, (p, target, lens) in views.items():
    data = bpy.data.cameras.new(title)
    data.lens = lens
    data.clip_end = 7000
    camera = bpy.data.objects.new(title, data)
    s.collection.objects.link(camera)
    camera.location = p
    camera.rotation_euler = (Vector(target) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    if title == "Flat":
        data.type = "ORTHO"
        data.ortho_scale = 2020
