"""Build a local, two-view seasonal comparison from independent plate renders."""

import argparse
import base64
import json
import math
import re
import tempfile
from pathlib import Path

import axis_plates as plates
from campus_edit import FIRST
from produce_sky import digest, save
from sky_book import jpeg
from vine_field import read

OUT = Path("output")
PAGE = OUT / "HDU-seasons-xiasha76.html"
META = Path("data/metadata")
REPORT = META / "xiasha76-seasonal-page.json"
WALK = OUT / "HDU-walk-xiasha76.html"
BOOK = OUT / "HDU-review-xiasha76.html"
TEMPLATE, PLAYER = Path("docs/axis_seasons.html"), Path("docs/axis_seasons.js")
LABELS = {"spring": "春", "summer": "夏", "autumn": "秋", "winter": "冬"}
NOTES = {
    "pool": (
        "在问鼎广场南侧",
        "先看左边的花枝，再沿水池边缘找到三省问天。远处是图书馆。两幅图沿用穿越机刚转向水面时的倾角。",
    ),
    "garden": (
        "在读书园上方",
        "穿过石柱后，镜头指向图书馆的圆窗。比较常绿树与银杏的树梢，再看雪后仍然露出的路面。",
    ),
}


def sources(study):
    if study:
        data = read(plates.STUDY_RECORD)
        assert data["spec"]["study"]
        plates.same_cameras(data["views"])
        return data
    return plates.check()


def layout(report, *, small=True):
    spec = report["spec"]
    study = spec["study"]
    positions = read(META / "xiasha76-positions.json")
    assert positions["revision"] == "xiasha76-explore"
    info = {
        "edition": spec["revision"],
        "width": spec["width"],
        "height": spec["height"],
        "days": {k: {"label": LABELS[k], "frame": f} for k, f in plates.DAYS.items()},
        "places": {},
    }
    for site, at in plates.PLACES.items():
        title, note = NOTES[site]
        row = positions["flight"][at - FIRST]
        assert row[0] == at
        place = {"title": title, "note": note, "z": row[3], "frame": at, "images": {}}
        for day, when in plates.DAYS.items():
            key = f"{at}-{when}"
            item = report["views"][key]
            assert math.dist(item["pose"]["eye"], row[1:4]) < 0.0001
            if study:
                p = plates.STUDY / key / "view.png"
                url = str(p.relative_to(plates.STUDY))
            else:
                p = plates.OUT / plates.SPECIMENS[key]
                url = str(p.relative_to(OUT))
            assert digest(p) == item["sha256"]
            img = {"src": url}
            if small:
                img["small"] = jpeg(p, 400)
            place["images"][day] = img
        info["places"][site] = place
    return info


def document(info, *, study):
    values = {
        "QUALITY": "试拍" if study else "3840 × 2160",
        "DATA": json.dumps(
            info, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).replace("<", "\\u003c"),
        "JS": PLAYER.read_text(),
    }
    html = re.sub("@([A-Z]+)@", lambda m: values[m[1]], TEMPLATE.read_text())
    assert not any(
        term in html for term in ("../references/", "file:///", "/home/", 'src="http')
    )
    assert not re.search("@[A-Z]+@", html)
    return html


def record(page, data):
    assert not page.is_symlink()
    html = page.read_text()
    info = json.loads(
        html.split('<script id="model" type="application/json">')[1].split(
            "</script>", 1
        )[0]
    )
    assert html == document(info, study=False)
    for place in info["places"].values():
        for item in place["images"].values():
            prefix, jpg = item.pop("small").split(",", 1)
            assert prefix == "data:image/jpeg;base64"
            preview = base64.b64decode(jpg, validate=True)
            assert preview[:2] == b"\xff\xd8" and preview[-2:] == b"\xff\xd9"
    assert info == layout(data, small=False)
    refs = [
        TEMPLATE,
        PLAYER,
        Path("scripts/axis_seasons.py"),
        plates.RECORD,
        META / "xiasha76-positions.json",
        WALK,
        BOOK,
        plates.OUT.parent / "CREDITS.txt",
    ]
    assert digest(WALK) == read(META / "xiasha76-web.json")["page_sha256"]
    assert 'id="seasons"' in BOOK.read_text()
    return {
        "revision": plates.EDITION,
        "sha256": digest(page),
        "views": len(info["places"]),
        "days": len(info["days"]),
        "sources": {str(p): digest(p) for p in refs},
    }


def check():
    result = record(PAGE, sources(False))
    assert result == read(REPORT)
    print("SEASONAL PAGE VERIFIED", PAGE, result["sha256"])
    return result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use checked Python")
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--study", action="store_true")
    mode.add_argument("--check", action="store_true")
    opt = cli.parse_args()
    if opt.check:
        check()
    elif opt.study:
        (plates.STUDY / "study.html").write_text(
            document(layout(sources(True)), study=True)
        )
    else:
        if PAGE.exists() or REPORT.exists():
            raise FileExistsError(PAGE)
        data = sources(False)
        with tempfile.TemporaryDirectory(dir=OUT) as tmp:
            test = Path(tmp) / PAGE.name
            test.write_text(document(layout(data), study=False))
            proof = record(test, data)
            PAGE.hardlink_to(test)
            save(REPORT, proof)
        check()
