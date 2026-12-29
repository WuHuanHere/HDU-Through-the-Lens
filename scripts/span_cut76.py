"""Eight editable, unretimed UHD strips, one independent lossless stereo bed.

Creation and sampling run in Blender. Compare the reopened timeline with a
separate decoder in the external Python interpreter. The saved file needs
only a relative link to the released 4K movie. Audio is embedded.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import axis_edit
from campus_edit import FPS, LAUNCH
from sky_credits import credit_text

VIDEO = Path("output/xiasha76-axis/library-to-lake-4k.mp4")
BLEND = Path("scenes/xiasha76-cut-4k.blend")
MEDIA = Path("data/metadata/xiasha76-span.json")
RECORD = Path("data/metadata/xiasha76-span-editor.json")
BASE = Path("scratch/xiasha76-span")
MASTER = Path("audio/through-sky/master.wav")
MIX = BASE / "cut-mix.wav"
SAMPLES = BASE / "cut-stills"
SIZE = (3840, 2160)
NAMES = (
    "图书馆",
    "门楣",
    "三省问天 · 四季",
    "文一苑",
    "藤廊",
    "体育馆",
    "起跑与越肩",
    "月雅湖",
)
SHOTS = tuple(axis_edit.edit())[10:18]
START = SHOTS[0]["first"]
END = SHOTS[-1]["last"]
COUNT = END - START + 1
BEATS = {57237: "穿柱", LAUNCH: "起跑", 57723: "越肩"}
UNPACK = "//library-to-lake-48k.wav"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def title(i):
    return f"D{i + 11:02}　{NAMES[i]}"


def position(f):
    if not START <= f <= END:
        raise ValueError(f)
    return f - START + 1


def markers():
    starts = {title(i): position(s["first"]) for i, s in enumerate(SHOTS)}
    return {**starts, **{name: position(k) for k, name in BEATS.items()}}


def points():
    values = set(BEATS)
    for s in SHOTS:
        a, b = s["first"], s["last"]
        values.update((a, (a + b) // 2, b))
    return sorted(values)


def media():
    rec = json.loads(MEDIA.read_bytes())
    assert rec["revision"] == "xiasha76" and rec["no_graphics"]
    assert rec["range"] == [START, END] and tuple(rec["size"]) == SIZE
    assert rec["fps"] == FPS == 24 and rec["native"]["frames"] == COUNT == 984
    assert rec["video"] == str(VIDEO) and rec["sha256"] == sha(VIDEO)
    assert rec["stream"]["score_sha256"] == sha(MASTER)
    return rec


def verify_wave(path):
    with wave.open(str(path), "rb") as audio:
        assert (audio.getnchannels(), audio.getsampwidth()) == (2, 3)
        assert audio.getframerate() == 48000 and audio.getnframes() == COUNT * 2000
        assert len(audio.readframes(COUNT * 2000)) == COUNT * 12000
    return sha(path)


def mix():
    from span_join76 import trim

    media()
    if MIX.exists() or MIX.is_symlink():
        raise FileExistsError(MIX)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-xerror",
            "-i",
            str(MASTER),
            "-map",
            "0:a:0",
            "-map_metadata",
            "-1",
            "-filter_threads",
            "1",
            "-af",
            trim(START, COUNT),
            "-c:a",
            "pcm_s24le",
            "-bitexact",
            str(MIX),
        ],
        check=True,
    )
    print("TRIMMED PCM", verify_wave(MIX))


def create():
    import bpy
    import cutting_room as room

    if BLEND.exists() or BLEND.is_symlink():
        raise FileExistsError(BLEND)
    proof = media()
    scene, seq = room.initialise(SIZE[0], COUNT)
    scene.name = "逐光 · 图书馆到月雅湖 · 4K"
    scene.render.filepath = "//../output/4k-workprint-"
    scene["revision"] = "xiasha76"
    scene["sky_scene_sha256"] = proof["scene_sha256"]
    scene["sky_source_sha256"] = proof["sha256"]
    scene["sky_offset"] = START - 1
    scene["sky_rate"] = 120
    scene["mix_sha256"] = verify_wave(MIX)
    seq.channels[2].name = "逐光 · 八镜 4K"
    sound = seq.strips.new_sound("逐光 · 41 秒混音", str(MIX.resolve()), 1, 1)
    sound.sound.name = "逐光 · 48 kHz · 24 bit"
    sound.select = False
    sound.color_tag = "COLOR_04"
    assert sound.duration == COUNT
    bpy.ops.file.pack_all()
    assert sound.sound.packed_file.data == MIX.read_bytes()
    sound.sound.filepath = UNPACK
    notes = bpy.data.texts.new("00 · 剪辑说明与署名")
    notes.write(
        "逐光　/　图书馆到月雅湖　/　3840 × 2160　24 fps　41 秒\n"
        "本片段为全长影片第 41 至 82 秒。时间线加 56984 对应三维工程帧号。\n"
        "第 1 轨内嵌 24 位 WAV。第 2 轨为连续片中的八段画面。上方两轨留给后期。\n"
        "按 Home 看全片。请保留 output 下连续片的路径。剪辑前请另存副本。\n"
        "源片已压缩。声音来自同段混音的无损裁切，片首和片尾分别有 30 和 100 毫秒淡变。\n\n"
    )
    for i, shot in enumerate(SHOTS):
        a, b = shot["first"], shot["last"]
        strip = room.picture(
            seq,
            a,
            b,
            COUNT,
            title(i),
            BLEND.parent,
            movie=VIDEO.resolve(),
            original=START,
        )
        strip.color_tag = "COLOR_" + ("05", "05", "04", "04", "04", "01", "01", "06")[i]
        notes.write(f"{position(a):03}–{position(b):03}　{a}–{b}　{title(i)}\n")
    notes.write("\n" + credit_text())
    for name, f in markers().items():
        scene.timeline_markers.new(name, frame=f)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(BLEND.absolute()), compress=True, relative_remap=False
    )
    print("SAVED 4K EDIT", BLEND, sha(BLEND))


def inspect(sample=False):
    import bpy
    import cutting_room as room

    proof = media()
    assert (
        Path(bpy.data.filepath).resolve() == BLEND.resolve() and not BLEND.is_symlink()
    )
    s = bpy.context.scene
    assert s["revision"] == "xiasha76" and s["sky_offset"] == START - 1
    assert s["sky_source_sha256"] == proof["sha256"]
    assert s["sky_scene_sha256"] == proof["scene_sha256"]
    assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (
        1,
        COUNT,
        FPS,
        1,
    )
    assert (s.render.resolution_x, s.render.resolution_y) == SIZE
    assert s.render.resolution_percentage == 100 and s.render.use_sequencer
    assert not s.render.use_stamp and not s.render.use_compositing
    assert (
        s.view_settings.view_transform == "Standard" and s.view_settings.exposure == 0
    )
    assert not any(t.use_module for t in bpy.data.texts)
    assert any(credit_text() in t.as_string() for t in bpy.data.texts)
    assert {m.name: m.frame for m in s.timeline_markers} == markers()
    strips = list(s.sequence_editor.strips)
    assert len(strips) == 9 and not any(x.mute for x in strips)
    (sound,) = [x for x in strips if x.type == "SOUND"]
    assert sound.channel == 1 and sound.duration == COUNT and sound.content_start == 1
    assert not sound.left_handle_offset and sound.volume == 1
    assert sound.sound.filepath == UNPACK
    mix_sha = hashlib.sha256(sound.sound.packed_file.data).hexdigest()
    assert mix_sha == s["mix_sha256"]
    for i, shot in enumerate(SHOTS):
        (strip,) = [x for x in strips if x.name == title(i)]
        assert strip.channel == 2 and strip.type == "MOVIE"
        assert strip.content_start == 1 and strip.content_duration == COUNT
        assert strip.filepath == room.relative(VIDEO.resolve(), BLEND.parent)
        assert (
            Path(bpy.path.abspath(strip.filepath)).resolve(strict=True)
            == VIDEO.resolve()
        )
        assert strip.left_handle_offset == shot["first"] - START
        assert strip.right_handle_offset == END - shot["last"]
        assert strip.duration == shot["last"] - shot["first"] + 1
        assert (
            strip.colorspace_settings.name == "sRGB" and strip.blend_type == "REPLACE"
        )
        assert strip.transform.scale_x == strip.transform.scale_y == 1
    if sample:
        assert mix_sha == verify_wave(MIX)
        SAMPLES.mkdir()
        s.render.image_settings.media_type = "IMAGE"
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.color_mode = "RGB"
        s.render.image_settings.color_depth = "8"
        s.render.image_settings.compression = 12
        for f in points():
            s.frame_set(position(f))
            s.render.filepath = str((SAMPLES / f"{f}.png").absolute())
            bpy.ops.render.render(write_still=True)
        (SAMPLES / "reopened.json").write_text(
            json.dumps(
                {
                    "blend_sha256": sha(BLEND),
                    "mix_sha256": mix_sha,
                    "images": {str(f): sha(SAMPLES / f"{f}.png") for f in points()},
                },
                indent=1,
            )
        )
    else:
        assert mix_sha == check()["mix_sha256"]
    print("REOPENED NATIVE EDIT", len(strips), len(markers()), COUNT, mix_sha)


def aligned(images):
    import inspect_edit
    import numpy as np

    command = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(VIDEO),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "scale=480:270:flags=area:in_color_matrix=bt709:in_range=limited:out_range=full,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    wanted = {
        j for i in points() for j in range(max(i - 1, START), min(i + 1, END) + 1)
    }
    nearby = {}
    size = 270 * 480 * 3
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        try:
            for f in range(START, END + 1):
                block = proc.stdout.read(size)
                if len(block) != size:
                    raise ValueError(f"Short decode at {f}")
                if f in wanted:
                    nearby[f] = np.frombuffer(block, "u1").reshape(270, 480, 3)
            assert not proc.stdout.read(1) and proc.wait() == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
    rows = []
    for f in points():
        path = SAMPLES / f"{f}.png"
        inspect_edit.native(path, SIZE)
        frame = inspect_edit.sample(path, images[str(f)])
        errors = {
            k: inspect_edit.difference(frame, nearby[k])
            for k in (f - 1, f, f + 1)
            if k in nearby
        }
        centre = errors.pop(f)
        other = min(errors.values())
        if centre >= min(other, 5.0):
            raise ValueError(("Check cut and colour conversion", f, centre, errors))
        rows.append({"frame": f, "mae": centre, "nearest_other": other})
    return rows


def fixed():
    return {
        "revision": "xiasha76",
        "blend": str(BLEND),
        "blend_sha256": sha(BLEND),
        "video_sha256": media()["sha256"],
        "score_sha256": sha(MASTER),
        "size": list(SIZE),
        "frames": COUNT,
        "shots": len(SHOTS),
        "markers": markers(),
        "range": [START, END],
        "scripts": {
            name: sha(Path("scripts") / f"{name}.py")
            for name in ("span_cut76", "span_join76", "cutting_room", "inspect_edit")
        },
        "test": "Reopen the 4K timeline. Compare every head, middle and tail plus three movement cues with the matching and adjacent movie frames at RGB 480x270.",
    }


def check():
    data = json.loads(RECORD.read_bytes())
    assert fixed().items() <= data.items()
    assert len(data["mix_sha256"]) == 64
    assert set(data["images"]) == set(map(str, points()))
    assert [r["frame"] for r in data["errors"]] == points()
    assert all(
        0 <= row["mae"] < min(row["nearest_other"], 5.0) for row in data["errors"]
    )
    return data


def record():
    row = json.loads((SAMPLES / "reopened.json").read_bytes())
    assert row["blend_sha256"] == sha(BLEND) and row["mix_sha256"] == verify_wave(MIX)
    results = {**fixed(), **row, "errors": aligned(row["images"])}
    with RECORD.open("x") as file:
        json.dump(results, file, indent=1, ensure_ascii=False, allow_nan=False)
        file.write("\n")
    assert check() == results
    print("4K VSE MATCHED", len(results["errors"]))


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run checked Python in the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "action", choices=("mix", "create", "sample", "inspect", "record", "check")
    )
    args = cli.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    )
    if args.action == "check":
        print("VERIFIED", BLEND, check()["blend_sha256"])
    elif args.action == "inspect":
        inspect()
    elif args.action == "sample":
        inspect(True)
    elif args.action == "record":
        record()
    elif args.action == "create":
        create()
    else:
        mix()
