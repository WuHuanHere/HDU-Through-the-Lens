"""Local-only 65/68 and 76 camera comparison. Never publish the old sources.

Reuse the 65 / 68 review player's frame mapping, preference controls and
unmodified media. Keep a separate page and storage keys for the new edition.
"""

import argparse
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import quote

import axis_edit
import compare_sky
from campus_edit import FIRST, FPS, TOTAL
from compare_moves import ROOT, load, sha, verify

OUT = ROOT / "output"
PAGE = compare_sky.DEST / "xiasha76.html"
ORIGINAL = "2052d8c481855066d565742b89a2963b230a855417b22d8b6262fb3bd52f10ce"
SPLIT = '<script type="application/json" id="data">'


def new_cut():
    # The original film paired a set of shots from 68 with a later recut.
    # Re-read all positions and optics from the new edition before pairing.
    ledger = load(ROOT / "data/metadata/xiasha76-flight.json")
    assert ledger["revision"] == "xiasha76" and ledger["fps"] == FPS
    assert not ledger["issues"]
    shots = []
    for row, target in zip(ledger["shots"], axis_edit.edit(), strict=True):
        assert all(
            row[key] == target[key]
            for key in ("name", "first", "last", "section", "source", "lens")
        )
        n = row["last"] - row["first"] + 1
        shots.append(
            {
                "id": row["name"].split()[0],
                "title": row["section"],
                "start": row["first"] - FIRST,
                "length": n,
                "lens": row["lens"],
                "speed": round(row["distance_m"] * FPS / (n - 1), 2),
                "old": row["source"],
            }
        )
    assert len(shots) == 21 and sum(s["length"] for s in shots) == TOTAL
    assert shots[12]["old"] == 14 and shots[17]["old"] == 21
    movie = OUT / "xiasha76-sky" / "HDU Through the Lens - xiasha76 - 1920.mp4"
    return {
        "version": 76,
        "start": FIRST,
        "count": TOTAL,
        "fps": FPS,
        "shots": shots,
        "scene": ledger["scene_sha256"],
        "music": "逐光 · Born Of The Sky",
        "wav": "audio/through-sky/master.wav",
        "file": quote(os.path.relpath(movie, PAGE.parent)),
    }


def page(cut, refs, photo):
    # Keep the original pairing rules. D13 in 68 and 76 falls at a different
    # location, so describe it explicitly as a comparison of editing choices.
    html = compare_sky.page(cut, refs, photo)
    prefix, data = html.split(SPLIT)
    payload, suffix = data.split("</script>", 1)
    obj = json.loads(payload)
    obj["notes"]["13"] = (
        "左边是第 68 版的学林街，右边从问鼎广场穿过三省问天，沿读书园飞向图书馆。"
        "两段按剪辑位置配对，路径和时长不同。"
    )
    obj["marks"]["13"] = [
        [57161, "春花"],
        [57213, "浅池"],
        [57237, "穿柱"],
        [57280, "秋叶"],
        [57338, "雪中图书馆"],
    ]
    obj["notes"]["18"] = (
        "切到第 65 版，从第 49265 帧看塔影、暖窗和水波。再切回 68 版比较接近岸边的速度。"
        "两边按原速播放，较短的一侧会先停住。"
    )
    for k, cues in obj["marks"].items():
        shot = cut["shots"][int(k) - 1]
        for f, _ in cues:
            assert 0 <= f - FIRST - shot["start"] < shot["length"]
    # Old templates have a literal edition on the three outgoing links.
    prefix = prefix.replace("xiasha72", "xiasha76").replace(
        "72 版核对册", "76 版核对册"
    )
    suffix = suffix.replace("第 72 版 · ", "第 76 版 · ").replace(
        " 与 72 运镜对照", " 与 76 运镜对照"
    )
    link = '<a href="index.html">'
    assert prefix.count(link) == 1
    prefix = prefix.replace(
        link,
        '<a href="../HDU-axis-xiasha76.html#compare-F57237">74 与 76 四季同拍 ↗</a>'
        + link,
    )
    entry = "openCue();sound();"
    assert suffix.count(entry) == 1
    suffix = suffix.replace(
        entry,
        """openCue();
function lake65(){
  if(location.hash==='#lake65'){switchReference(65);change(lakeIdx);}
}
window.addEventListener('hashchange',lake65);
lake65();sound();""",
    )
    blob = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    result = prefix + SPLIT + blob + "</script>" + suffix
    assert str(ROOT) not in result and "__HDU_" not in result
    assert "xiasha72" not in result and "49265.png" in result
    return result


def assemble():
    cut = new_cut()
    doc = load(ROOT / "data/metadata/film-xiasha76-1920.json")
    assert doc["revision"] == "xiasha76" and doc["no_graphics"]
    assert doc["scene_sha256"] == cut["scene"] == sha(ROOT / "scenes/xiasha76.blend")
    assert doc["decoded"] == doc["pts_checked"] == TOTAL and doc["keyed_cuts"] == 21
    assert doc["score_sha256"] == sha(ROOT / cut["wav"])
    movie = ROOT / doc["video"]
    assert quote(os.path.relpath(movie, PAGE.parent)) == cut["file"]
    assert sha(movie) == doc["sha256"]
    verify(movie, cut)
    refs, photo = compare_sky.references()
    assert sha(photo) == ORIGINAL
    assert (OUT / "HDU-review-xiasha76.html").is_file()
    assert (OUT / "HDU-axis-xiasha76.html").is_file()
    return page(cut, refs, photo)


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run from the working directory with assertions enabled")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    opts = cli.parse_args()
    text = assemble()
    if not opts.check:
        with tempfile.TemporaryDirectory(dir=PAGE.parent) as d:
            tmp = Path(d) / PAGE.name
            tmp.write_text(text)
            PAGE.hardlink_to(tmp)
    assert not PAGE.is_symlink() and PAGE.read_text() == text
    print("LOCAL HISTORY", PAGE.name, sha(PAGE))
