"""Bind nine native photographs and five pairs of registration views to disk.

Only derived model views may enter the local working archive. Checking a
relocated workbook uses the published PNGs and receipts. Release on the
original machine requires a successful library_plates --verify --publish.
"""

import argparse
import json
import math
import os
import tempfile
from html import escape
from pathlib import Path

from library_plates import META, PLATES, SOURCES, VIEWS, size
from produce_sky import ROOT, digest, inspect_png
from vine_field import read

CURRENT = "xiasha74"
BASELINE = "xiasha73"
ALBUM = Path("output/HDU-library-xiasha74.html")
ART = Path("output/xiasha74-library")
TEMPLATE = Path("docs/library.html")
LEDGER = META / "xiasha74-library.json"
LANG = {"sun": "晴天", "blue": "蓝调", "after": "雨后", "cloud": "阴天"}
NOTES = {
    "StudySouth-sun": (
        "书页向南",
        "留意两翼屋面上方的弧线。分缝沿整面石墙铺开，越过圆窗直到压顶。对照蓝调，窗内的帘子、柜架和桌面都留在原位。",
    ),
    "StudySouth-blue": (
        "窗里的灯",
        "从同一个位置再看书库。九道长窗带分成东西两侧，十三处亮灯，五处留暗。灯的开关与色温来自场景设计。",
    ),
    "ShallowArc-sun": (
        "扇阶",
        "从广场走近，石阶在两侧转折。平台后的第二跑藏在檐下。两跑各取十三阶，台阶数量依据可见边缘，级高取模型假设值。",
    ),
    "BronzeHand-after": (
        "檐上三字",
        "雨后的散射光勾出题字边缘。笔画按照片近似，青铜的厚度、氧化与墙面上的流痕没有现场测量。",
    ),
    "GlassEye-sun": (
        "石环与书架",
        "圆窗前沿由三十二块楔石围合。洞口里两段斜面把视线引向退后的窗格，石材下缘保留了少量积水痕迹。",
    ),
    "EyeReturn-after": (
        "回看圆窗",
        "换到东侧低处看同一块立面。斜角会挡住一部分窗格，适合检查石环的厚度和内壁收口。",
    ),
    "UnderPorch-sun": (
        "第二跑",
        "越过第一跑，站在平台上看三组门。梁下的筒灯和玻璃后的长灯各自照亮一层空间。门后只建了入口附近。",
    ),
    "BetweenClasses-cloud": (
        "课间",
        "站在第二跑台阶上。等人的同学背着书包，交谈时一人抬手、一人点头。角色、动作与相遇的情境均为虚构。",
    ),
    "EastLine-sun": (
        "林梢以北",
        "从东南侧的树冠上方向教学区看。林带疏密参考了两段斜拍。树种、树高和各株的位置是推断，教学楼的地理轮廓未变。",
    ),
}
PAIRS = {
    "Library25": (
        "入口与广场",
        "从侧翼看到柱脚，比较灯架落点、台阶的边缘和两根方柱之间的距离。",
    ),
    "Library26": (
        "石墙与题字",
        "从地面仰望，比较圆窗的内壁、窗带的开合和前景灯柱的位置。",
    ),
    "StacksFront": (
        "主楼正面",
        "对准主楼和两翼的上沿，检查轮廓是否稳定。门厅向内退，石阶向广场展开。",
    ),
    "LabsStudy": (
        "楼群的间隙",
        "通过楼顶看向东南角。远端林带连成一片，屋面和台阶的形状保持原样。",
    ),
    "ParapetStudy": (
        "东南林地",
        "对齐前景女儿墙，看两座楼之间原来露出的地面。树冠范围参考本机资料，单株位置为程序生成。",
    ),
}


def check_plates():
    """Check the local copy without depending on the workstation render cache."""
    report = read(LEDGER)
    spec = report["source"]
    assert not spec["trial"] and spec["edge"] == 3840 and spec["samples"] == 96
    assert spec["device"] == "OPTIX" and spec["compositor"] == "CPU FULL"
    assert spec["revision"] == CURRENT and spec["scene"] == f"scenes/{CURRENT}.blend"
    scene = Path(spec["scene"])
    assert (
        digest(scene)
        == spec["sha256"]
        == read(META / f"{CURRENT}-porch.json")["scene_sha256"]
    )
    assert spec["scripts"] == {s: digest(f"scripts/{s}.py") for s in SOURCES}
    ledger = report["plates"]
    assert ledger.keys() == PLATES.keys() == NOTES.keys()
    assert len({row["sha256"] for row in ledger.values()}) == len(ledger)
    files = [LEDGER]
    views = {}
    for name, (key, sky) in PLATES.items():
        item = ledger[name]
        p = item["pose"]
        eye, aim, lens, _ = VIEWS[key]
        assert (p["camera"], p["sky"], p["frame"], p["revision"]) == (
            key,
            sky,
            215,
            CURRENT,
        )
        assert (p["width"], p["height"]) == size(key, spec["edge"])
        assert p["samples"] == spec["samples"] and p["sensor"] == 36
        assert math.dist(eye, p["xyz"]) < 0.0001 and abs(lens - p["lens"]) < 0.0001
        distance = math.dist(eye, aim)
        forward = [(b - a) / distance for a, b in zip(eye, aim, strict=True)]
        assert math.dist(forward, p["forward"]) < 0.0001
        assert abs(p["focus"] - distance) < 0.0001
        assert abs(p["aperture"] - (5.6 if key == "BetweenClasses" else 8)) < 1e-5
        assert item["seconds"] > 0
        pose = tuple(p[k] for k in ("xyz", "orientation", "lens", "focus", "aperture"))
        assert views.setdefault(key, pose) == pose
        image = ART / (name + ".png")
        assert image.is_file() and not image.is_symlink()
        assert inspect_png(image, p) == item["sha256"]
        files.append(image)
    assert len(views) == 8
    return files


def gallery_paths():
    for key in PAIRS:
        for v in (BASELINE, CURRENT):
            yield Path("renders", v, "registration", key + ".png")


def content():
    """Create from immutable recipes, independent of the host and file dates."""
    frames, details = [], []
    for tag, (key, sky) in PLATES.items():
        title, text = NOTES[tag]
        eye, aim, lens, _ = VIEWS[key]
        x, y = size(key, 3840)
        stop = 5.6 if key == "BetweenClasses" else 8
        desc = f"{lens:.1f} mm　·　f/{stop}　·　对焦 {math.dist(eye, aim):.1f} m　·　{x} × {y}"
        frames.append([tag, title, LANG[sky], text, desc, key, f"{ART.name}/{tag}.png"])
    for name, (title, text) in PAIRS.items():
        details.append(
            [
                name,
                title,
                text,
                *[
                    f"../renders/{v}/registration/{name}.png"
                    for v in (BASELINE, CURRENT)
                ],
            ]
        )
    links = "".join(
        f'<a href="{escape(row[-1])}">{escape(row[1])}</a>' for row in frames
    )
    page = TEMPLATE.read_text()
    for k, val in {"FRAMES": frames, "DETAILS": details}.items():
        payload = json.dumps(val, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        )
        page = page.replace("@" + k + "@", payload)
    return page.replace("@LINKS@", links)


def verify(write=False):
    selected = check_plates()
    records = {v: read(META / (v + "-gallery.json")) for v in (BASELINE, CURRENT)}
    for p in gallery_paths():
        assert not p.is_symlink() and records[p.parts[1]]["images"][str(p)] == digest(p)
    html = content()
    assert (
        "../references" not in html
        and "/home/" not in html
        and "data:image/" not in html
    )
    assert all(str(p.relative_to("output")) in html for p in selected[1:])
    assert all("../" + str(p) in html for p in gallery_paths())
    if write and not ALBUM.exists():
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=ALBUM.parent, delete=False
        ) as f:
            f.write(html)
        os.replace(f.name, ALBUM)
    assert not ALBUM.is_symlink() and ALBUM.read_text() == html
    print("LIBRARY ALBUM", len(NOTES), len(PAIRS), digest(ALBUM))
    return {str(p): p for p in (*selected, ALBUM, *gallery_paths())}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--check", action="store_true")
    opts = args.parse_args()
    assert __debug__ and ROOT == Path.cwd()
    verify(write=not opts.check)
