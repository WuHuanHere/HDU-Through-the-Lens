"""Non-destructive assembly of the additional walking take and native score in the same scene."""

import json
import math
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
v = s["revision"]
out = root / "scenes" / (v + "-explore.blend")
if out.exists():
    raise FileExistsError(out)
data = json.loads((root / "scratch" / (v + "-west-camera.json")).read_text())
src = s.objects["Long walk"]
cam = src.copy()
cam.name = "West walk"
cam.data = src.data.copy()
cam.data.name = cam.name
cam.data.lens = 21
cam.animation_data_clear()
src.users_collection[0].objects.link(cam)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
for f, p, yaw, pitch in data:
    cam.location = p
    cam.rotation_euler = (math.pi / 2 + pitch, 0, yaw)
    for prop in ("location", "rotation_euler"):
        cam.keyframe_insert(prop, frame=26000 + f)
s["west_start"] = 26001
s["west_end"] = 26000 + data[-1][0]
s["geometry_version"] = v
s["revision"] = v + "-explore"
s.timeline_markers.new("South to stadium", frame=26001).camera = cam
for label, x, y in [
    ("湖边", 34, 64),
    ("问鼎广场", 37, 320),
    ("图书馆", 3, 510),
    ("体育馆", -207, 527),
    ("餐厅", -132, 679),
    ("田径场", -232, 737),
]:
    f, p, yaw, pitch = min(data, key=lambda row: (x - row[1][0]) ** 2 + (y - row[1][1]) ** 2)
    s.timeline_markers.new(label, frame=26000 + f)
notes = next(t for t in bpy.data.texts if t.name.startswith("00"))
notes.write(
    "\n26001–"
    + str(s["west_end"])
    + "  西线，南门到田径场。\n按 F3 搜索“行走导航”或 Walk Navigation 进入自由视角。\n"
)
seq = s.sequence_editor_create()
modern = s.get("edition", 0) >= 68
clips = [("过廊风", "through-01", 1, 1, 768, "01 Arrival")]
if "feature_start" in s and s.get("edition") != 67:
    clips.append(("湖面的一天", "through-02", 2, s["feature_start"], s["feature_end"], "F01 Dawn"))
if "flight_start" in s:
    sky = s.get("edition", 0) >= 70
    if sky:
        notes.write((root / "audio/through-sky/CREDITS.txt").read_text() + "\n")
    clips.append(
        (
            "逐光" if sky else "风起下沙",
            "through-sky" if sky else "through-rise" if modern else "through-flight",
            3 if modern else 2,
            s["flight_start"],
            s["flight_end"],
            "D01 Approach",
        )
    )
tracks = []
for title, folder, channel, first, last, cam in clips:
    path = root / "audio" / folder / "master.wav"
    strip = seq.strips.new_sound(title, str(path), channel, first)
    strip.sound.name = title + " · 48 kHz stereo"
    tracks.append((strip, path, first, last, cam))
    notes.write(
        f"音乐《{title}》位于序列编辑器第 {channel} 轨，{first}–{last} 帧，分轨目录 audio/{folder}。\n"
    )
s.render.use_sequencer = False
s.sync_mode = "AUDIO_SYNC"
bpy.ops.file.pack_all()
for strip, path, first, last, cam in tracks:
    assert strip.sound.packed_file and strip.sound.packed_file.data == path.read_bytes()
    strip.sound.filepath = "//../" + path.relative_to(root).as_posix()
    s.frame_set(first)
    assert s.camera.name == cam
    assert (
        round(strip.duration if hasattr(strip, "duration") else strip.frame_final_duration)
        == last - first + 1
    )
    print("SOUND", strip.name, first, last, strip.sound.filepath, flush=True)
assert (s.frame_start, s.frame_end) == (clips[-1][3], clips[-1][4])
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print("STUDIO", out, len(s.objects), s["west_end"])
