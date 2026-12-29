"""Two offline field studies. Only the optional local copy may link to photos."""

import argparse
import json
import math
import os
import tempfile
from html import escape
from pathlib import Path

import shapely as sh
from PIL import Image
from produce_sky import digest, save
from site_data import read
from vine_alley import PIT_AT, Verge
from vine_field import CAMERAS, SKIES, process, root, spec_for
from vine_field import read as load
from vine_fit import measurements
from vine_notes import PHOTOS, PROOFS, local_photos

NOTES = {
    "A": "图左是木台，图右为北侧路面。十处方树池避开了已有路灯。树干下段刷白，路面按混凝土处理。箭头、减速带和树距是估计，不能用来判断道路通行方向。",
    "B": "先对齐斜石两侧的台阶，再看木平台、较低的回廊和自行车。东侧实拍能读出题名。主廊和碑各有一个位置依据，两个锚点之间为何转弯、怎样落阶仍待核实。远处楼角和树冠的遮挡有差异。",
    "C": "从横置石凳向西看，第一对白柱下是深色柱脚，上方折梁承托老藤。柱距依据廊内前四排立柱的透视比例推定，用第五排单独核验。白柱高度约为跨宽的 0.85 倍。注意天光穿过藤架后在柱脚与铺地上的变化。",
    "D": "木台上有六组连体桌凳，外沿是低栏，廊下另用石凳。实拍未覆盖整个平台，桌席数量、木板分段、平台西端和树列高度均有推断。",
    "E": "由南向西北看，横向木步道接入廊下。近处大树分叉，有三根竹撑，地被里露出散石。照片能确认一种接入形式，模型设置了三处开口，实际数量和位置仍待核实。",
    "F": "单独走近东侧斜面，辨认由右往左的「藤廊寄梦」。字形用马善政楷体近似，暗红填色位于凹槽内。没有复刻无法读清的落款和印章。这个观察位置是为看刻痕另选的，实拍请看 B。",
}
LABELS = ("北侧树行", "东侧入口", "白柱与石凳", "木台桌席", "南侧步道", "藤廊寄梦")
STYLES = {"bare": "冬季无雪", "cloud": "绿叶阴天", "dapple": "晴日树影"}
TEMPLATE = Path("docs/vine_compare.html")


def plan(views):
    """Local, north-up scene sketch, no inferred photo coordinates."""
    items = list(read())
    avenue = Verge(items)
    site = avenue.approach
    x0, y0 = site.origin

    def xy(p):
        return (p[0] - x0) * 10, (y0 - p[1]) * 10

    def polygon(g, kind):
        parts = []
        for piece in sh.get_parts(g):
            if piece.geom_type != "Polygon":
                raise ValueError(piece.geom_type)
            for ring in (piece.exterior, *piece.interiors):
                pts = " ".join("{:.2f},{:.2f}".format(*xy(p)) for p in ring.coords)
                parts.append("M" + pts + "Z")
        return f'<path class="{kind}" fill-rule="evenodd" d="{" ".join(parts)}"/>'

    layers = [polygon(avenue.cement, "road"), polygon(avenue.walk, "walk")]
    for p in avenue.positions:
        x, y = xy(avenue.point(p, PIT_AT))
        layers.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" class="pit"/>')
    for kind, areas in (
        ("wood", [site.board, site.upper, site.east_join, *site.links]),
        ("steps", [site.entrance, *site.treads]),
        ("hall", [site.main, site.arm]),
    ):
        layers.append(polygon(site.transform(sh.union_all(areas)), kind))
    for point in site.tables:
        u, v = xy(site.world(*point))
        layers.append(
            f'<rect class="desk" x="{u - 6:.1f}" y="{v - 6:.1f}" width="12" height="12" rx="2"/>'
        )
    tx, ty = xy(site.marker)
    layers.append(f'<path d="M{tx:.1f},{ty - 12:.1f}v24" class="ink"/>')
    path = [xy(p) for p in site.line.coords]
    layers.append(
        '<polyline class="osm" points="'
        + " ".join("{:.2f},{:.2f}".format(*p) for p in path)
        + '"/>'
    )
    # Rendered frusta independently reflect the saved Blender cameras.
    for letter, v in views.items():
        cx, cy = xy(v["xyz"])
        dx, dy = v["forward"][:2]
        bearing = math.degrees(math.atan2(dx, dy))
        alpha = math.atan(
            v["sensor"] / 2 / v["lens"] * v["width"] / max(v["width"], v["height"])
        )
        bx, by = 69 * math.sin(alpha), -69 * math.cos(alpha)
        assert -685 < cx < 221 and -220 < cy < 176
        layers.append(
            f'<g transform="translate({cx:.1f} {cy:.1f})" data-loc="{letter}">'
            f'<path class="sector" transform="rotate({bearing:.1f})" d="M0 0L{-bx:.1f} {by:.1f} A69 69 0 0 1 {bx:.1f} {by:.1f}Z"/>'
            f'<circle class="lens" r="11"/><text y="6">{letter}</text></g>'
        )
    return "".join(layers)


def plates(rev):
    folder = root(rev)
    source = load(folder / "source.json")
    stamp = spec_for(rev, False, bool(source["oidn_budget"]))
    targets = {cam + "-" + sky for cam in CAMERAS for sky in SKIES}
    ledger = process(folder, stamp, targets, True, 1)
    rows = {}
    for j, cam in enumerate(CAMERAS):
        letter = chr(65 + j)
        if letter in PHOTOS:
            title, position, facing, _, _ = PHOTOS[letter]
            where = position + "　·　" + facing
        else:
            title, where = "题刻的字面与切口", "独立细节机位　·　无同角度实拍"
        pose = load(folder / (cam + "-bare") / "pose.json")
        photos = {sky: str(folder / (cam + "-" + sky) / "view.png") for sky in SKIES}
        rows[letter] = {
            "id": cam,
            "title": title,
            "short": LABELS[j],
            "position": where,
            "note": NOTES[letter],
            "images": photos,
            **{
                k: pose[k]
                for k in ("width", "height", "xyz", "forward", "lens", "sensor")
            },
        }
    return rows, {
        "edition": rev,
        "source": source,
        "renders": ledger,
        "ratios": measurements(),
    }


def page(rev, rows, drawing, private):
    sources = dict(STYLES)
    if private:
        sources = {"photo": "冬季实拍", **sources}
        for key, src, w, h in local_photos():
            assert w * rows[key]["height"] == rows[key]["width"] * h
            rows[key]["images"]["photo"] = str(src)
    data = {"local": private, "items": rows, "lights": sources}
    text = TEMPLATE.read_text()
    for key, repl in {
        "REVISION": escape(rev),
        "VERSION": rev[6:],
        "PLAN": drawing,
        "PAYLOAD": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        ),
        "MODE": "仅限本机　/　冬季实拍" if private else "全校母版　/　定机位复拍",
        "METHOD": "实拍与模型按原画幅并排，拖动滑杆能检查相对位置。两侧的站位和焦距有出入，照片没有拉伸或局部变形。实拍保留在本机。"
        if private
        else "两侧都取自同一份三维校园，角度、焦距、时间轴帧号保持一致。比较冬季与绿叶阴天时，光照和曝光不变。可切换到晴天看树影。",
    }.items():
        assert "@" + key + "@" in text
        text = text.replace("@" + key + "@", repl)
    assert text.count("references/vine72/") == 5 * int(private)
    assert not any(
        t in text
        for t in (
            "/home/",
            "IMG2026",
            "private.json",
            "file://",
            "data:image",
            "https://",
            "http://",
        )
    )
    path = Path("output") / (
        ("HDU-field-" if private else "HDU-arbor-") + rev + ".html"
    )
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf8", dir=path.parent, delete=False
    ) as f:
        f.write(text)
    os.replace(f.name, path)
    print(path, digest(path))
    return path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument(
        "--photos",
        action="store_true",
        help="add a second private view on the capture workstation",
    )
    a = p.parse_args()
    rev = a.revision
    rows, report = plates(rev)
    diagram = plan(rows)
    report["comparison"] = {}
    for cam, ref in PROOFS.items():
        for version in ("xiasha72", rev):
            path = Path("renders", version, "sky-watch/details", cam + ".png")
            assert not path.is_symlink()
            with Image.open(path) as im:
                assert im.size == (1392, 783) and im.mode == "RGB"
                im.verify()
            sha = digest(path)
            assert (sha == ref) == (version == "xiasha72")
            report["comparison"][str(path)] = sha
    result = page(rev, rows, diagram, False)
    report["page"] = digest(result)
    report["template"] = digest(TEMPLATE)
    save(Path("data/metadata", rev + "-stationary.json"), report)
    if a.photos:
        page(rev, rows, diagram, True)


if __name__ == "__main__":
    main()
