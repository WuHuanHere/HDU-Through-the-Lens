"""Local listening and camera comparison room for the two 96-second cuts.

Forward and inverse maps stay within the same shot. When the old version
includes a trimmed tail, switching to Wind lands on the nearest kept frame.
No transcoding, online dependencies, or external requests.
"""

import argparse
import hashlib
import json
import re
import sys
import wave
from pathlib import Path
from urllib.parse import quote

import numpy as np
from wind_edit76 import (
    FILM,
    FIRST,
    FPS,
    MIX,
    SCENE,
    SCORE,
    SCORE_SHA,
    TOTAL,
    source_time,
    timeline,
)
from wind_sources76 import META, RELEASE, doc

OUT = Path("output")
PAGE = OUT / "HDU-wind-xiasha76.html"
OLD = OUT / "xiasha76-axis/campus-master.mp4"
TEMPLATE = Path("docs/wind76.html.in")
REC = META / "xiasha76-wind-room.json"
JS = Path("docs/wind76.js")
BEDS = (SCORE, SCORE.with_name("风起下沙-拟音.wav"))
EDITOR = Path("scenes/xiasha76-cut-wind.blend")
STORY = (
    (0, "南门", "钢琴与低弦从第一拍出发"),
    (16, "信义楼", "木管接起红砖楼前的旋律"),
    (20, "浅渠", "贴着水面，看三省问天靠近"),
    (34, "读书园", "留给林下的翻页声"),
    (40, "图书馆", "弧墙展开，停到门楣"),
    (48, "校内四季", "过问鼎广场，迎着初雪"),
    (58, "藤廊", "从树影穿到体育馆"),
    (66.25, "田径场", "入弯、蹬地、越肩一镜到底"),
    (76, "月雅湖", "让晚霞和木管慢慢落下"),
    (90, "夜归", "在灯下回望南门"),
)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def public_path(p):
    import os

    return quote(
        Path(os.path.relpath(p, OUT)).as_posix(), safe="/-_.", encoding="utf-8"
    )


def load_maps():
    links = []
    reverse = []
    cuts = []
    for t in timeline():
        start = t.origin["first"] - FIRST
        last = t.origin["last"] - FIRST
        values = [source_time(t, j) - FIRST for j in range(t.first, t.last + 1)]
        assert min(values) >= start - 1e-5 and max(values) <= last + 1e-5
        assert values == sorted(values)
        links.extend(round(v) for v in values)
        reverse.extend(
            t.start + min(range(len(values)), key=lambda k: abs(values[k] - j))
            for j in range(start, last + 1)
        )
        cuts.append(
            {
                "new": t.start,
                "old": start,
                "first": t.first,
                "camera": t.camera,
                "title": t.origin["section"],
                "stage": t.origin["name"],
            }
        )
    assert (
        len(links) == len(reverse) == TOTAL
        and links == sorted(links)
        and reverse == sorted(reverse)
    )
    assert links[1728] == 1722 and reverse[1722] == 1728 and links[1236] == 1236
    assert all(abs(reverse[j] - i) <= 1 for i, j in enumerate(links))
    return {"toOld": links, "toWind": reverse, "cuts": cuts}


def envelope(path):
    with wave.open(str(path)) as f:
        assert f.getparams()[:4] == (2, 2, 48000, 4608000)
        # 480 bins, 200 ms per bin. Accumulate in short blocks.
        values = []
        for _ in range(96):
            x = (
                np.frombuffer(f.readframes(48000), "<i2").reshape(5, -1).astype(float)
                / 32768
            )
            values.extend(np.sqrt(np.mean(x * x, axis=1)))
    ref = max(values)
    return "".join(
        f"M{i * 2 + 1} {30 - h}v{2 * h}"
        for i, rms in enumerate(values)
        for h in (max(1, round(28 * (rms / ref) ** 0.58)),)
    )


def sources():
    info = doc(META / "xiasha76-wind-print.json")
    flight = doc(META / "xiasha76-wind-flight.json")
    score = doc(META / "xiasha76-wind-score.json")
    new_editor = doc(META / "xiasha76-wind-editor.json")
    assert (
        info["scene_sha256"] == flight["scene_sha256"]
        and new_editor["film_sha256"] == info["sha256"]
    )
    assert (
        info["frames"] == TOTAL
        and info["distinct_decoded_frames"] == TOTAL
        and info["no_graphics"]
    )
    assert info["fps"] == FPS and info["mix_sha256"] == score["audio"][1]["sha256"]
    required = {
        FILM: info["sha256"],
        OLD: RELEASE,
        SCENE: flight["scene_sha256"],
        EDITOR: new_editor["blend_sha256"],
        SCORE: SCORE_SHA,
        MIX: info["mix_sha256"],
        BEDS[1]: score["audio"][2]["sha256"],
    }
    for p in [
        FILM.with_name("CREDITS.txt"),
        OLD.with_name("CREDITS.txt"),
        SCORE.with_suffix(".mp3"),
        Path("docs/BGM-RHYTHM-76-V03.md"),
        Path("docs/BGM-PLAN-76-V03.md"),
    ]:
        required[p] = sha(p)
    return required


def build():
    m = load_maps()
    m["paths"] = {"wind": public_path(FILM), "old": public_path(OLD)}
    m["chapters"] = [round(at * FPS) for at, _, _ in STORY]
    m["credits"] = {
        k: public_path(p.with_name("CREDITS.txt"))
        for k, p in (("wind", FILM), ("old", OLD))
    }
    chapters = []
    for k, (at, place, description) in enumerate(STORY):
        chapters.append(
            f'<button class="chapter" data-chapter="{k}"><time>{int(at // 60):02d}:{int(at % 60):02d}</time>'
            f"<span><b>{place}</b><small>{description}</small></span></button>"
        )
    keys = {
        "FILM": public_path(FILM),
        "MUSIC": public_path(SCORE),
        "MPTHREE": public_path(SCORE.with_suffix(".mp3")),
        "FOLEY": public_path(BEDS[1]),
        "MIX": public_path(MIX),
        "CHAPTERS": "".join(chapters),
        "ENVELOPE": envelope(SCORE),
        "EDIT": public_path(EDITOR),
        "STAGE": public_path(SCENE),
        "CREDITS": m["credits"]["wind"],
        "DATA": json.dumps(m, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
        "SCRIPT": JS.read_text(),
    }
    html = re.sub("@([A-Z]+)@", lambda match: keys[match[1]], TEMPLATE.read_text())
    assert not re.search(r"@[A-Z]+@|/home/|file:///|https?://", html)
    return html


def verify(write=False):
    pins = sources()
    for path, ref in pins.items():
        assert not path.is_symlink() and path.is_file() and sha(path) == ref, path
    html = build()
    if write:
        with PAGE.open("x") as f:
            f.write(html)
    assert not PAGE.is_symlink() and PAGE.read_text() == html
    record = {
        "file": str(PAGE),
        "sha256": sha(PAGE),
        "deps": {str(k): v for k, v in pins.items()},
        "maps_checked": TOTAL * 2,
        "cues": len(STORY),
    }
    if write:
        with REC.open("x") as f:
            f.write(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    assert doc(REC) == record
    print("WIND DESK VERIFIED", len(pins), record["sha256"])


if __name__ == "__main__":
    assert __debug__
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("write", "verify", "mock"))
    args = p.parse_args()
    if args.mode == "mock":
        sys.stdout.write(build())
    else:
        verify(args.mode == "write")
