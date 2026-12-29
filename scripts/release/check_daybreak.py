"""Open one portable Daybreak VSE in Blender, with no private production records.

Run after restoring daybreak-edit. The PNG variant has a structural check only
unless the supplied source frames are present. Never write to the .blend.
"""

import hashlib
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from daybreak_assets76 import STEMS
from daybreak_edit76 import FILM, FPS, TOTAL, cues, timeline


def check():
    path = Path(bpy.data.filepath).resolve()
    assert path.parent.name == "scenes"
    root = path.parent.parent
    s = bpy.context.scene
    frames = s["daybreak_mode"] == "frames"
    assert s["daybreak_mode"] in {"frames", "movie"}
    name = "xiasha76-cut-daybreak" + ("-frames" if frames else "") + ".blend"
    assert name == path.name
    assert (s.frame_start, s.frame_end, s.render.fps, s.render.fps_base) == (
        1,
        TOTAL,
        FPS,
        1,
    )
    assert (
        s.render.resolution_x,
        s.render.resolution_y,
        s.render.resolution_percentage,
    ) == (1920, 1080, 100)
    assert not s.render.use_stamp and s.render.use_sequencer
    assert not any(t.use_module for t in bpy.data.texts)
    seq = s.sequence_editor
    assert len(seq.strips) == (27 if frames else 24)
    assert not any(x.mute for x in seq.strips)
    assert not any(seq.channels[i].mute for i in range(1, 5))
    for i, (name, stem, digest) in enumerate(STEMS, 1):
        strip = seq.strips[name]
        assert strip.type == "SOUND" and strip.channel == i
        assert (strip.duration, strip.content_start, strip.volume) == (TOTAL, 1, 1)
        assert strip.sound.filepath == "//../" + stem.as_posix()
        assert hashlib.sha256(strip.sound.packed_file.data).hexdigest() == digest
    clips = sorted(
        (q for q in seq.strips if q.channel == 3),
        key=lambda q: q.content_start + q.left_handle_offset,
    )
    assert len(clips) == 22
    missing = 0
    markers = {m.name: m.frame for m in s.timeline_markers}
    for cue in ("穿柱", "蹬地", "越肩"):
        assert markers[cue] == cues()[cue] + 1
    for t, strip in zip(timeline(), clips, strict=True):
        assert strip.name == t.key + " · " + t.section
        assert (
            strip.duration == t.size
            and strip.content_start + strip.left_handle_offset == t.start + 1
        )
        assert markers[strip.name] == t.start + 1
        assert (
            not strip.use_reverse_frames
            and strip.strobe == 1
            and not strip.retiming_keys
        )
        if frames:
            assert strip.type == "IMAGE" and strip.directory.startswith("//../renders/")
            folder = Path(bpy.path.abspath(strip.directory)).resolve()
            assert folder.is_relative_to(root / "renders")
            assert [e.filename for e in strip.elements] == [
                f"{i:05d}.png" for i in range(t.first, t.last + 1)
            ]
            missing += sum(not (folder / e.filename).is_file() for e in strip.elements)
            if t.key in ("W06", "D08", "H15"):
                assert seq.strips["树荫 · " + t.key].input_1 == strip
        else:
            assert strip.type == "MOVIE" and strip.filepath == "//../" + FILM.as_posix()
            assert (
                Path(bpy.path.abspath(strip.filepath)).resolve(strict=True)
                == root / FILM
            )
            assert strip.content_duration == TOTAL
    if missing:
        print("Structural check only. PNGs not supplied:", missing)
    print(
        "DAYBREAK PORTABLE VSE",
        path.name,
        len(clips),
        "cuts",
        TOTAL,
        "frames, both audio streams verified",
    )


if __name__ == "__main__":
    assert __debug__
    check()
