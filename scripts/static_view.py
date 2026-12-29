"""Read a fixed camera without constructing a second, viewport dependency graph.

Only for one-off, background Cycles stills. The render graph still evaluates
animation, weather, drivers, modifiers and shutter samples. Do not use an
unevaluated world matrix to position a camera. Assert the fixed source has
a simple local transform. No changes are saved to the scene or preferences.
"""

import ctypes
import os
import sys

import bpy


def fixed_pose(src):
    assert src.type == "CAMERA" and src.data.type == "PERSP"
    assert not src.parent and not src.constraints
    assert not src.animation_data and not src.data.animation_data
    assert not any(src.delta_location) and not any(src.delta_rotation_euler)
    assert tuple(src.delta_rotation_quaternion) == (1, 0, 0, 0)
    assert all(abs(val - 1) < 1e-6 for val in (*src.scale, *src.delta_scale))
    if src.rotation_mode == "QUATERNION":
        orientation = src.rotation_quaternion.copy()
    else:
        assert src.rotation_mode != "AXIS_ANGLE"
        orientation = src.rotation_euler.to_quaternion()
    orientation.normalize()
    return src.location.copy(), orientation


def single(scene):
    assert bpy.app.background and "--factory-startup" in sys.argv
    assert "--disable-depsgraph-on-file-load" in sys.argv
    scene.render.use_persistent_data = False
    bpy.context.preferences.system.memory_cache_limit = 64
    if not sys.platform.startswith("linux"):
        return
    try:
        library = ctypes.CDLL("libtbbmalloc.so.2", mode=os.RTLD_NOLOAD)
    except OSError:
        return
    clean = library.scalable_allocation_command
    clean.argtypes = [ctypes.c_int, ctypes.c_void_p]
    clean.restype = ctypes.c_int

    def trim(*unused):
        # oneTBB public TBBMALLOC_CLEAN_ALL_BUFFERS. Retains live allocations.
        print("SINGLE VIEW TBB", clean(0, None), flush=True)

    trim()
    bpy.app.handlers.render_init.append(trim)
    bpy.app.handlers.render_pre.append(trim)
    bpy.app.handlers.render_post.append(trim)
