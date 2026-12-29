"""Two locked Cycles iterations side by side in one totally offline file.
No photo or desktop screenshot is embedded. The two inputs retain the
native PNG pixels. Nothing here is used by the film assembly.
"""

import base64
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from lookdev import VIEWS
from PIL import Image

VIEWS_USED = [
    ("RoadLight", "连廊前的车道", "比较近处的石粒、车轮磨耗和两旁的灌木。雨后的反射随低洼位置变化。"),
    ("AsphaltEdge", "雨篦与路缘石", "留意裂缝、铸铁格栅和石材横缝。雨后深色路肩的反光与洼地有别。"),
    (
        "AsphaltChip",
        "沥青骨料",
        "相机贴近路面。扫描纹理控制底层形状，程序生成的石粒与裂纹分两种尺度映射。",
    ),
    (
        "RoadHead",
        "从行人高度看",
        "镜头中心离地约 1.63 米。林缘的灌木和细叶草避开过楼通道，灯座、座凳周围留空。",
    ),
    (
        "GroveSouth",
        "东区树冠",
        "用航拍里的树冠层次判断整体密度。近处有厚薄不一的遮挡，远处仍可看清楼顶与天际线。",
    ),
    ("GroveBank", "渠边林缘", "树木和低矮地被组成不连续的树带。植物与水面的相对位置依据模型岸线生成。"),
    (
        "GroveHigh",
        "从上方看东区",
        "俯视检查树冠、组团建筑和道路之间的关系。照片没有给出每一株树的坐标。",
    ),
]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sources(v):
    d = Path("renders") / v / "surface"
    checks = {}
    for line in (d / "inputs.sha256").read_text().splitlines():
        value, name = line.split("  ", 1)
        assert name == f"scenes/{v}-explore.blend" or re.fullmatch(r"scripts/[a-z_]+\.py", name)
        assert sha(Path(name)) == value, name
        checks[name] = value
    assert len(checks) == 6
    return checks


def create(v):
    assert re.fullmatch("xiasha[0-9]+", v)
    pair = ["xiasha62", v]
    stamps = {q: sources(q) for q in pair}
    assert list(stamps[pair[0]].items())[1:] == list(stamps[v].items())[1:]
    desc = json.loads(Path(f"data/metadata/{v}-explore-green.json").read_text())
    assert not desc["issues"]
    counts = sum((Counter(r["counts"]) for r in desc["regions"]), Counter())
    assert sum(counts.values()) == desc["anchors"]
    entries = []
    checks = {}
    for index, (cam, title, caption) in enumerate(VIEWS_USED):
        info = dict(
            camera=cam, name=title, caption=caption, lens=VIEWS[cam][2], height=VIEWS[cam][0][2]
        )
        for phase in ["sun", "after"] if index < 4 else ["sun"]:
            info[phase] = []
            for revision in pair:
                path = Path("renders", revision, "surface", phase, cam + ".png")
                with Image.open(path) as im:
                    assert im.size == (1520, 855) and im.mode == "RGB"
                    im.verify()
                checks[str(path)] = sha(path)
                info[phase].append(
                    "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
                )
            assert info[phase][0] != info[phase][1]
        entries.append(info)
    report = dict(edition=v, before="xiasha62", inputs=stamps, images=checks, counts=counts)
    Path(f"data/metadata/{v}-materials.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    html = (
        Path("docs/materials.html")
        .read_text()
        .replace("@EDITION@", v[6:])
        .replace("@TREES@", str(counts["trees"]))
        .replace("@SHRUBS@", str(counts["shrubs"]))
        .replace("@TUFTS@", f"{counts['tufts']:,}")
    )
    out = Path(f"output/HDU-materials-{v}.html")
    with out.open("w", encoding="utf-8") as stream:
        pre, post = html.split("@STUDIES@")
        stream.write(pre)
        json.dump(entries, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write(post)
    print("MATERIAL STUDY", out, len(entries), len(checks), sha(out))


if __name__ == "__main__":
    create(sys.argv[1])
