"""Build the offline screening and rhythm desk for the Daybreak B cut.

The video remains clean. Chapter labels and beat notes live beside the player,
so the page can be used to review timing without altering the rendered frames.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

from daybreak_edit76 import FILM, FPS, TOTAL, cues, timeline
from daybreak_assets76 import MIX, MUSIC
from daybreak_sources76 import sha

ROOT = Path.cwd()
OUT = Path("output")
PAGE = OUT / "HDU-daybreak-xiasha76.html"
TEMPLATE = Path("docs/daybreak76.html.in")
SCORE_META = Path("data/metadata/xiasha76-daybreak-score.json")


def rel(path: Path) -> str:
    return quote(Path(path).relative_to(OUT).as_posix(), safe="/-._")


def build() -> str:
    score = json.loads(SCORE_META.read_text(encoding="utf-8"))
    rows = []
    cue_map = cues()
    for take in timeline():
        frame = take.start
        note = take.section
        rows.append({
            "key": take.key,
            "label": note,
            "camera": take.camera,
            "start": take.start,
            "stop": take.stop,
            "stage": [take.first, take.last],
            "seconds": round(take.start / FPS, 3),
            "cue": [k for k, v in cue_map.items() if take.start <= v < take.stop],
        })
    data = {
        "fps": FPS,
        "total": TOTAL,
        "film": rel(FILM),
        "mix": rel(MIX),
        "score": rel(MUSIC),
        "chapters": rows,
        "actions": {k: v for k, v in cue_map.items() if k in {"穿柱", "蹬地", "越肩"}},
        "cuts": score["timing"]["cuts"],
    }
    html = TEMPLATE.read_text(encoding="utf-8")
    values = {
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        "FILM": data["film"],
        "MIX": data["mix"],
        "SCORE": data["score"],
    }
    html = re.sub(r"@([A-Z]+)@", lambda m: values[m.group(1)], html)
    assert "@DATA@" not in html and not re.search(r"/home/|file:///|https?://", html)
    return html


def verify(write: bool = False) -> None:
    html = build()
    if write:
        if PAGE.exists() or PAGE.is_symlink():
            raise FileExistsError(PAGE)
        PAGE.write_text(html, encoding="utf-8")
    assert PAGE.is_file() and not PAGE.is_symlink() and PAGE.read_text(encoding="utf-8") == html
    print("DAYBREAK DESK VERIFIED", PAGE, sha(PAGE), len(timeline()))


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("write", "verify"))
    opt = p.parse_args()
    verify(opt.mode == "write")
