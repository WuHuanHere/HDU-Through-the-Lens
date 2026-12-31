"""Frame and sample contract for the standalone UHD passage of Daybreak.

Only standard-library imports and the existing camera edit. Blender, the
workstation post process and a clean public checkout all use these numbers.
"""

from itertools import pairwise
from pathlib import Path

from daybreak_assets76 import META, MIX, MIX_SHA, STEMS
from daybreak_edit76 import FPS, OUT, TITLE, cues, timeline

CUTS = timeline()[12:19]
KEYS = tuple(t.key for t in CUTS)
START, END = CUTS[0].start, CUTS[-1].stop
COUNT = END - START
SIZE = (3840, 2160)
RATE, PER_FRAME = 48000, 2000
FADE = (1440, 4800)
NAME = TITLE + " · 从图书馆到月雅湖"
MOVIE = OUT / "向光跑去-从图书馆到月雅湖-4K.mp4"
EDIT_4K = Path("scenes/xiasha76-cut-daybreak-4k.blend")
PRINT_4K = META / "xiasha76-daybreak-4k.json"
REVIEW = META / "xiasha76-daybreak-4k-review.json"
EDITOR = META / "xiasha76-daybreak-4k-editor.json"
WORK = Path("scratch/xiasha76-daybreak-4k")
AUDIO = tuple(
    (label, path, reference, path.with_stem(path.stem + "-4K"))
    for label, path, reference in (
        *STEMS,
        ("放映混音", MIX, MIX_SHA),
    )
)
WINDOW = (START * PER_FRAME, END * PER_FRAME)
CUES = {
    name: frame - START + 1 for name, frame in cues().items() if START <= frame < END
}


def layout():
    """All frame columns are 1-based inclusive. Audio is 0-based half-open."""
    assert KEYS == ("D12", "D13", "D14", "H15", "W16", "D17", "D18")
    assert (START, END, COUNT, FPS) == (1105, 1969, 864, 24)
    assert WINDOW == (2210000, 3938000) and PER_FRAME * FPS == RATE
    assert [CUES[k] for k in ("穿柱", "蹬地", "越肩")] == [133, 595, 625]
    assert sum(t.size for t in CUTS) == COUNT
    assert all(a.stop == b.start for a, b in pairwise(CUTS))
    assert CUTS[4].last - CUTS[5].first + 1 == 30
    return [
        {
            "key": t.key,
            "camera": t.camera,
            "section": t.section,
            "weather": t.light,
            "stage": [t.first, t.last],
            "edit_1based": [t.start + 1, t.stop],
            "excerpt_1based": [t.start + 1 - START, t.stop - START],
            "frames": t.size,
            "audio_samples_half_open": [t.start * PER_FRAME, t.stop * PER_FRAME],
            "shadow_gain": 0.51 if t.key == "H15" else None,
        }
        for t in CUTS
    ]
