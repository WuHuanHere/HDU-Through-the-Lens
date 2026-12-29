"""Render the local shelf after file, package and comparison checks.

This entry point depends on the private photo book, all the source PNGs,
the optional historical films and the two finished archives. It cannot
be exported inside the packages that it is meant to open.
"""

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import axis_desk as desk
import final76
import span_cut76 as span
import wind_desk76 as wind
from produce_sky import ROOT, digest
from sky_book import jpeg

TEMPLATE = Path("docs/start76.html.in")
PAGE = Path("output/HDU-start-xiasha76.html")
COVER = Path("output/xiasha76-sky/cover.png")
FILES = {"CAMPUS": "HDU-xiasha76-local.zip", "EDIT": "HDU-xiasha76-edit-frames.zip"}
CUES = (
    (13, 57213, "飞向三省问天"),
    (15, 57464, "藤廊里的日光"),
    (17, 57723, "掠过运动员肩头"),
    (18, 57911, "暮色中的月雅湖"),
)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = set(), set()
        self.pictures = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        assert tag not in ("script", "iframe", "object", "embed")
        if "id" in values:
            assert values["id"] not in self.ids
            self.ids.add(values["id"])
        if tag == "img":
            assert values["alt"] and values["src"].startswith("data:image/jpeg;base64,")
            self.pictures += 1
        if tag == "a":
            self.links.add(values["href"])


def check_links(page):
    links = Links()
    links.feed(page)
    links.close()
    assert links.pictures == 5 and len(links.links) >= 36
    for url in links.links:
        parts = urlsplit(url)
        assert not parts.scheme and not parts.netloc
        if not parts.path:
            assert parts.fragment in links.ids
            continue
        path = PAGE.parent / unquote(parts.path)
        assert not path.is_symlink() and path.resolve(strict=True).is_relative_to(ROOT)
        assert path.is_file() and path.stat().st_size > 0
    return len(links.links)


def timestamp(n):
    seconds, frame = divmod(n - 56001, 24)
    return f"{seconds // 60:02d}:{seconds % 60:02d}.{frame:02d}"


def build():
    assert not TEMPLATE.is_symlink() and not COVER.is_symlink()
    data = desk.check()
    assert str(final76.VIDEO) in data["dependencies"]
    assert {str(span.VIDEO), str(span.BLEND)} <= data["dependencies"].keys()
    wind.verify()
    import wind_cut76 as cut

    assert (
        digest(cut.blend(True))
        == json.loads(cut.report(True).read_bytes())["blend_sha256"]
    )
    assert data["dependencies"][str(COVER)] == digest(COVER)
    for n, (_, report) in desk.native_files().items():
        desk.verify_frames(n, json.loads(report.read_bytes()), all_frames=True)
    values = {"COVER": jpeg(COVER, 1600), "WIND": wind.public_path(wind.FILM)}
    cards = []
    for n, key, title in CUES:
        assert key in desk.STILL_FRAMES[n]
        path = desk.native_root(n) / f"{key}.png"
        assert data["dependencies"][str(path)] == digest(path)
        url = f"{desk.PAGE.name}?originals#master-F{key}"
        cards.append(
            f'<a class="frame" href="{url}"><img alt="{title}" width="640" height="360" src="{jpeg(path, 640)}">'
            f'<strong>{title}</strong><div class="row"><time datetime="PT{(key - 56001) / 24:.6f}S" title="分、秒、帧">{timestamp(key)}</time><small>F{key}</small></div></a>'
        )
    values["STILLS"] = "".join(cards)
    for key, name in FILES.items():
        path = PAGE.parent / name
        sidecar = path.with_suffix(path.suffix + ".sha256")
        assert not path.is_symlink() and not sidecar.is_symlink()
        assert sidecar.read_text() == f"{digest(path)}  {name}\n"
        values[key] = f"{path.stat().st_size / 2**30:.2f} GiB"
    page = re.sub(r"@([A-Z]+)@", lambda m: values[m[1]], TEMPLATE.read_text())
    assert not re.search(r"@[A-Z]+@|/home/|file:///", page)
    print("LOCAL LINKS", check_links(page))
    return page


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python at the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    opts = cli.parse_args()
    result = build()
    if not opts.check:
        with PAGE.open("x") as file:
            file.write(result)
    assert not PAGE.is_symlink() and PAGE.read_text() == result
    print("LOCAL SHELF", PAGE, digest(PAGE))
