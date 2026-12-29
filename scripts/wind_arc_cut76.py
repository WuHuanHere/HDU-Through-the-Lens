"""Re-edit the native Wind excerpt with two independent, packed 24-bit stems."""

import hashlib
import json
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import wind_cut76 as hd
from wind_edit76 import FILM, FPS, cues, timeline

MOVIE = FILM.with_name("风起下沙-门楣到月雅湖-4K.mp4")
BLEND = Path("scenes/xiasha76-cut-wind-4k.blend")
REPORT = hd.META / "xiasha76-wind-arc-editor.json"
MEDIA = hd.META / "xiasha76-wind-arc.json"
BASE = Path("scratch/xiasha76-wind-arc")
STILLS = BASE / "vse"
STEMS = (BASE / "wind-4k-score.wav", BASE / "wind-4k-fx.wav")
SIZE = (3840, 2160)
SHOTS = timeline()[11:18]
START, END = SHOTS[0].start, SHOTS[-1].stop
COUNT = END - START


def sha(p):
    assert p.resolve() == ROOT / p and not p.is_symlink()
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def markers():
    marks = {hd.marker(t): t.start - START + 1 for t in SHOTS}
    for name, idx in cues().items():
        f = idx - START + 1
        if 1 <= f <= COUNT and f not in marks.values():
            marks[name] = f
    return marks


def positions():
    return [n - START for n in hd.stops() if START <= n < END]


def media():
    rec = json.loads(MEDIA.read_bytes())
    assert rec["sha256"] == sha(MOVIE)
    assert (rec["frames"], rec["size"], rec["fps"]) == (864, list(SIZE), 24)
    assert rec["window_frames_0based_half_open"] == [START, END]
    assert rec["edl_sha256"] == sha(hd.DECISIONS)
    assert rec["credits_sha256"] == sha(hd.ART)
    for t, item in zip(SHOTS, rec["shots"], strict=True):
        assert item["camera"] == t.camera and item["stage"] == [t.first, t.last]
        assert item["local"] == [t.start - START + 1, t.stop - START]
    return rec


def trim_stems():
    import numpy as np
    import wind_arc76 as arc

    assert arc.VIDEO == MOVIE and arc.TAGS == SHOTS and arc.RECORD == MEDIA
    assert arc.WORK == BASE and COUNT == 864
    BASE.mkdir(exist_ok=True)
    inputs = hd.sound_inputs()
    for (_, src, h), path in zip(inputs, STEMS, strict=True):
        assert sha(src) == h
        if not path.exists():
            subprocess.run(
                arc.FF
                + [
                    "-i",
                    str(src),
                    "-map",
                    "0:a:0",
                    "-af",
                    arc.trim(),
                    "-ar",
                    "48000",
                    "-c:a",
                    "pcm_s24le",
                    "-map_metadata",
                    "-1",
                    str(path),
                ],
                check=True,
            )
        with wave.open(str(path)) as f:
            assert f.getparams()[:4] == (2, 3, 48000, COUNT * 2000)
        print(path, sha(path))

    def read(p, trim=False):
        opt = ["-af", arc.trim()] if trim else []
        audio = subprocess.check_output(
            arc.FF + ["-i", str(p), "-map", "0:a:0", *opt, "-f", "s32le", "-"]
        )
        return np.frombuffer(audio, "<i4").astype("i8") >> 8

    x, y = [read(f) for f in STEMS]
    z = read(arc.MIX, True)
    assert len(x) == len(y) == len(z) == COUNT * 4000
    delta = int(np.abs(x + y - z).max())
    assert delta <= 2
    print("STEM SUM", len(x) // 2, "samples each, maximum 24-bit error", delta)


def create():
    import bpy
    import cutting_room as room

    rec = media()
    assert not BLEND.exists() and not BLEND.is_symlink()
    scene, seq = room.initialise(3840, COUNT)
    scene.name = "风起下沙 · 36 秒原生 4K"
    scene.render.filepath = "//../output/wind-4k-workprint-"
    scene.render.dither_intensity = 0
    scene["wind_offset"] = START
    scene["wind_movie_sha256"] = rec["sha256"]
    for i, title in enumerate((hd.MUSIC, hd.EFFECTS, "36 秒 · 七镜", "可选 · 文字"), 1):
        seq.channels[i].name = title
    notes = bpy.data.texts.new(hd.NOTES)
    notes.write(
        "风起下沙　/　门楣到月雅湖　/　36 秒　3840 × 2160　24 fps\n"
        "本片帧号加 1104 即为《风起下沙》正片的剪辑帧号。校园时间请看下表，注意区分 W16 与 D16。\n"
        "第 1 轨配乐，第 2 轨校园声。分别嵌入无损 24 位 WAV，只有整段开头和结尾有短淡变。\n"
        "第 3 轨引用同目录结构下的 4K 放映画面。另存副本后剪辑，保留相对路径。\n\n"
    )
    for t in SHOTS:
        strip = room.picture(
            seq,
            t.start,
            t.stop - 1,
            COUNT,
            hd.marker(t),
            BLEND.parent,
            movie=MOVIE.resolve(),
            original=START,
        )
        strip.channel = 3
        strip.color_tag = "COLOR_03" if t.number == 16 else "COLOR_05"
        notes.write(
            f"{t.start - START + 1:03}–{t.stop - START:03}　{t.first}–{t.last}　{hd.marker(t)}\n"
        )
    notes.write("\n" + hd.ART.read_text())
    for name, idx in markers().items():
        scene.timeline_markers.new(name, frame=idx)
    for i, (name, p) in enumerate(zip((hd.MUSIC, hd.EFFECTS), STEMS, strict=True), 1):
        sound = seq.strips.new_sound(name, str(p.resolve()), i, 1)
        sound.sound.name = name
        sound.select = False
        assert sound.duration == COUNT
        scene[f"stem{i}"] = sha(p)
    bpy.ops.file.pack_all()
    for name, p in zip((hd.MUSIC, hd.EFFECTS), STEMS, strict=True):
        sound = seq.strips[name].sound
        assert sound.packed_file.data == p.read_bytes()
        sound.filepath = "//" + p.name
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(BLEND.resolve()), compress=True, relative_remap=False
    )
    print("WIND ARC CUT", sha(BLEND))


def inspect(sample):
    import bpy
    import cutting_room as room

    rec = media()
    s = bpy.context.scene
    seq = s.sequence_editor
    assert Path(bpy.data.filepath).resolve() == BLEND.resolve()
    assert (
        s.frame_start,
        s.frame_end,
        s.frame_current,
        s.render.fps,
        s.render.fps_base,
    ) == (1, COUNT, 1, FPS, 1)
    assert (
        s.render.resolution_x,
        s.render.resolution_y,
        s.render.resolution_percentage,
    ) == (*SIZE, 100)
    assert (
        s.render.use_sequencer
        and not s.render.use_stamp
        and not s.render.use_compositing
    )
    assert (
        s.view_settings.view_transform == "Standard" and not s.render.dither_intensity
    )
    assert s["wind_movie_sha256"] == rec["sha256"] and s["wind_offset"] == START
    assert hd.ART.read_text() in bpy.data.texts[hd.NOTES].as_string()
    assert not any(n.use_module for n in bpy.data.texts)
    assert len(seq.strips) == 9 and not any(strip.mute for strip in seq.strips)
    assert {m.name: m.frame for m in s.timeline_markers} == markers()
    for i, (name, path) in enumerate(
        zip((hd.MUSIC, hd.EFFECTS), STEMS, strict=True), 1
    ):
        strip = seq.strips[name]
        assert strip.channel == i and strip.type == "SOUND" and strip.volume == 1
        assert strip.duration == COUNT and strip.content_start == 1
        assert strip.sound.filepath == "//" + path.name
        assert hashlib.sha256(strip.sound.packed_file.data).hexdigest() == s[f"stem{i}"]
    for t in SHOTS:
        strip = seq.strips[hd.marker(t)]
        assert strip.type == "MOVIE" and strip.channel == 3 and strip.duration == t.size
        assert strip.filepath == room.relative(MOVIE.resolve(), BLEND.parent)
        assert strip.content_start == 1 and strip.left_handle_offset == t.start - START
        assert strip.content_duration == COUNT and not strip.use_reverse_frames
        assert strip.right_handle_offset == END - t.stop and not strip.modifiers
        assert (
            strip.colorspace_settings.name == "sRGB" and strip.blend_type == "REPLACE"
        )
    if not sample:
        proof = check()
        assert proof["stems"] == [s["stem1"], s["stem2"]]
        return
    STILLS.mkdir()
    s.render.image_settings.media_type = "IMAGE"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 10
    for i in positions():
        dest = STILLS / f"{i + 1}.png"
        s.frame_set(i + 1)
        s.render.filepath = str(dest.resolve())
        assert (
            bpy.ops.render.render(write_still=True) == {"FINISHED"} and dest.is_file()
        )
    print("SAMPLED", len(positions()))


def fixed():
    return {
        "video_sha256": media()["sha256"],
        "blend_sha256": sha(BLEND),
        "frames": COUNT,
        "shots": len(SHOTS),
        "offset": START,
        "markers": markers(),
    }


def check():
    proof = json.loads(REPORT.read_bytes())
    assert fixed().items() <= proof.items()
    assert [r["edit_frame"] for r in proof["samples"]] == [i + 1 for i in positions()]
    assert all(r["mae"] < min(r["nearest_other"], 5.0) for r in proof["samples"])
    print("WIND ARC CUT VERIFIED", len(positions()), proof["blend_sha256"])
    return proof


def record():
    report = fixed()
    report["stems"] = [sha(p) for p in STEMS]
    report["samples"] = hd.check_picture(MOVIE, SIZE, COUNT, STILLS, positions())
    with REPORT.open("x") as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    check()


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    assert len(args) == 1
    task = args[0]
    if task in ("sample", "inspect"):
        inspect(task == "sample")
    else:
        {"trim": trim_stems, "create": create, "record": record, "check": check}[task]()
