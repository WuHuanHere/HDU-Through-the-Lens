"""Native shared morph actions and editable, continuous object actions. No playback scripts."""

import numpy as np


def repeat(block, offset=False):
    anim = block.animation_data
    for c in anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves:
        for p in c.keyframe_points:
            p.interpolation = "LINEAR"
        mod = c.modifiers.new("CYCLES")
        mod.mode_before = mod.mode_after = (
            "REPEAT_OFFSET" if offset and c.data_path == "rotation_euler" else "REPEAT"
        )


def install(s, src, data):
    warmed = set()
    for o in list(s.objects):
        key = o.get("walk_cycle")
        if not key:
            continue
        me = o.data
        if me not in warmed:
            warmed.add(me)
            me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
            o.shape_key_add(name="Contact", from_mix=False)
            keys = me.shape_keys
            keys.use_relative = False
            keys.key_blocks[0].interpolation = "KEY_LINEAR"
            a = src["cycle" + me.name.split(" ")[-1]]
            for j in range(len(a) + 1):
                pose = o.shape_key_add(name="Phase " + str(j + 1), from_mix=False)
                if j < len(a):
                    pose.data.foreach_set("co", a[j].ravel())
                pose.interpolation = "KEY_LINEAR"
            for frame in (1, 25):
                keys.eval_time = 0 if frame == 1 else keys.key_blocks[-1].frame
                keys.keyframe_insert("eval_time", frame=frame)
            repeat(keys)
        a = src[key]
        # Two knots suffice to create each channel. Use bulk loading for long loops.
        o.location.x = float(a[0, 1])
        o.location.y = float(a[0, 2])
        o.rotation_euler.z = float(a[0, 3])
        for i in (0, 1):
            o.keyframe_insert("location", index=i, frame=1)
        o.keyframe_insert("rotation_euler", index=2, frame=1)
        anim = o.animation_data
        anim.action.name = "步行 · " + o["place"] + " · " + key
        for c in anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves:
            c.keyframe_points.add(len(a) - 1)
            c.keyframe_points.foreach_set("co", a[:, [0, c.array_index + 1]].astype(np.float32).ravel())
            c.update()
        repeat(o, True)
    s["walkers"] = len(data["motions"])
    print("WALKERS", s["walkers"], len(warmed))
    assert len(warmed) == 8
    s.frame_set(1)
