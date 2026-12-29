"""Export just the edited storyboard and selected render galleries for the public edition.

Input is a finished HDU-review page, never the photographic inspect page.
Reconstruct the page from an allowlist of elements. Do not copy the building
ledger, control points, plan SVG, camera traces or embedded page scripts.
"""

import argparse
import base64
import re
from html import escape, unescape
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]
STOPS = ("walk", "seasons", "run", "light")


def text(value):
    return escape(unescape(re.sub("<[^<>]+>", "", value)).strip())


def pictures(markup):
    result = []
    for m in re.finditer(r"<figure(?: [^>]*)?>(.*?)</figure>", markup, re.DOTALL):
        figure = m[1]
        files = re.findall(r'src="data:image/jpeg;base64,([0-9A-Za-z+/=]+)"', figure)
        caption = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", figure, re.DOTALL)
        if len(files) != 1 or not caption or "<button" in figure:
            continue
        image = base64.b64decode(files[0], validate=True)
        if (
            not image.startswith(b"\xff\xd8")
            or not image.endswith(b"\xff\xd9")
            or any(
                v in image
                for v in (
                    b"Exif\0",
                    b"/home/",
                    b"/Users/",
                    b"IMG2026",
                    b"codex-clipboard",
                )
            )
        ):
            raise ValueError("Unexpected image or identifying metadata")
        label = text(caption[1])
        result.append(
            f'<figure><img loading="lazy" width="1024" height="576" '
            f'src="data:image/jpeg;base64,{files[0]}" alt="{label}"><figcaption>{label}</figcaption></figure>'
        )
    return result


def make(edition):
    if edition not in (72, 74, 76):
        raise ValueError(edition)
    src = HOME / f"output/HDU-review-xiasha{edition}.html"
    if src.is_symlink() or src.resolve() != src:
        raise ValueError(src)
    html = src.read_text(encoding="utf-8")
    tabs = re.findall(
        r'<button type="button" id="D(\d\d)" data-id="\d+" data-start="([\d.]+)" data-end="([\d.]+)"[^>]*><i>([^<]+)</i><span>([^<]+)</span>',
        html,
    )
    if len(tabs) != 21 or float(tabs[-1][2]) != 96:
        raise ValueError("Expected 21 shots and 96 seconds")
    buttons, cards = [], []
    end = 0.0
    for i, (n, first, last, clock, title) in enumerate(tabs, 1):
        if n != f"{i:02d}" or float(first) != end or float(last) <= end:
            raise ValueError("Shot discontinuity")
        end = float(last)
        start = html.index(f'<section class="shot" id="shot{n}"')
        part = html[start : html.index("</section>", start)]
        meta = part.split('<p class="meta">', 1)[1].split("</p>", 1)[0]
        pics = pictures(part.split("<details", 1)[0])
        if len(pics) != 3:
            raise ValueError(f"D{n} should contain three rendered study stills")
        buttons.append(
            f'<button type="button" data-first="{first}" data-last="{last}" aria-controls="shot{n}">'
            f"<b>D{n}</b><span>{text(title)}</span><time>{text(clock)}</time></button>"
        )
        cards.append(
            f'<section id="shot{n}"{" hidden" if i > 1 else ""}><h3>D{n}　{text(title)}</h3>'
            f'<p>{text(meta)}</p><div class="strip">{"".join(pics)}</div></section>'
        )
    galleries = []
    for name in STOPS:
        start = html.index(f'<article id="{name}"')
        article = html[start : html.index("</article>", start)]
        title = text(article.split("<h2>", 1)[1].split("</h2>", 1)[0])
        intro = text(article.split("<p>", 1)[1].split("</p>", 1)[0])
        pics = pictures(article)
        if not pics:
            raise ValueError(name)
        galleries.append(
            f'<article id="{name}"><h2>{title}</h2><p>{intro}</p>'
            f'<div class="grid">{"".join(pics)}</div></article>'
        )
    del html
    walk = (
        "HDU-360-xiasha72.html" if edition == 72 else f"HDU-walk-xiasha{edition}.html"
    )
    video = f"xiasha{edition}-sky/HDU%20Through%20the%20Lens%20-%20xiasha{edition}%20-%201920.mp4"
    template = (
        Path(__file__).with_name("storyboard.html.in").read_text(encoding="utf-8")
    )
    result = (
        template.replace("@EDITION@", str(edition))
        .replace("@VIDEO@", video)
        .replace("@ROAM@", walk)
        .replace("@TABS@", "".join(buttons))
        .replace("@SHOTS@", "".join(cards))
        .replace("@ARTICLES@", "".join(galleries))
    )
    if any(
        v in result
        for v in (
            "../renders/",
            "../data/",
            "references/",
            "<svg",
            "data-geometry",
            "data-path",
            "file:///",
        )
    ):
        raise ValueError("Unexpected internal content")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    dest = options.out.resolve()
    if dest == (HOME / "output").resolve() or options.out.is_symlink():
        raise SystemExit("Use a new release directory")
    dest.mkdir(exist_ok=True, parents=True)
    for version in (76, 74, 72):
        path = dest / f"HDU-review-xiasha{version}.html"
        page = make(version)
        if path.exists():
            if path.is_symlink() or path.read_text(encoding="utf-8") != page:
                raise FileExistsError(path)
        else:
            with path.open("x", encoding="utf-8") as f:
                f.write(page)
        print(
            path.name,
            page.count("data:image/jpeg;base64,"),
            "pictures",
            path.stat().st_size,
            "bytes",
        )
