"""Build a fully local screening page from the verified Daybreak B print.

The player is separate from the reading aids. Miniatures are taken from
the encoded film. No source frame is exported to the public documentation.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from urllib.parse import quote

import numpy as np
from bgm_timing76 import pcm24
from daybreak_assets76 import CREDITS, EDIT, EFFECTS, MIX, MUSIC, PRINT, STEMS
from daybreak_edit76 import FILM, FPS, TOTAL, cues, timeline
from daybreak_sources76 import SCORE, doc, sha

OUT = Path("output")
PAGE = OUT / "HDU-daybreak-xiasha76.html"
TEMPLATE = Path("docs/daybreak76.html.in")
SCRIPT = Path("docs/daybreak76.js")


def rel(path: Path) -> str:
    return quote(Path(path).relative_to(OUT).as_posix(), safe="/-._")


def waveform():
    """Music RMS per 1/6 s (four film frames), using the actual stereo master."""
    values = []
    with wave.open(str(MUSIC)) as w:
        assert w.getparams()[:4] == (2, 3, 48000, 48000 * TOTAL // FPS)
        for _ in range(TOTAL // FPS):
            block = pcm24(w).reshape(6, -1).astype(float)
            values.extend(np.sqrt((block * block).mean(1)))
    peak = max(values)
    return "".join(
        f"M{2 * i + 1},{30 - h}v{2 * h}"
        for i, rms in enumerate(values)
        for h in (max(1, round(27 * (rms / peak) ** 0.62)),)
    )


def thumbnails(indices):
    """Sample exactly one small chapter still for each shot in a single pass."""
    assert list(indices) == sorted(set(indices))
    expr = "+".join(f"eq(n,{i})" for i in indices)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-threads",
                "3",
                "-i",
                FILM,
                "-an",
                "-filter_threads",
                "2",
                "-vf",
                f"select='{expr}',scale=192:108:flags=lanczos,format=yuvj420p",
                "-fps_mode",
                "passthrough",
                "-threads",
                "1",
                "-q:v",
                "3",
                str(Path(tmp) / "%02d.jpg"),
            ],
            check=True,
        )
        stills = sorted(Path(tmp).glob("*.jpg"))
        assert len(stills) == len(indices)
        return [
            "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii")
            for p in stills
        ]


def markers(score):
    timing = score["timing"]
    rows = []
    for take, match in zip(timeline(), timing["cuts"], strict=True):
        assert (take.key, take.start + 1) == (match["name"], match["frame"])
        rows.append(
            {
                "key": take.key,
                "label": take.section,
                "camera": take.camera,
                "start": take.start,
                "stop": take.stop,
                "stage": [take.first, take.last],
                "attack": match["attack"],
            }
        )
    actions = []
    for measured in timing["actions"]:
        name = measured["name"]
        i = cues()[name]
        assert measured["frame"] == i + 1
        actions.append({"name": name, "index": i, "attack": measured["attack"]})
    assert [a["name"] for a in actions] == ["穿柱", "蹬地", "越肩"]
    return rows, actions


def build() -> str:
    score = doc(SCORE)
    report = doc(PRINT)
    assert report["edl_sha256"] == sha(EDIT) and report["sha256"] == sha(FILM)
    assert report["mix_sha256"] == sha(MIX)
    assert score["credits_sha256"] == sha(CREDITS)
    assert all(sha(path) == ref for _, path, ref in STEMS)
    rows, actions = markers(score)
    indices = [(s["start"] + s["stop"] - 1) // 2 for s in rows]
    stills = thumbnails(indices)
    for row, still in zip(rows, stills, strict=True):
        row["image"] = still
    data = {"fps": FPS, "total": TOTAL, "chapters": rows, "actions": actions}
    values = {
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
        "FILM": rel(FILM),
        "MIX": rel(MIX),
        "SCORE": rel(MUSIC),
        "FX": rel(EFFECTS),
        "CREDIT": rel(CREDITS),
        "WAVE": waveform(),
        "SCRIPT": SCRIPT.read_text(encoding="utf-8"),
    }
    html = re.sub(
        r"@([A-Z]+)@",
        lambda m: values[m.group(1)],
        TEMPLATE.read_text(encoding="utf-8"),
    )
    assert not re.search(r"@[A-Z]+@|/home/|file:///|https?://|renders/", html)
    return html


def verify(write: bool = False) -> None:
    html = build()
    if write:
        with PAGE.open("x", encoding="utf-8") as f:
            f.write(html)
    assert (
        PAGE.is_file()
        and not PAGE.is_symlink()
        and PAGE.read_text(encoding="utf-8") == html
    )
    print("DAYBREAK DESK VERIFIED", PAGE, sha(PAGE), len(timeline()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("write", "verify"))
    verify(p.parse_args().mode == "write")
