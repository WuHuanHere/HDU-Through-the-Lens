"""Weather is stored as native keyframes. Index frames 1001..1008 are swatches."""

from math import cos, radians, sin

from mathutils import Vector

# solar azimuth (cw from north), altitude, direct, softness, sky, cloud, sky tint, sun, exposure, wetness, light
presets = {
    "dawn": (104, 9, 2.8, 2.3, 0.29, 0.25, (0.96, 0.77, 0.72), (1, 0.56, 0.3), 0.48, 0.54, 0.14),
    "sun": (142, 36, 4.3, 1.05, 0.47, 0.07, (1, 1, 1), (1, 0.87, 0.71), 0.12, 0.05, 0),
    "cloud": (157, 42, 0.38, 14, 0.58, 1, (0.92, 0.96, 1), (1, 0.97, 0.93), 0.31, 0.1, 0.08),
    "rain": (110, 31, 0.12, 17, 0.37, 1, (0.76, 0.85, 1), (0.94, 0.97, 1), 0.57, 1, 0.37),
    "after": (236, 18, 3.65, 2.3, 0.41, 0.46, (0.92, 0.97, 1), (1, 0.74, 0.54), 0.32, 0.89, 0.15),
    "dusk": (244, 7, 3.55, 2, 0.24, 0.13, (1, 0.63, 0.48), (1, 0.39, 0.15), 0.44, 0.32, 0.42),
    "blue": (272, 9, 0.3, 5, 0.147, 0.19, (0.36, 0.6, 1), (0.93, 0.55, 0.4), 0.92, 0.74, 0.74),
    "night": (126, 31, 0.15, 3, 0.044, 0.3, (0.26, 0.44, 0.89), (0.43, 0.64, 1), 1.32, 0.54, 1),
}


def apply(s, key, frame=None):
    def setv(obj, field, value):
        if frame is None:
            # A no-op RNA assignment still tags whole material graphs for
            # Cycles. Leave untouched graphs resident during the time lapse.
            old=getattr(obj,field)
            if isinstance(value,(float,int)):
                if abs(old-value)<1e-7:return
            elif all(abs(a-b)<1e-7 for a,b in zip(old,value)):
                return
        setattr(obj, field, value)
        if frame != None:
            obj.keyframe_insert(data_path=field, frame=frame)

    profile = key
    seasonal = key == "seasons"
    if seasonal:
        assert s.get("calendar")
        key = profile = "sun"
    if s.get("day_print") and key in ("dapple", "passage"):
        key = "sun"
    az, elev, power, angle, env, cloud, tint, light, ev, wet, night = presets[key]
    if key == "sun" and s.get("edition", 0) >= 18:
        env, angle, light = 0.613, 1.36, (1.0, 0.926, 0.819)
    if s.get("directional_dome"):
        from daylight import BALANCE, point_sky

        power, angle, env, cloud, ev = BALANCE[key]
        point_sky(s, az, setv)
    haze = None
    if s.get("typed_skies"):
        import radiance

        elev = radiance.point(s, key, az, elev, setv)
        if key in radiance.BALANCE:
            power, angle, env, tint, light, ev, haze, _ = radiance.BALANCE[key]
    if s.get("edition", 0) >= 67 and key == "sun":
        # One clear directional source, a cooler fill and less overcast dome.
        # All swatches, walkthroughs and cameras see the same side light.
        power, angle, env, cloud, ev = 6.64, 0.571, 0.625, 0.025, 0.08
        light, tint = (1, 0.904, 0.772), (0.861, 0.934, 1.0)
    if s.get("edition", 0) >= 68 and key == "sun":
        # Open shadow detail under the canopy while retaining the direct sun and sky contrast.
        power, env, ev = 6.27, .738, .136
    if s.get("day_print"):
        import clear_day

        clear_day.point(s, profile, setv)
        if key == "sun":
            power, angle, env, cloud, ev = clear_day.PROFILES[profile][0]
            if profile != "dapple":
                light, tint = clear_day.LIGHT, clear_day.TINT
    if s.get("calendar"):
        import seasons
        daylight = seasons.point(s,frame,setv,seasonal)
        if seasonal:
            az,elev,power,angle,env,cloud,ev,_,tint,light = daylight
            # The shared calendar drives meltwater on exposed materials.
            point_sky(s,az,setv)
    sun = s.objects["Sun"]
    a = radians(az)
    h = radians(elev)
    vec = Vector((sin(a) * cos(h), cos(a) * cos(h), sin(h)))
    setv(sun, "rotation_euler", (-vec).to_track_quat("-Z", "Y").to_euler())
    setv(sun.data, "color", light)
    setv(sun.data, "energy", power)
    setv(sun.data, "angle", radians(angle))
    tree = s.world.node_tree.nodes
    setv(tree["Cloud"].outputs[0], "default_value", cloud)
    setv(tree["Skylight"].inputs[1], "default_value", env)
    setv(tree["Tint"].inputs[2], "default_value", (*tint, 1.0))
    setv(s.view_settings, "exposure", ev)
    import bpy

    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        for label, val in [
            ("Wetness", wet),
            ("Lantern", 38.64 * night**3),
            ("Night light", night * (6.2 if mat.name == "lamp" else 0.46)),
        ]:
            n = mat.node_tree.nodes.get(label)
            if n:
                setv(n.outputs[0], "default_value", val)
    for data in bpy.data.lights:
        if data.name.startswith("Walklight"):
            setv(data, "energy", night * 225)
    if "Rain" in s.objects:
        for prop in ["hide_render", "hide_viewport"]:
            setv(s.objects["Rain"], prop, key != "rain")
        if key == "rain":
            s.objects["Rain"].constraints[0].target = s.camera
    from air import horizon, name

    if name in bpy.data.node_groups:
        color, depth = horizon[key]
        color = haze or color
        if seasonal:
            from phenology import year
            snow=year(seasons.time(s.frame_current if frame is None else frame))[0][4]
            color=tuple(a+(b-a)*snow for a,b in zip(color,(.641,.73,.828)))
            depth=depth/(1.+3.27*snow)
        nodes = bpy.data.node_groups[name].nodes
        setv(
            nodes["Extinction"].outputs[0],
            "default_value",
            -1.0 / (depth * (2.71 if key == "dusk" else 2.08)),
        )
        for n in [nodes, tree]:
            setv(n["Horizon"].inputs[0], "default_value", (*color, 1))
    for data in bpy.data.lights:
        if "day_power" in data:
            setv(data, "energy", data["day_power"] * (1 - 0.76 * night))
        if "peak" in data:
            setv(data, "energy", data["peak"] * night**1.8)
