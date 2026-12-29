"""Media contract shared by system Python and Blender, with no optional imports."""

from pathlib import Path

from daybreak_edit76 import OUT

META = Path("data/metadata")
FLIGHT = META / "xiasha76-daybreak-b-flight.json"
MUSIC = OUT / "向光跑去-演奏版.wav"
EFFECTS = OUT / "向光跑去-拟音-B.wav"
MIX = OUT / "向光跑去-放映混音-B.wav"
CREDITS = OUT / "CREDITS.txt"
MUSIC_SHA = "b0b405a5e88b131e9e0942f47b49fc6601b207037ffb86aa7cb34e3921b6a1be"
MIX_SHA = "d7f0a3c11a255cf646b979ede5c6b3e33b8566f6da0d8df2a753f5ab0ac4db01"
STEMS = (
    ("音乐 · 向光跑去", MUSIC, MUSIC_SHA),
    (
        "拟音 · 校园与脚步",
        EFFECTS,
        "9bb917557e4f441e1da1ec4b720af401782e2bc92bf13d8b4262736ceb7c16d4",
    ),
)
RAW = Path("renders/xiasha76-daybreak-1920")
POST = Path("renders/xiasha76-daybreak-post-1920")
PILOT = Path("scratch/xiasha76-daybreak-preview")
EDIT = META / "xiasha76-daybreak-edl.json"
PRINT = META / "xiasha76-daybreak-print.json"
