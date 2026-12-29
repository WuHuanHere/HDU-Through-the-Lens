"""Generate a local, relocatable front door without moving production inputs.

Run from the project root. Only files bearing our marker and symlinks listed
in our own small manifest are maintained. Never follow a link when writing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

HOME = Path("工作台")
STAMP = "<!-- HDU local catalog v1 -->"
MOVIE = "output/xiasha76-axis/campus-master.mp4"
WIND = "output/xiasha76-wind/HDU Through the Lens - 风起下沙-v04b.mp4"
DAY = "output/xiasha76-daybreak/HDU Through the Lens - 向光跑去.mp4"
COVER = "output/xiasha76-sky/cover.png"
VIEWS = [
    (
        "01　放映与漫游",
        [
            ("向光跑去 · 终剪", DAY),
            ("向光跑去 · 放映与分镜", "output/HDU-daybreak-xiasha76.html"),
            ("向光跑去 · 离线放映包", "output/HDU-Daybreak-76.zip"),
            ("风起下沙 · V04b", WIND),
            ("逐光 · 六镜终剪", MOVIE),
            ("第 76 版放映室", "output/HDU-axis-xiasha76.html"),
            ("从南门出发 · 网页漫游", "output/HDU-walk-xiasha76.html"),
            ("分镜手册", "output/HDU-review-xiasha76.html"),
            ("固定视角看四季", "output/HDU-seasons-xiasha76.html"),
            ("四季和光影", "output/xiasha76-axis/seasonal"),
            ("月雅湖封面", COVER),
            ("雪中图书馆", "output/xiasha76-sky/winter-library.png"),
        ],
    ),
    (
        "02　场景与剪辑",
        [
            ("76 · 漫游与编辑", "scenes/xiasha76-explore.blend"),
            ("76 · 渲染母版", "scenes/xiasha76.blend"),
            ("逐光 · MP4 剪辑", "scenes/xiasha76-cut-master.blend"),
            (
                "逐光 · PNG 剪辑（需本机帧库）",
                "scenes/xiasha76-cut-master-frames.blend",
            ),
            ("风起下沙 · 摄影机", "scenes/xiasha76-wind.blend"),
            ("风起下沙 · 剪辑", "scenes/xiasha76-cut-wind.blend"),
            ("向光跑去 · B 机位", "scenes/xiasha76-daybreak-b.blend"),
            ("向光跑去 · MP4 剪辑", "scenes/xiasha76-cut-daybreak.blend"),
            (
                "向光跑去 · PNG 剪辑（需本机帧库）",
                "scenes/xiasha76-cut-daybreak-frames.blend",
            ),
            ("向光跑去 · A 机位试验", "scenes/xiasha76-daybreak.blend"),
            ("Courtyard · 通用组件库", "assets/library/Courtyard-03.blend"),
            ("各版场景原件", "scenes"),
        ],
    ),
    (
        "03　原生 4K 单镜",
        [
            (label, f"output/xiasha76-axis/{key}-3840.mp4")
            for label, key in [
                ("01　信义楼", "xinyi"),
                ("02　校内四季", "four-seasons"),
                ("03　文一苑", "wenyi"),
                ("04　藤廊", "vine-walk"),
                ("05　田径场", "sprint"),
                ("06　月雅湖", "yueya-lake"),
            ]
        ],
    ),
    (
        "04　配乐与拟音",
        [
            (
                "向光跑去 · 放映混音 B",
                "output/xiasha76-daybreak/向光跑去-放映混音-B.wav",
            ),
            ("向光跑去 · 演奏版", "output/xiasha76-daybreak/向光跑去-演奏版.wav"),
            ("向光跑去 · 拟音 B", "output/xiasha76-daybreak/向光跑去-拟音-B.wav"),
            ("向光跑去 · 署名", "output/xiasha76-daybreak/CREDITS.txt"),
            ("风起下沙 · 混音 V04b", "output/xiasha76-wind/风起下沙-放映混音-v04b.wav"),
            ("逐光 · 混音", "audio/through-sky/master.wav"),
            ("逐光 · 署名", "output/xiasha76-axis/CREDITS.txt"),
            ("分轨库", "audio"),
            ("乐队试听", "output/xiasha76-band"),
        ],
    ),
    (
        "05　历史与对照",
        [
            ("65 · 月雅湖 49265", "output/compare-65-68/xiasha65-F19-49265-4K.mp4"),
            ("65 · 原生 4K", "output/HDU Through the Lens - xiasha65 - 3840.mp4"),
            ("68 · 1080p", "output/HDU Through the Lens - xiasha68 - 1920.mp4"),
            ("65、68、76 · 运镜对照", "output/compare-65-68/xiasha76.html"),
            ("62、65 · 沥青、树影与草地", "output/HDU-materials-xiasha65.html"),
            ("72–74 · 历史放映室", "output/HDU-Through-the-Lens.html"),
            (
                "72 · 原生 4K",
                "output/xiasha72-sky/HDU Through the Lens - xiasha72 - 3840.mp4",
            ),
            ("73 · 藤廊对照", "output/xiasha73-arbor/D15-72-73.mp4"),
            (
                "74 · 旧中轴",
                "output/xiasha74-sky/HDU Through the Lens - xiasha74 - 1920.mp4",
            ),
            ("76 · 树荫版", "output/xiasha76-axis/under-canopy.mp4"),
            ("76 · 四镜版", "output/xiasha76-axis/campus-detail.mp4"),
            ("文一苑 · 藤廊六景", "output/HDU-arbor-xiasha73.html"),
            ("图书馆 · 光线和立面", "output/HDU-library-xiasha74.html"),
            ("从背面认校园", "docs/LANDMARKS-76.html"),
            ("逐帧看运动", "output/HDU-pixels-xiasha72-original-motion.html"),
        ],
    ),
    (
        "06　制作与核验",
        [
            ("工程说明", "README.md"),
            ("目录与恢复", "docs/WORKSPACE.md"),
            ("已发布附件", "docs/release/FILES.md"),
            ("下载与校验", "docs/DISTRIBUTION.md"),
            ("向光跑去 · 镜头和声音", "docs/DAYBREAK-76.md"),
            ("第 76 版 · 剪辑说明", "docs/EDITING-76.md"),
            ("构建流程", "docs/BUILD.md"),
            ("来源", "SOURCES.md"),
            ("许可", "LICENSES.md"),
            ("进度", "PROJECT_STATE.md"),
            ("待核验", "TODO.md"),
            ("源码", "scripts"),
            ("技术文档", "docs"),
            ("数据与记录", "data"),
        ],
    ),
]
MEDIA = {".mp4", ".mp3", ".wav", ".png", ".zip"}
GROUPS = (
    ("场景", "scenes", {".blend"}),
    ("影片与音轨", "output", {".mp4", ".wav", ".mp3"}),
    ("网页与封面", "output", {".html", ".png"}),
    ("放映包", "output", {".zip"}),
    ("声音素材", "audio", {".wav", ".mp3"}),
    ("源码", "scripts", {".py", ".cpp", ".sh", ".cjs", ".in"}),
    ("文档与模板", "docs", {".md", ".html", ".js", ".txt", ".in", ".svg", ".ass"}),
)


def files():
    for group, directory, extensions in GROUPS:
        for p in sorted(Path(directory).rglob("*")):
            if (
                p.suffix.lower() not in extensions
                or not p.is_file()
                or p.is_symlink()
                or p.resolve() != Path.cwd() / p
                or set(p.parts)
                & {".git", "HDU-Through-the-Lens-public", "backups", "__pycache__"}
                or (
                    p.suffix.lower() == ".zip"
                    and p != Path("output/HDU-Daybreak-76.zip")
                )
            ):
                continue
            if re.search(r"HDU-(inspect-|field-|vine-)|-private[.]html", p.name):
                continue
            yield group, p


def format_size(n):
    if n < 1048576:
        return f"{max(1, round(n / 1024))} KiB"
    return f"{n / 1048576:.1f} MiB"


def url(p):
    return quote(Path(os.path.relpath(p, HOME)).as_posix(), safe="/-._~")


def content():
    items = list(files())
    counts = Counter(k for k, _ in items)
    links, cards = {}, []
    for group, entries in VIEWS:
        rows = []
        for label, name in entries:
            p = Path(name)
            if not p.exists() or p.resolve() != Path.cwd() / p:
                continue
            kind = "目录" if p.is_dir() else p.suffix[1:].upper()
            rows.append(
                f'<a href="{url(p)}" title="{escape(name)}">{escape(label)}<small>{kind}</small></a>'
            )
            # Never open an HTML page or an editing timeline via a file
            # symlink. Both may resolve dependencies from the alias directory.
            if p.suffix in MEDIA or p.is_dir() or p.suffix == ".md":
                links[Path(group) / (label + ("" if p.is_dir() else p.suffix))] = p
        if rows:
            cards.append(f"<section><h2>{group}</h2>{''.join(rows)}</section>")
    template = (Path(__file__).parent / "workspace.html.in").read_text(encoding="utf-8")
    option = "".join(
        f'<option value="{k}">{k} · {n}</option>' for k, n in counts.items()
    )
    rows, seen = [], set()
    for k, p in items:
        if p in seen:
            raise ValueError(p)
        seen.add(p)
        rows.append(
            f'<li data-type="{k}"><a href="{url(p)}"><span>{escape(str(p))}</span>'
            f"<small>{format_size(p.stat().st_size)}</small></a></li>"
        )
    hero = next(
        (
            Path(p)
            for p in (DAY, WIND, MOVIE)
            if Path(p).is_file() and Path(p).resolve() == Path.cwd() / p
        ),
        None,
    )
    titles = {DAY: "向光跑去", WIND: "风起下沙 · V04b", MOVIE: "逐光 · 六镜终剪"}
    banner = (
        f'<a class="play" href="{url(hero)}">▶　{titles[str(hero)]}</a>' if hero else ""
    )
    if not Path(COVER).is_file():
        template = template.replace(
            'url("@COVER@")', "linear-gradient(125deg,#33565a,#132525)"
        )
    text = (
        template.replace("@COVER@", url(COVER))
        .replace("@FEATURE@", banner)
        .replace("@SECTIONS@", "".join(cards))
        .replace("@OPTIONS@", option)
        .replace("@ITEMS@", "".join(rows))
        .replace("@COUNT@", str(len(rows)))
    )
    return STAMP + "\n" + text, links


def update(check=False, html_only=False):
    if HOME.is_symlink() or HOME.exists() and not HOME.is_dir():
        raise ValueError(HOME)
    page, links = content()
    if html_only:
        links.clear()
    index, manifest = HOME / "index.html", HOME / ".links.json"
    if index.is_symlink() or manifest.is_symlink():
        raise ValueError("Invalid catalog destination")
    if index.exists() and not index.read_text(encoding="utf-8").startswith(STAMP):
        raise FileExistsError(index)
    expected = {}
    for rel, target in links.items():
        dest = HOME / rel
        if (
            dest.parent.is_symlink()
            or dest.parent.resolve() != Path.cwd() / dest.parent
        ):
            raise ValueError(dest)
        path = os.path.relpath(target, dest.parent)
        expected[str(rel)] = path
        if dest.is_symlink():
            if os.readlink(dest) != path or dest.resolve(strict=True) != target.resolve(
                strict=True
            ):
                raise FileExistsError(dest)
        elif dest.exists() or check:
            raise ValueError(f"Missing or conflicting shortcut: {dest}")
    if manifest.exists():
        old = json.loads(manifest.read_text(encoding="utf-8"))
        if set(old) - set(expected):
            raise ValueError(
                "A previous target is missing. Inspect .links.json before refreshing."
            )
    values = {
        index: page,
        manifest: json.dumps(expected, indent=2, ensure_ascii=False) + "\n",
    }
    if check:
        for path, data in values.items():
            if path.read_text(encoding="utf-8") != data:
                raise ValueError(f"Stale index: {path}")
    else:
        HOME.mkdir(exist_ok=True)
        for key, path in expected.items():
            dest = HOME / key
            if not dest.is_symlink():
                dest.parent.mkdir(exist_ok=True)
                dest.symlink_to(path, target_is_directory=links[Path(key)].is_dir())
        for path, data in values.items():
            with tempfile.NamedTemporaryFile(
                mode="w", dir=HOME, encoding="utf-8", delete=False
            ) as out:
                out.write(data)
            Path(out.name).replace(path)
    print(
        index, page.count("<li data-type="), "files,", len(links), "relative shortcuts"
    )


if __name__ == "__main__":
    if Path.cwd() != Path(__file__).resolve().parents[2]:
        raise SystemExit("Run in the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument(
        "--html-only",
        action="store_true",
        default=os.name == "nt",
        help="仅生成 HTML 索引，不创建文件快捷方式（Windows 默认）",
    )
    opt = cli.parse_args()
    update(opt.check, opt.html_only)
