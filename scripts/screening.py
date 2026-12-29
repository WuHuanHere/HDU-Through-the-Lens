"""Build the offline entrance with a separate local edition for private research."""

import argparse
import os
import re
import tempfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from campus_edit import FIRST, FPS, edit
from produce_sky import ROOT, digest
from vine_movie import OUT, PAIR, SINGLE

PAGE = Path("output/HDU-Through-the-Lens.html")
PRIVATE = PAGE.with_stem(PAGE.stem + "-private")
TEMPLATE = Path("docs/screening.html")
CHAPTERS = (
    (1, "南门 · 破晓"),
    (4, "教学区 · 中轴"),
    (8, "东区 · 连廊"),
    (10, "林下自习"),
    (13, "学林街 · 四季"),
    (15, "藤廊寄梦"),
    (17, "入弯与越肩"),
    (18, "月雅湖入夜"),
)
PRIVATE_ONLY = {
    "HDU-inspect-xiasha74.html": "74 版实拍与正片",
    "HDU-field-xiasha73.html#C": "五处现场对照",
    "HDU-inspect-xiasha73-draft.html": "73 版全校实拍对照",
    "HDU-inspect-xiasha72.html": "72 版全校实拍对照",
    "compare-65-68/xiasha74.html": "74 版与 65、68、72 版运镜",
    "compare-65-68/xiasha72.html": "65、68、72 版运镜",
    "HDU-pixels-xiasha74-original-campus.html": "74 版逐镜降闪对照",
    "HDU-pixels-xiasha72-original-motion.html": "72 版原尺寸降闪对照",
}


def source(local):
    shots = list(edit())
    options = []
    for n, shot in enumerate(shots, 1):
        code = shot["name"].split()[0]
        start, subframe = divmod(shot["first"] - FIRST, FPS)
        assert code == f"D{n:02d}" and not subframe
        options.append(
            f'<option value="{code}" data-sec="{start}">{code}　{escape(shot["section"])}</option>'
        )
    buttons = []
    for n, name in CHAPTERS:
        t, f = divmod(shots[n - 1]["first"] - FIRST, FPS)
        assert f == 0
        buttons.append(
            f'<button data-time="{t}"><time>{t // 60:02d}:{t % 60:02d}</time><span>{escape(name)}</span></button>'
        )
    private = ""
    if local:
        tags = [
            f'<a href="{escape(link)}">{escape(name)}</a>'
            for link, name in PRIVATE_ONLY.items()
        ]
        private = '<div class="deck"><b>仅供本机查看</b>' + "".join(tags) + "</div>"
    page = TEMPLATE.read_text()
    for key, sub in {
        "CHAPTERS": "\n".join(buttons),
        "SHOTS": "\n".join(options),
        "NEW": quote("xiasha74-sky/HDU Through the Lens - xiasha74 - 1920.mp4"),
        "HD": quote("xiasha72-sky/HDU Through the Lens - xiasha72 - 1920.mp4"),
        "UHD": quote("xiasha72-sky/HDU Through the Lens - xiasha72 - 3840.mp4"),
        "PAIR": quote(str(OUT.name + "/" + PAIR)),
        "SINGLE": quote(str(OUT.name + "/" + SINGLE)),
        "LOCAL": private,
    }.items():
        token = f"@{key}@"
        assert token in page
        page = page.replace(token, sub)
    assert not re.search(r"@[A-Z]+@", page)
    assert all((link in page) == local for link in PRIVATE_ONLY)
    return page


class Links(HTMLParser):
    """Check both select choices, links, movie sources and offline posters."""

    def __init__(self, page=PAGE, *, study=False):
        super().__init__()
        self.page = page
        self.study = study
        self.paths = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in ("src", "href", "poster", "xlink:href") and not (
                key == "value" and tag == "option" and value and ".mp4" in value
            ):
                continue
            assert value is not None, (self.page, key)
            # The review books and the panorama use embedded model images.
            # External source citations are links, never page dependencies.
            if (
                self.study
                and tag == "img"
                and key == "src"
                and value.startswith(
                    (
                        "data:image/jpeg;base64,",
                        "data:image/png;base64,",
                        "data:image/webp;base64,",
                    )
                )
            ):
                continue
            uri = urlsplit(value)
            if (
                self.study
                and tag == "a"
                and key == "href"
                and uri.scheme in ("http", "https")
            ):
                assert uri.hostname and not (uri.username or uri.password), self.page
                continue
            assert not (uri.scheme or uri.netloc or uri.query), (self.page, value[:75])
            if not uri.path:
                assert key in ("href", "xlink:href") and uri.fragment
                continue
            rel = Path(unquote(uri.path))
            assert not rel.is_absolute() and "\\" not in str(rel)
            path = Path(os.path.normpath(self.page.parent / rel))
            assert ".." not in path.parts and ":" not in str(path), (self.page, rel)
            assert path.resolve().is_relative_to(ROOT), (self.page, rel)
            self.paths.add(path.as_posix())


def offline_links(page, content, manifest):
    parser = Links(Path(page), study=True)
    parser.feed(content)
    parser.close()
    missing = parser.paths.difference(manifest)
    if missing:
        raise ValueError((page, sorted(missing)))
    return sorted(parser.paths)


def verify(content, available=None):
    parser = Links()
    parser.feed(content)
    parser.close()
    for key in sorted(parser.paths):
        assert Path(key).is_file() and not Path(key).is_symlink(), key
        if available is not None:
            assert key in available, key
    assert len([p for p in parser.paths if p.endswith(".mp4")]) == 5
    return sorted(parser.paths)


def build(path, local, check=False):
    content = source(local)
    links = verify(content)
    if not check:
        if path.is_symlink():
            raise ValueError("refusing a symlink")
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as f:
            f.write(content)
        os.replace(f.name, path)
    assert path.read_text() == content
    print("LOCAL" if local else "PACKAGE", path, len(links), digest(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local",
        action="store_true",
        help="also write a separate page with private links",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    assert Path.cwd() == ROOT and __debug__
    build(PAGE, False, args.check)
    if args.local:
        build(PRIVATE, True, args.check)
