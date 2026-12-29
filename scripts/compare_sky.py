"""Local-only A/B player. Keep the original 65 vs 68 review and votes intact.

Read the two verified, uncaptioned reference edits in place. Use the new 1080p
master and the exact camera ledger from the same revision. No new media files,
retiming, overlays or inclusion of historical media in the private campus package.
"""

import argparse
import json
import os
from html import escape
from pathlib import Path
from urllib.parse import quote

from campus_edit import FIRST, FPS, LAUNCH, TOTAL, edit
from compare_moves import PAIRS, ROOT, SOURCES, lake, load, read_cut, sha, verify

DEST = ROOT / "output/compare-65-68"
BASE = "xiasha72"
CURRENT = "xiasha74"
CAPTIONS = {
    3: "新版沿桁架直入，让校名石随前行自然经过。68 版保留独立的校名石镜头。",
    5: "信义楼南立面增加窗洞、窗后进深和开启的上悬窗。",
    8: "留意通道暗部的立柱、檐下和出口树叶。两边的天气和光照处理有差别。",
    9: "比较九至十二教之间的红砖、连桥与庭院植栽。",
    10: "林下加入桌椅、书本和自习学生。先看人物经过镜头时的比例，再看树荫。",
    11: "留意图书馆弧面从直射光进入阴影时的砂岩颜色和明暗。",
    12: "牌匾在建筑模型上，正片没有另加的片名或字幕。",
    13: "新版在学林街连续穿过春、夏、秋、冬，每一季约四拍。",
    14: "文一苑改用较暖的墙面与分层窗带。旧版与新版的时长不同。",
    15: "藤廊保留阳光穿过藤叶的光斑，检查长凳、树干和最深处的细节。",
    17: "新版一个十秒长镜头完成入弯、起跑、越肩和冲线。68 版是三个镜头的原始剪辑。",
    18: "新版延续 68 版的湖面路线，拉长至六秒。以 65 版第 49265 帧的塔影和暖窗为光色参考。",
    21: "对照不同的音乐收束和校门灯光。切换声音时只播放所选一边的音轨。",
}
MARKS = {
    13: [(57178, "春"), (57220, "夏"), (57274, "秋"), (57338, "冬")],
    17: [(57685, "预备"), (LAUNCH, "蹬地"), (57727, "越肩"), (57817, "抬升")],
    18: [(57825, "入镜"), (57894, "湖心"), (57968, "尾帧")],
}


def new_edit(revision=BASE):
    assert revision in (BASE, CURRENT)
    track = load(ROOT / f"data/metadata/{revision}-flight.json")
    assert track["revision"] == revision and track["fps"] == FPS and not track["issues"]
    shots = []
    for s, plan in zip(track["shots"], edit(), strict=True):
        assert all(
            s[k] == plan[k] for k in ("name", "first", "last", "source", "section")
        )
        n = s["last"] - s["first"] + 1
        shots.append(
            {
                "id": s["name"].split()[0],
                "title": s["section"],
                "start": s["first"] - FIRST,
                "length": n,
                "lens": s["lens"],
                "speed": round(s["distance_m"] * FPS / (n - 1), 2),
                "old": s["source"],
            }
        )
    assert sum(s["length"] for s in shots) == TOTAL and len(shots) == 21
    for k, marks in MARKS.items():
        s = shots[k - 1]
        assert all(0 <= f - FIRST - s["start"] < s["length"] for f, _ in marks)
    return {
        "version": int(revision[6:]),
        "start": FIRST,
        "count": TOTAL,
        "fps": FPS,
        "shots": shots,
        "music": "逐光 · Born Of The Sky",
        "scene": track["scene_sha256"],
        "wav": "audio/through-sky/master.wav",
        "file": quote(
            f"../{revision}-sky/HDU Through the Lens - {revision} - 1920.mp4"
        ),
    }


def references():
    result = []
    for conf in SOURCES:
        cut = read_cut(*conf)
        path = DEST / cut["file"]
        rec = load(path.with_suffix(".json"))
        assert rec["cut"] == cut and sha(path) == rec["sha256"]
        verify(path, cut)
        result.append(cut)
    ref = lake(result[0])
    mp4 = DEST / ref["file"]
    info = load(mp4.with_suffix(".json"))
    assert info["cut"] == ref and sha(mp4) == info["sha256"]
    original = ROOT / ref["source"] / f"{ref['start']}.png"
    assert sha(original) == info["frames"]["49265"]
    return result, original


def page(new, old, original, previous=None):
    rubric = {b: a for _, a, b in PAIRS}
    pairs = []
    for idx, s in enumerate(new["shots"], 1):
        h = s["old"]
        # 68 has separate shots of the stone as well as three race shots.
        stop = {3: 4, 17: 20}.get(idx, h)
        pairs.append([s["title"].split(" · ")[0], h, idx, stop])
    assert [h for _, a, _, b in pairs for h in range(a, b + 1)] == list(range(1, 25))
    earlier = [
        [title, rubric[a], idx, rubric[a]] for title, a, idx, _ in pairs if a in rubric
    ]
    assert len(earlier) == 16 and next(p for p in earlier if p[2] == 18)[1] == 19
    for p in [pairs, earlier]:
        for title, number in (
            ("门楣", 12),
            ("藤廊", 15),
            ("宿舍", 14),
            ("林下自习", 10),
            ("穿门", 3),
        ):
            for q in p:
                if q[2] == number:
                    q[0] = title
    payload = {
        "cuts": [old[1], new],
        "pairs": pairs,
        "alternate": {"cut": old[0], "pairs": earlier},
        "notes": CAPTIONS,
        "marks": MARKS,
    }
    if previous is not None:
        assert (previous["version"], new["version"]) == (72, 74)
        assert previous["scene"] != new["scene"] and previous["shots"] == new["shots"]
        payload["matched"] = {
            "cut": previous,
            "pairs": [[label, i, i, i] for label, _, i, _ in pairs],
            "notes": {
                8: "同帧看穿堂出口的远景和树荫，留意人在柱边走过时的轮廓。",
                9: "在楼顶掠过时，比较两侧教学楼之间的树冠与露出的路面。",
                10: "两版从同一处穿过林下自习区，观察枝叶边缘与石桌背光面。",
                11: "同帧比较圆窗的内壁、长窗背后的书架、两跑石阶和门前的高灯。",
                12: "留意铜字与石板的接缝，正片的题字随建筑透视一起移动。",
                13: "两版沿同一条学林街飞过。可逐帧查看积雪从树梢到路肩的变化。",
                15: "左边是旧藤廊。右边采用冬季实拍修订过的折梁、白柱、座位和两侧树木。",
                17: "两版在同一帧蹬地。停在越肩前后，比较运动模糊与跑道颗粒。",
                18: "同帧比较水面和远处的灯光。也可以切到第 65 版看 49265 原帧。",
            },
        }
    text = (ROOT / "docs/compare_moves.html").read_text()
    assert text.count("__HDU_DATA__") == text.count("__HDU_STILL__") == 1
    text = text.replace(
        "__HDU_DATA__", json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    )
    return text.replace("__HDU_STILL__", escape(quote(os.path.relpath(original, DEST))))


def verified_edit(revision):
    new = new_edit(revision)
    record = load(ROOT / f"data/metadata/film-{revision}-1920.json")
    assert record["revision"] == revision and record["scene_sha256"] == new["scene"]
    assert sha(ROOT / "scenes" / (revision + ".blend")) == new["scene"]
    assert record["decoded"] == record["pts_checked"] == TOTAL
    assert (
        record["keyed_cuts"] == 21 and record["no_graphics"] and record["width"] == 1920
    )
    assert record["score_sha256"] == sha(ROOT / new["wav"])
    media = ROOT / record["video"]
    assert quote(os.path.relpath(media, DEST)) == new["file"]
    assert sha(media) == record["sha256"]
    verify(media, new)
    return new


def main():
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("run from the project root with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", choices=(BASE, CURRENT), default=BASE, nargs="?")
    opts = parser.parse_args()
    new = verified_edit(opts.revision)
    previous = verified_edit(BASE) if opts.revision == CURRENT else None
    old, original = references()
    html = page(new, old, original, previous)
    assert str(ROOT) not in html and "__HDU_" not in html
    dest = DEST / (opts.revision + ".html")
    temp = dest.with_suffix(".part")
    temp.write_text(html)
    temp.replace(dest)
    print(dest, sha(dest))


if __name__ == "__main__":
    main()
