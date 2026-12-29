"""Plot six local sample grids, without generating or interpolating missing hits."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
from xml.etree import ElementTree

import building_grid76 as grid
import numpy as np

OUT = Path("docs/FOOTPRINTS-76.svg")
TITLES = {
    "w512993535": "信义楼北廊",
    "w547180569": "田径场西看台",
    "w502268388": "图书馆",
    "r7465404": "体育馆",
    "w512991381": "文一苑第三餐厅",
    "r9743568": "信智楼环楼",
}


def cells(xy, z):
    """One half-metre cell per ray. Compress adjacent cells of identical colour."""
    assert grid.PITCH == 0.5 and grid.CLEAR == 1.8
    pts = xy / grid.PITCH - 0.5
    assert np.array_equal(pts, np.rint(pts))
    x, y = np.rint(pts).astype(int).T
    x, y = x - x.min(), y.max() - y
    raster = np.zeros((y.max() + 1, x.max() + 1), dtype=np.uint8)
    raster[y, x] = np.searchsorted([1800, 10_000, 25_000], z, side="right") + 1
    assert int(np.count_nonzero(raster)) == len(xy)
    paths = [[], [], [], []]
    for row, scan in enumerate(raster):
        edges = np.flatnonzero(np.diff(np.r_[0, scan, 0]))
        for a, b in itertools.pairwise(edges):
            value = int(scan[a])
            if value:
                paths[value - 1].append(f"M{a} {row}h{b - a}v1H{a}Z")
    return raster, ["".join(bits) for bits in paths]


def plate(key, xy, z, entry, number):
    assert len(z) == entry["grid"] == len(xy)
    assert hashlib.sha256(z.tobytes()).hexdigest() == entry["heights_mm_sha256"]
    raster, paths = cells(xy, z)
    assert (raster >= 2).sum() == entry["hits"]
    h, w = raster.shape
    scale = min(298 / w, 198 / h)
    width = 10 / grid.PITCH * scale
    x, y = 40 + 378 * (number % 3), 178 + 366 * (number // 3)
    miss = entry["grid"] - entry["hits"]
    items = [
        f'<g transform="translate({x} {y})">',
        f'<text class="title" y="22">{TITLES[key]}</text>',
        f'<text class="muted" y="49">{key}</text>',
        f'<g shape-rendering="crispEdges" transform="translate({(340 - w * scale) / 2:.3f} {167 - h * scale / 2:.3f}) scale({scale:.6f})">',
    ]
    for n, path in enumerate(paths):
        if path:
            items.append(f'<path class="c{n}" d="{path}"/>')
    items += [
        "</g>",
        f'<path d="M0 277v7h{width:.2f}v-7" class="bar"/>',
        f'<text class="muted" x="{width + 9:.2f}" y="289">10 m</text>',
        f'<text y="322">{entry["grid"]:,} 个点</text>',
        f'<text x="340" text-anchor="end" y="322">未命中 {miss:,}</text>',
        '<path d="M0 340H340" class="divider"/></g>',
    ]
    return "\n".join(items)


def draw(report, folder):
    items = [
        """<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc"
viewBox="0 0 1180 1004" width="1180" height="1004" xml:lang="zh-CN">
<title id="title">杭电下沙校区六处建筑的垂直取样</title>
<desc id="desc">每个色块代表模型轮廓内一个半米格点。蓝绿色按射线命中构件的高度分组，橙色表示没有命中。每图自带比例尺，均为北向上。</desc>
<style>
svg{background:#fbfaf6;font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif}
text{fill:#193337;font-size:20px;font-variant-numeric:tabular-nums}
.muted{fill:#52656a;font-size:17px}.title{font-size:24px;font-weight:600}
.hero{font-size:34px;font-weight:650}.c0{fill:#dc8c55}.c1{fill:#a5d5c9}
.c2{fill:#428c88}.c3{fill:#174c58}.bar,.divider{stroke:#46575c;stroke-width:2;fill:none}
.divider{stroke:#bbc6c3;stroke-width:1}
@media(prefers-color-scheme:dark){
svg{background:#112124}text{fill:#eef4f2}.muted{fill:#bbcecc}.bar{stroke:#d4e0df}
.divider{stroke:#537075}.c0{fill:#eca168}.c1{fill:#3f7980}.c2{fill:#6eb5ae}.c3{fill:#c5ede4}
}
</style>
<text x="40" y="57" class="hero">建筑轮廓内的垂直取样</text>
<text x="1136" y="54" text-anchor="end">第 76 版　·　各图北向上　↑</text>
<text x="40" y="103">每格 0.5 m　·　按模型中最高命中点的 Z 值着色</text>
<path class="divider" d="M40 153H1136"/>"""
    ]
    for i, (x, label) in enumerate(
        ((654, "未命中"), (768, "1.8–10 m"), (905, "10–25 m"), (1034, "≥25 m"))
    ):
        items.append(f'<rect x="{x}" y="87" width="18" height="18" class="c{i}"/>')
        items.append(f'<text x="{x + 26}" y="103">{label}</text>')
    with (
        np.load(folder / "grid.npz", allow_pickle=False) as xy,
        np.load(folder / "xiasha76.npz", allow_pickle=False) as z,
    ):
        assert (
            grid.grid_signature(folder / "grid.npz")
            == report["sources"][0]["grid_sha256"]
        )
        for i, key in enumerate(TITLES):
            items.append(plate(key, xy[key], z[key], report["buildings"][key], i))
    items.append("""<text x="40" y="935">只统计归入该编号且达到 1.8 m 的网格。未着色处在取样范围之外。每幅图的比例尺不同。</text>
<text x="40" y="972" class="muted">非官方模型检查　·　轮廓基于 © OpenStreetMap 贡献者及本项目的局部校正　·　未命中可能来自退台、空隙或分组差异</text>
</svg>""")
    result = "\n".join(items) + "\n"
    ElementTree.fromstring(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not __debug__ or Path.cwd() != grid.ROOT:
        raise SystemExit("Run from project root with assertions enabled")
    data = json.loads(grid.REPORT.read_bytes())
    grid.verify(data, grid.index.records())
    text = draw(data, args.folder)
    if args.check:
        assert OUT.read_text(encoding="utf8") == text
    else:
        with OUT.open("x", encoding="utf8") as fp:
            fp.write(text)
    print("PLATE", len(TITLES), grid.digest(OUT))
