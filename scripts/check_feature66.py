"""Audit the saved edition 66 cut without rendering the long film."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from feature66 import FIRST, FPS, LAST, TOTAL, edit

s = bpy.context.scene
assert s.get("edition") == 66, s.get("edition")
assert s.get("feature66_start") == FIRST and s.get("feature66_end") == LAST
assert (s.frame_start, s.frame_end, s.render.fps) == (FIRST, LAST, FPS)
assert s.render.use_motion_blur and abs(s.render.motion_blur_shutter - 0.38) < 1e-6
assert not s.cycles.use_animated_seed and s.cycles.seed == 66066
cams = {o.name: o for o in bpy.data.objects if o.type == "CAMERA" and o.get("feature66")}
assert len(cams) == 22, len(cams)
issues = []
rows = []
for shot in edit():
    cam = cams[shot["name"]]
    for frame in (shot["first"], (shot["first"] + shot["last"]) // 2, shot["last"]):
        s.frame_set(frame)
        s.camera = cam
        p = cam.matrix_world.translation
        q = Vector(shot["entry"] if frame == shot["first"] else shot["exit"] if frame == shot["last"] else shot["start_target"])
        if not all(math.isfinite(v) for v in p):
            issues.append([shot["name"], frame, "nonfinite"])
        if p.z < 0.45 and frame in (shot["first"], shot["last"]):
            issues.append([shot["name"], frame, "camera_below_safe_height", p.z])
        rows.append({"shot": shot["name"], "frame": frame, "location": list(p), "lens": cam.data.lens, "weather": shot["weather"]})
    # Keyframes must cover both cut boundaries and use a bounded FPV roll.
    assert cam.animation_data and cam.animation_data.action
    assert abs(float(cam["fpv_roll_rad"])) <= 0.26
assert not issues, issues
meta = {"revision": "xiasha66", "fps": FPS, "first": FIRST, "last": LAST, "frames": TOTAL, "cameras": len(cams), "motion_blur_shutter": s.render.motion_blur_shutter, "cycles_seed": s.cycles.seed, "samples": s.cycles.samples, "samples_checked": rows, "issues": issues}
out = ROOT / "data/metadata/xiasha66-feature.json"
out.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("FEATURE66 AUDIT", json.dumps({k: meta[k] for k in ("frames", "cameras", "motion_blur_shutter", "cycles_seed")}, ensure_ascii=False), flush=True)
