"""Inspect only registered original frames. Works during a long render.

Print --ranges for a new, isolated native trial, or build a lightweight
offline viewer of an existing production/trial. Never writes to a sequence.
"""

import argparse
import json
import os
import re
import tempfile
import time
from itertools import groupby
from pathlib import Path
from urllib.parse import quote

from campus_edit import FIRST, FPS, LAST, edit
from loop_tiles import WINDOWS, H, W, attach
from PIL import Image
from produce_sky import FILES, ROOT, clean_times, digest

SHOTS = list(edit())
# Points are editorial choices inside existing compositions, in percentages.
# Never use them as ground control or 3D inputs.
LOOK = {
    56060: ("晨光下的桁架", 57, 55),
    56156: ("门塔砖面与校徽", 50, 41),
    56270: ("石刻与花坛", 49, 62),
    56384: ("中轴与远楼", 51, 39),
    56480: ("红砖和窗内陈设", 39, 54),
    56564: ("贴水倒影", 43, 70),
    56660: ("铜环与柱纹", 46, 17),
    56782: ("穿堂树荫", 51, 47),
    56852: ("东区的院落", 46, 48),
    56916: ("林下读书的学生", 53, 62),
    57044: ("弧墙的暖色石材", 43, 36),
    57128: ("图书馆题字", 51, 52),
    57178: ("春 · 花枝", 30, 38),
    57220: ("夏 · 林荫下的路面", 59, 76),
    57274: ("秋 · 透光的叶缘", 34, 38),
    57306: ("落叶与初雪", 38, 56),
    57338: ("冬 · 雪线与树枝", 32, 67),
    57380: ("宿舍的浅黄窗带", 57, 50),
    57428: ("藤廊的暗部", 44, 34),
    57464: ("长凳和地上光斑", 61, 68),
    57548: ("悬索与屋檐", 52, 31),
    57621: ("入弯与分道线", 34, 54),
    57685: ("预备", 51, 37),
    57693: ("蹬地", 50, 39),
    57708: ("加速", 42, 37),
    57727: ("越肩", 14, 40),
    57894: ("月雅湖的塔影", 50, 65),
    58016: ("暮色中的中轴", 50, 42),
    58112: ("广场灯光", 48, 41),
    58232: ("回望校门", 54, 52),
}
QUICK = (
    56156,
    56270,
    56782,
    56916,
    57044,
    57128,
    57220,
    57338,
    57464,
    57727,
    57894,
    58232,
)
# Six single seconds plus two seconds for the start and overtake.
MOTION = [(i, i + n - 1) for i, n, *_ in WINDOWS]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def campus_windows():
    """One native loop for each cut, honour the existing priority shots."""
    for shot in SHOTS:
        a, b = shot["first"], shot["last"]
        chosen = [r for r in WINDOWS if a <= r[0] <= b]
        if chosen:
            require(len(chosen) == 1 and chosen[0][0] + chosen[0][1] <= b + 1, shot)
            yield chosen[0]
            continue
        centre = next(i for i in LOOK if a <= i <= b)
        label, u, v = LOOK[centre]
        first = min(b - FPS + 1, max(a, centre - FPS // 2))
        require(first >= a, shot)
        yield first, FPS, round(38.4 * u) - W // 2, round(21.6 * v) - H // 2, label


def planned(mode, spans=()):
    if spans:
        asked = []
        for part in spans:
            if not re.fullmatch(r"\d{5}(:\d{5})?", part):
                raise ValueError(part)
            a, _, b = part.partition(":")
            asked.append((int(a), int(b or a)))
    elif mode == "quick":
        asked = [(x, x) for x in QUICK]
    elif mode == "focus":
        asked = [(x - 1, x + 1) for x in LOOK]
    elif mode == "motion":
        asked = MOTION
    elif mode == "campus":
        asked = [(i, i + n - 1) for i, n, *_ in campus_windows()]
    elif mode == "edit":
        asked = [
            (x, x)
            for s in SHOTS
            for x in (s["first"], (s["first"] + s["last"]) // 2, s["last"])
        ]
    elif mode == "all":
        asked = [(FIRST, LAST)]
    else:
        raise ValueError(mode)
    wanted = set()
    for a, b in asked:
        require(FIRST <= a <= b <= LAST, (a, b))
        wanted.update(range(a, b + 1))
    # Split even contiguous selections at each cut.
    for s in SHOTS:
        selected = sorted(wanted.intersection(range(s["first"], s["last"] + 1)))
        for _, run in groupby(enumerate(selected), key=lambda v: v[1] - v[0]):
            frames = [f for _, f in run]
            yield frames[0], frames[-1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def local(path):
    path = path.resolve(strict=True)
    relative = path.relative_to(ROOT)
    require(
        relative.parts[0] in ("scratch", "renders") and len(relative.parts) > 1,
        relative,
    )
    return "../" + quote(relative.as_posix()) + "/"


def check_image(folder, frame, sha, wh):
    p = folder / f"{frame}.png"
    require(not p.is_symlink() and digest(p) == sha, f"changed frame {p}")
    with Image.open(p) as im:
        require(im.format == "PNG" and im.size == wh and im.mode == "RGB", str(p))


def snapshot(src, post, ranges):
    root = local(src)
    dest = local(post) if post else ""
    spec = read(src / "source.json")
    v = spec["revision"]
    require(re.fullmatch(r"xiasha\d+", v) and int(v[6:]) >= 71, v)
    require(
        spec["scene"] == f"scenes/{v}.blend"
        and digest(spec["scene"]) == spec["sha256"],
        "scene changed",
    )
    require(
        spec["fps"] == FPS and spec["worker_log_policy"] == "clean-exit-1", "recipe"
    )
    sources = FILES.copy()
    if spec.get("compositor") == "CPU FULL":
        sources.extend(["host_composite", "produce_sky"])
    require(
        spec["scripts"] == {k: digest(f"scripts/{k}.py") for k in sources},
        "scripts changed",
    )
    wh = (spec["width"], spec["height"])
    require(wh in ((3840, 2160), (2304, 1296), (1920, 1080)), "unexpected source size")
    index = read(src / "frames.json")
    requested = {i for a, b in ranges for i in range(a, b + 1)}
    permitted = {i for a, b in spec["ranges"] for i in range(a, b + 1)}
    require(all(int(f) in permitted for f in index), "unexpected frame in ledger")
    log = {}
    shots = []
    count = both = 0
    for shot, plan in zip(SHOTS, spec["shots"], strict=True):
        a, b = shot["first"], shot["last"]
        require(
            [plan["first"], plan["last"], plan["name"], plan["light"]]
            == [a, b, shot["name"], shot["weather"]],
            "camera or lighting changed",
        )
        frames = [f for f in range(a, b + 1) if f in requested and str(f) in index]
        if not frames:
            continue
        receipt = None
        if post and (post / f"{a}-{b}.json").is_file():
            receipt = read(post / f"{a}-{b}.json")
            srcinfo = receipt["input"]
            require(
                srcinfo["range"] == [a, b] and srcinfo["shot"] == shot["name"],
                "wrong cut",
            )
            require(
                srcinfo["source"] == [index[str(i)]["sha256"] for i in range(a, b + 1)],
                "wrong input sequence",
            )
            require(
                srcinfo["code"]
                == [digest(f"scripts/{k}.py") for k in ("stabilize_light", "temporal")],
                "post code changed",
            )
            require(len(receipt["frames"]) == b + 1 - a, "incomplete receipt")
        for f in frames:
            row = index[str(f)]
            batch = row["batch"]
            require(re.fullmatch(r"\d+-\d+-\d+", batch), batch)
            if batch not in log:
                stage = src / "batches" / batch
                meta = read(stage / "status.json")
                require(
                    meta["samples"] == plan["samples"]
                    and a <= meta["first"] <= meta["last"] <= b,
                    batch,
                )
                log[batch] = clean_times(stage, spec)
            require(
                row["samples"] == plan["samples"]
                and log[batch].get(str(f)) == row["seconds"] > 0,
                batch,
            )
            check_image(src, f, row["sha256"], wh)
            if receipt:
                result = receipt["frames"][f - a]
                require(result["frame"] == f, "post frame mismatch")
                if f in (a, b):
                    require(result["sha256"] == row["sha256"], "cut endpoint changed")
                check_image(post, f, result["sha256"], wh)
                both += 1
            count += 1
        focus = {f: LOOK[f] for f in frames if f in LOOK}
        shots.append(
            {
                "name": shot["name"].split()[0],
                "title": shot["section"],
                "frames": frames,
                "samples": plan["samples"],
                "post": bool(receipt),
                "focus": focus,
            }
        )
    require(count, "no selected frames have passed the rendering checks yet")
    return {
        "version": v,
        "width": wh[0],
        "height": wh[1],
        "start": FIRST,
        "fps": FPS,
        "raw": root,
        "post": dest,
        "count": count,
        "paired": both,
        "selected": len(requested),
        "trial": src.resolve().is_relative_to(ROOT / "scratch"),
        "shots": shots,
    }


def write_page(data, path):
    code = (ROOT / "docs/pixel_desk.html").read_text(encoding="utf-8")
    require(code.count("@DATA@") == 1, "template")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    html = code.replace("@DATA@", payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf-8"
    ) as f:
        f.write(html)
    os.replace(f.name, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "source", type=Path, nargs="?", default=Path("renders/xiasha72-sky-3840")
    )
    p.add_argument(
        "--post",
        type=Path,
        help="optional filtered sequence with complete shot receipts",
    )
    p.add_argument(
        "--preset",
        choices=["quick", "focus", "edit", "motion", "campus", "all"],
        default="focus",
    )
    p.add_argument("--at", nargs="+", metavar="FRAME[:LAST]", help="override preset")
    p.add_argument(
        "--ranges",
        action="store_true",
        help="print --trial argument list without starting a render",
    )
    opts = p.parse_args()
    ranges = list(planned(opts.preset, opts.at or []))
    if opts.ranges:
        print(" ".join(f"{a}:{b}" for a, b in ranges))
        return
    start = time.perf_counter()
    post = opts.post
    if not post and opts.source.resolve() == ROOT / "renders/xiasha72-sky-3840":
        other = Path("renders/xiasha72-post-3840")
        post = other if other.exists() else None
    data = snapshot(opts.source, post, ranges)
    if opts.preset in ("motion", "all") and not opts.at:
        attach(data, opts.source, post)
    elif opts.preset == "campus" and not opts.at:
        attach(data, opts.source, post, windows=list(campus_windows()))
    suffix = "trial" if data["trial"] else "original"
    label = "custom" if opts.at else opts.preset
    path = Path("output", f"HDU-pixels-{data['version']}-{suffix}-{label}.html")
    write_page(data, path)
    print(
        path,
        f"{data['count']}/{data['selected']} frames · {data['paired']} pairs · {time.perf_counter() - start:.2f}s",
    )


if __name__ == "__main__":
    main()
