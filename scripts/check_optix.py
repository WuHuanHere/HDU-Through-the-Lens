import bpy

s = bpy.context.scene
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.refresh_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
s.render.engine = "CYCLES"
s.cycles.device = "GPU"
s.cycles.samples = 2
s.render.resolution_percentage = 10
s.cycles.use_denoising = True
bpy.ops.render.render()
