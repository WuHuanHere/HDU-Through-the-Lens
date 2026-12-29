"""Move only Blender's final compositor off the graphics card for this worker.

Cycles, OptiX, the OIDN device, the grade, the node links and the .blend on
disk are unchanged. The compositor uses full-precision float passes.
"""

import bpy

s = bpy.context.scene
assert bpy.app.background and s.get("edition", 0) >= 73 and s.render.engine == "CYCLES"
assert (
    s.render.use_compositing and s.compositing_node_group and not s.render.use_sequencer
)
print(
    "ORIGINAL COMPOSITOR",
    s.render.compositor_device,
    s.render.compositor_precision,
    flush=True,
)
s.render.compositor_device = "CPU"
s.render.compositor_precision = "FULL"


def report_compositor(scene, *unused):
    if (
        scene.render.compositor_device == "CPU"
        and scene.render.compositor_precision == "FULL"
        and scene.render.use_compositing
        and scene.compositing_node_group
    ):
        print("COMPOSITOR CPU FULL", flush=True)
    else:
        raise RuntimeError("compositor changed during the take")


bpy.app.handlers.render_pre.append(report_compositor)
