"""Native, clamped shape-key actions. No frame handler or driver."""


def install(scene, src, data):
    cast = {o["attention"]: o for o in scene.objects if o.get("attention")}
    assert len(cast) == len(data["visitors"])
    for key, period, delay, speaks in data["visitors"]:
        o = cast[key]
        o.shape_key_add(name="等候", from_mix=False)
        pose = o.shape_key_add(name="交谈" if speaks else "点头", from_mix=False)
        target = src[key]
        assert target.shape == (len(pose.data), 3)
        pose.data.foreach_set("co", target.ravel())
        # Unequal rests before and after the emphatic gesture. The smooth
        # tangents at each endpoint keep the repeat seamless for a shutter.
        beats = [
            (0, 0.0),
            (0.13, 0.0),
            (0.33, 0.67),
            (0.44, 0.31),
            (0.59, 1.0),
            (0.81, 0.0),
            (1, 0.0),
        ]
        if not speaks:
            beats = [
                (0, 0.0),
                (0.38, 0.0),
                (0.50, 1.0),
                (0.61, 0.25),
                (0.69, 0.76),
                (0.83, 0.0),
                (1, 0.0),
            ]
        for t, value in beats:
            pose.value = value
            pose.keyframe_insert("value", frame=1 - delay + round(t * period))
        anim = o.data.shape_keys.animation_data
        anim.action.name = "门厅 · " + pose.name + " · " + o.name
        (f,) = anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
        for p in f.keyframe_points:
            p.interpolation = "BEZIER"
            p.handle_left_type = p.handle_right_type = "AUTO_CLAMPED"
        f.modifiers.new("CYCLES")
        f.update()
        o["attention_period"] = period
    scene["landing_visitors"] = len(cast)
    scene.frame_set(scene.frame_current)
