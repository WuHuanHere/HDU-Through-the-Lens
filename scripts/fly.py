"""Install the already simulated folded cloth as native, cyclic shape keys."""

import numpy as np
from stride import repeat


def attach(s, src, data):
    name, duration = data["flag"]
    o = s.objects[name]
    me = o.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    o.shape_key_add(name="Wind", from_mix=False)
    keys = me.shape_keys
    keys.use_relative = False
    keys.key_blocks[0].interpolation = "KEY_LINEAR"
    for i, xyz in enumerate(src["flag_motion"]):
        target = o.shape_key_add(name=f"Gust {i + 1:02}", from_mix=False)
        target.data.foreach_set("co", (xyz - np.asarray(o.location, np.float32)).ravel())
        target.interpolation = "KEY_LINEAR"
    for key, frame in [(0, 1), (-1, duration + 1)]:
        keys.eval_time = keys.key_blocks[key].frame
        keys.keyframe_insert("eval_time", frame=frame)
    keys.animation_data.action.name = "五四广场 · 风"
    repeat(keys)
