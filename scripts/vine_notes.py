"""Private offline contact sheet for D15. Only reference locally decoded thumbnails.

Run from the original workstation after registering the five HEIC thumbnails
in references/vine72. The originals, thumbnail files, private ledger and this
HTML are excluded from every archive. There are no geolocated camera points.
"""

import json
import os
import tempfile
from html import escape
from pathlib import Path

from campus_edit import edit, pose
from PIL import Image
from produce_sky import digest
from site_data import read

PHOTOS = {
    "A": (
        "北侧路面与人行道",
        "拍摄者约在藤廊东北侧",
        "朝向未确认",
        "从左到右可见抬高的木平台、树下地被、带方形树池的浅色人行道、减速带、路面箭头和宿舍侧绿篱。树干下部涂白，树冠有两种明显不同的形态。",
        "片中路面更暗，北侧树冠偏圆。应区分开阔的阔叶树冠、疏枝高干树列和贴地绿化。照片不能确定树种、道路单行规则和树间距。",
    ),
    "B": (
        "东侧入口和平台",
        "拍摄者在藤廊东侧",
        "朝向未确认",
        "中央题刻嵌在斜石面上，两边台阶通往红褐色木平台。廊道转折的一侧较低，旁边有自行车停放。留意石材花池与平台之间的高差。",
        "第 72 版按折线铺设近似等高的石面，东端台阶、木台和入口题刻未复原。D15 在转折之前结束，需从廊外另看这一面。",
    ),
    "C": (
        "柱脚、梁底与石凳",
        "沿廊内轴线取景",
        "站位和朝向未确认",
        "白色方柱落在短而深灰的贴面柱脚上。白色折梁上方的粗藤横跨多道梁，局部垂落。中轴可见吊灯，近端一侧装有投光灯。前景横置一张石凳。",
        "现版双侧木条凳接近满排，柱面分缝明显。实拍石凳分段布置，柱身更素，地面有色差与接缝。保留晴日斑驳的明暗关系，检查细藤与柱脚在阴影中的层次。",
    ),
    "D": (
        "室外桌席与树列",
        "从木平台看向廊侧",
        "站位和朝向未确认",
        "红褐色连体桌凳在平台上，木板有细条纹和不均匀反光。边缘为深褐色低栏。外侧高干树冠稀疏，廊下石面与平台铺装不同。",
        "红色桌席与灰石凳应分成两类设施。现版没有表现这一整组木构、低栏和相邻树行，不能据此断定平台沿整条廊道延伸。",
    ),
    "E": (
        "南侧步道接入廊下",
        "拍摄者在藤廊南面",
        "向西北",
        "一条较窄的木板路从主步道横向接入藤廊。地被间散有石块，近处大树有斜撑。透过柱列能看到另一侧的高干树、道路和宿舍立面。",
        "沿用已核验的东西向主廊。南侧应突出横向开口、木步道、大树和低地被，北侧靠路的绿化层次不同。步道长度、净宽和支撑角度仍属推断。",
    ),
}
PROOFS = {
    "VineGate": "79f78b6fa553eb9a1d55001d58d43995c021190b15fe5cfb956f8ca172686eb8",
    "VineRows": "d95817790a094ff3a5dc72d3febaa149d9b4dc845e8266323bf3e125a50c2944",
}


def local_photos():
    """Read just the display images. Keep the private ledger on this workstation."""
    local = Path("references/vine72")
    record = local / "private.json"
    assert local.resolve() == Path.cwd() / local and not record.is_symlink()
    ledger = json.loads(record.read_text())
    assert sorted(ledger) == list(PHOTOS)
    for k in PHOTOS:
        src = local / (k + ".png")
        assert not src.is_symlink() and digest(src) == ledger[k]["display_sha256"]
        with Image.open(src) as im:
            w, h = im.size
            assert im.mode == "RGB" and im.format == "PNG"
            assert [w * 8, h * 8] == ledger[k]["original_size"]
            im.verify()
        yield k, src, w, h


def make():
    panels = []
    tabs = []
    for k, src, w, h in local_photos():
        title, position, facing, observed, scope = PHOTOS[k]
        tabs.append(f'<a href="#{k}">{k}　{escape(title)}</a>')
        panels.append(
            f'<section id="{k}"><figure><a href="../{src}" target="_blank" rel="noopener">'
            f'<img loading="lazy" src="../{src}" width="{w}" height="{h}" alt="{escape(title)}"></a></figure>'
            f"<div><small>实拍　/　{k}</small><h2>{escape(title)}</h2>"
            f'<div class="pos">{escape(position)}　·　{escape(facing)}</div>'
            f"<p>{escape(observed)}</p><h3>与 72 版对照</h3><p>{escape(scope)}</p>"
            '<a href="#model">回看模型 ↑</a></div></section>'
        )
    for key, sha in PROOFS.items():
        assert digest(f"renders/xiasha72/sky-watch/details/{key}.png") == sha
    assert (
        digest("data/processed/extent.geojson")
        == "7d4fb0978cd4df4f3d266cf36a334319a7eb8c8fe63371a6e8df227fb36d4fe9"
    )
    line = next(f.g for f in read() if f.uid == "w855691224")
    s = list(edit())[14]
    assert s["name"] == "D15 Arbor" and (s["first"], s["last"]) == (57417, 57512)
    track = [pose(s, f)[0] for f in range(s["first"], s["last"] + 1)]

    def points(p):
        return " ".join(f"{(x + 74) * 8:.2f},{(784 - y) * 8:.2f}" for x, y, *_ in p)

    page = Path("docs/vine_notes.html").read_text()
    for key, value in {
        "TABS": "".join(tabs),
        "NOTES": "".join(panels),
        "LINE": points(line.coords),
        "PATH": points(track),
    }.items():
        assert page.count("@" + key + "@") == 1
        page = page.replace("@" + key + "@", value)
    assert page.count('src="../references/') == 5 and "data:image" not in page
    assert not any(
        word in page
        for word in ("file://", "/home/", "IMG2026", ".heic", 'src="https:')
    )
    dest = Path("output/HDU-vine-xiasha72.html")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=dest.parent, delete=False
    ) as f:
        f.write(page)
    os.replace(f.name, dest)
    print(dest, "5 local photos, 2 proofs, 96 camera positions", digest(dest))


if __name__ == "__main__":
    make()
