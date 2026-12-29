"""Build the offline 76 screening room from local verified media.

The design preview embeds trial stills only, has no active film URLs and
cannot be published. No field photographs or model textures enter this page.
"""

import argparse
import base64
import csv
import hashlib
import json
import math
import re
import tempfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import axis_clips
import axis_compare
import axis_edit
import axis_rhythm
import axis_seasons
import axis_shade
import axis_uhd_finish
import roam
import track_course
from campus_edit import FIRST, FPS, LAST, TOTAL
from produce_sky import digest, save
from roam_film import optical_table, signature
from route_reader import flight_frames
from sky_book import frames_from_movie, jpeg
from sky_credits import credit_text

META = Path("data/metadata")
OUT = Path("output")
PAGE = OUT / "HDU-axis-xiasha76.html"
REPORT = META / "xiasha76-screening.json"
DRAFT = Path("scratch/axis76/desk-check.html")
TEMPLATE = Path("docs/axis_desk.html")
PLAYER = Path("docs/axis_desk.js")
FLIGHT = (57153, 57344)
MOMENTS = (57161, 57213, 57280, 57338)
MOVIE = OUT / "xiasha76-sky/HDU Through the Lens - xiasha76 - 1920.mp4"
WALK = OUT / "HDU-walk-xiasha76.html"
BOOK = OUT / "HDU-review-xiasha76.html"
TEASERS = (
    ("春", "掠过花树", "从信义楼旁向北飞，花枝从左边掠过。"),
    ("夏", "穿过三省问天", "顺着水面压低高度，抬头看铜环。"),
    ("秋", "飞进读书园", "银杏和常绿树之间，出现了草地与长椅。"),
    ("冬", "仰望图书馆", "越过树梢，让积雪和弧墙一同入画。"),
)


def read(name):
    return json.loads((META / (name + ".json")).read_text())


def path_url(path):
    return quote(str(path.relative_to(OUT)))


def verify_media():
    film = read("film-xiasha76-1920")
    assert film["revision"] == "xiasha76" and film["video"] == str(MOVIE)
    assert film["decoded"] == film["pts_checked"] == TOTAL and film["no_graphics"]
    assert film["sha256"] == digest(MOVIE)
    assert film["scene_sha256"] == read("xiasha76-flight")["scene_sha256"]
    assert (MOVIE.parent / "CREDITS.txt").read_text() == credit_text()
    assert digest(WALK) == read("xiasha76-web")["page_sha256"]
    assert "../references/" not in BOOK.read_text()
    assert axis_edit.SECTION in BOOK.read_text()
    for key, (edition, excerpt, name) in axis_clips.CASES.items():
        result = axis_clips.inspect(axis_clips.OUT / name, key)
        assert result["score_sha256"] == film["score_sha256"]
        if edition == "xiasha76":
            assert result["scene_sha256"] == film["scene_sha256"]
            assert result["post"] == [film["post"][n - 1] for n in excerpt]
    pair = axis_compare.inspect_pair()
    assert pair["left_right"] == ["xiasha74", "xiasha76"]
    shade = axis_shade.inspect()
    assert shade["original_sha256"] == film["sha256"]
    assert shade["audio"] == film["audio"]
    return film


def mast():
    """Add the fit used in the saved model, including the central pole."""
    p = read("registration")["forum"]["params"]
    x, y = p["centre_x"], p["centre_y"]
    items = [f'<g class="question" transform="translate({x} {-y})">']
    for key in ("stair_r", "landing_r", "pool_r"):
        items.append(f'<circle r="{p[key]}"/>')
    for n in range(3):
        angle = n * math.tau / 3 - math.pi / 6
        dx = p["pier_radius"] * math.cos(angle)
        dy = p["pier_radius"] * math.sin(angle)
        items.append(f'<circle cx="{dx:.3f}" cy="{-dy:.3f}" r="1.22" class="pier"/>')
    items.append('<circle r=".56" class="pier"/></g>')
    x, y, r, h = track_course.X, track_course.Y, track_course.R, track_course.H
    items.append(
        f'<rect x="{x - r:.3f}" y="{-y - h - r:.3f}" width="{2 * r:.3f}" '
        f'height="{2 * (r + h):.3f}" rx="{r:.3f}" class="oval"/>'
    )
    return "".join(items)


def landmarks():
    from site_data import read as read_features
    from vine_bays import Site

    with (META / "buildings-xiasha76.csv").open() as handle:
        ledger = {q["osm"]: q for q in csv.DictReader(handle) if q["parcel"] != "周边"}
    assert len(ledger) == 94
    features = list(read_features())
    (lake,) = [s.g for s in features if s.uid == "w331496558" and s["name"] == "月雅湖"]
    alley = Site(features)
    ref = read("registration")
    f = ref["forum"]["params"]
    g = ref["gateway"]["params"]
    base = {
        "三省问天": [f["centre_x"], f["centre_y"]],
        "南门": [g["axis"], g["south"]],
        "田径场": [track_course.X, track_course.Y],
        "月雅湖": list(lake.centroid.coords[0]),
        "藤廊": list(alley.transform(alley.main).centroid.coords[0]),
    }
    for number, label in (
        ("w502268388", "图书馆"),
        ("r7465404", "体育馆"),
        ("w502268386", "信义楼"),
        ("r9743568", "信智楼"),
        ("w502268387", "信诚楼"),
        ("w362975664", "信博楼"),
        ("w502268385", "信仁楼"),
        ("w502268394", "信达楼"),
        ("w502268384", "信礼楼"),
        ("w502268389", "信远楼"),
        ("w502268399", "力行楼"),
        ("w502268396", "守正楼"),
        ("w502268397", "求新楼"),
        ("w502268398", "笃学楼"),
        ("w362975663", "行政楼"),
        ("w648631612", "科技馆"),
    ):
        row = ledger[number]
        assert label in row["label"]
        base[label] = [float(row["x_m"]), float(row["y_m"])]
    return base


def routes(preview):
    """Read the recorded flight. Never interpolate the XY path across a cut."""
    old = read("xiasha74-positions")
    assert old["flight"] == flight_frames("xiasha74")
    track = flight_frames("xiasha76")
    audit = read("xiasha76-flight")
    if not preview:
        positions = read("xiasha76-positions")
        web = read("xiasha76-web")
        assert positions["flight"] == track and positions["checked"] == 47573
        assert positions["scene_sha256"] == web["scene_sha256"]
        assert web["flight"]["view_signature"] == signature(optical_table(axis_edit))
    difference = [t[0] for s, t in zip(old["flight"], track, strict=True) if s != t]
    assert difference == list(range(FLIGHT[0], FLIGHT[1] + 1))
    chapters = []
    for proof, shot in zip(audit["shots"], axis_edit.edit(), strict=True):
        assert all(
            proof[k] == shot[k] for k in ("section", "name", "lens", "first", "last")
        )
        a, b = shot["first"], shot["last"]
        assert abs(proof["distance_m"] - track[b - FIRST][-1]) < 0.01
        chapters.append(
            {
                "name": shot["section"],
                "code": shot["name"].split()[0],
                "a": a,
                "b": b,
                "lens": shot["lens"],
                "beats": shot["beats"],
            }
        )
    assert chapters[0]["a"] == FIRST and chapters[-1]["b"] == LAST
    data = {
        "first": FIRST,
        "fps": FPS,
        "last": LAST,
        "shots": chapters,
        "path": track,
        "previous": old["flight"][FLIGHT[0] - FIRST : FLIGHT[1] + 1 - FIRST],
        "marks": landmarks(),
        "preview": preview,
        "rhythm": [] if preview else axis_rhythm.check(),
    }
    assert len(data["previous"]) == 192 and data["previous"][-1][0] == FLIGHT[1]
    return data


# Representative frames inside the corresponding continuous shots.
DETAIL_CUES = {
    5: ("信义楼", 56480),
    13: ("穿柱", 57237),
    14: ("文一苑", 57409),
    15: ("藤廊", 57493),
    17: ("越肩", 57723),
    18: ("月雅湖", 57911),
}

# A small lossless selection travels with the offline work package. Every
# other raw PNG stays in the Cycles cache on the rendering machine.
STILL_FRAMES = {
    5: (56480,),
    13: (57161, 57213, 57237, 57280, 57338),
    14: (57353, 57401, 57409),
    15: (57437, 57464, 57493),
    17: (57685, 57693, 57723, 57811),
    18: (57849, 57911, 57962),
}


def native_root(number):
    import axis_uhd
    import native_pass
    import rooms_study

    if number == 13:
        return axis_uhd.RAW
    if number == 14:
        return rooms_study.BASE
    return native_pass.folder(number)


def native_stills(number):
    root = native_root(number)
    return [root / "frames.json", *(root / f"{n}.png" for n in STILL_FRAMES[number])]


def verify_frames(number, proof, *, all_frames=False):
    """Bind the originals to the decoded take, not just to a folder name."""
    paths = native_stills(number)
    listing = paths[0]
    assert (
        not listing.is_symlink()
        and listing.resolve(strict=True) == Path.cwd() / listing
    )
    assert proof["frames_sha256"] == digest(listing)
    entries = json.loads(listing.read_text())
    a, b = proof["range"]
    shot = axis_shade.SHOTS[number - 1]
    assert (a, b) == (shot["first"], shot["last"])
    assert set(entries) == {str(i) for i in range(a, b + 1)}
    assert all(row["samples"] == 72 for row in entries.values())
    assert DETAIL_CUES[number][1] in STILL_FRAMES[number]
    images = (listing.parent / f"{n}.png" for n in entries) if all_frames else paths[1:]
    for path in images:
        assert not path.is_symlink() and path.resolve(strict=True) == Path.cwd() / path
        assert digest(path) == entries[path.stem]["sha256"]
        with path.open("rb") as handle:
            header = handle.read(24)
        assert header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR"
        assert [int.from_bytes(header[i : i + 4], "big") for i in (16, 20)] == [
            3840,
            2160,
        ]
    return paths


def native_files():
    """Keep direct film links and the optional native viewer on one shot list."""
    import lake_cut
    import native_excerpts

    return {
        13: (axis_uhd_finish.CLIP, axis_uhd_finish.REPORT),
        18: (lake_cut.VIDEO, lake_cut.REPORT),
        **{n: native_excerpts.files(n) for n in native_excerpts.NAMES},
    }


def native_links():
    pairs = native_files()
    links = []
    for n in sorted(pairs):
        movie, report = pairs[n]
        if n != 13 and not movie.exists() and not report.exists():
            continue
        for path in (movie, report):
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Incomplete UHD pair for D{n:02}: {path}")
        shot = axis_shade.SHOTS[n - 1]
        seconds, rem = divmod(shot["last"] - shot["first"] + 1, FPS)
        assert not rem
        name = {13: "四季穿越", 17: "起跑与越肩"}.get(n, DETAIL_CUES[n][0])
        stills = ",".join(map(str, STILL_FRAMES[n]))
        cue = DETAIL_CUES[n][1]
        links.append(
            f'<div class="take"><a href="{path_url(movie)}" data-native="D{n:02}"'
            f' data-stills="{stills}" data-root="../{native_root(n)}/">'
            f"<small>D{n:02}</small><strong>{name}</strong><span>{seconds} 秒 ↗</span></a>"
            f'<button type="button" data-original="{cue}" aria-label="查看{name}第 {cue} 帧原图">'
            f"原图 F{cue}</button></div>"
        )
    return "".join(links)


def check_native(takes, inserts):
    import lake_cut
    import native_excerpts

    pairs = native_files()
    assert set(takes) <= {f"D{n:02}" for n in pairs}
    if not takes:
        return set()
    assert "D13" in takes
    scene = read("xiasha76-flight")["scene_sha256"]
    movies = set()
    for key, (url, stills, root) in takes.items():
        n = int(key[1:])
        movie, _ = pairs[n]
        assert url == path_url(movie)
        assert stills == ",".join(map(str, STILL_FRAMES[n]))
        assert root == f"../{native_root(n)}/"
        if n == 13:
            proof = axis_uhd_finish.inspect()
        elif n == 18:
            proof = lake_cut.inspect()
        else:
            proof = native_excerpts.inspect(n, scene_sha=scene)
        assert proof["scene_sha256"] == scene
        verify_frames(n, proof)
        if str(n) in inserts:
            selected = inserts[str(n)]
            assert proof["frames_sha256"] == selected["native_frames"]
            if n == 13:
                # D13 stores its full recipe in the report, the other shots
                # use the checksum of the exact JSON written by produce_sky.
                blob = json.dumps(proof["spec"], ensure_ascii=False, indent=1) + "\n"
                assert (
                    hashlib.sha256(blob.encode()).hexdigest()
                    == selected["native_source"]
                )
            else:
                assert proof["trial_sha256"] == selected["sample_comparison_sha256"]
                assert proof["source_sha256"] == selected["native_source"]
        movies.add(movie)
    return movies


def players(preview, inserts=(), finished=(), *, span=False):
    def item(title, start, stop, file):
        return {
            "title": title,
            "a": start,
            "b": stop,
            "src": "" if preview else path_url(file),
        }

    modes = {
        "film": item("正片", FIRST, LAST, MOVIE),
        "shade": item("树荫版", FIRST, LAST, axis_shade.VIDEO),
        "seasons": item("四季穿越", *FLIGHT, axis_clips.OUT / "four-seasons.mp4"),
        "context": item(
            "连看前后镜", 57105, 57416, axis_clips.OUT / "library-to-residence.mp4"
        ),
        "compare": item("同步对照", *FLIGHT, axis_compare.TARGET),
    }

    def print_mode(title, path, selection):
        cues = []
        for number in sorted(int(k) for k in selection):
            label, frame = DETAIL_CUES[number]
            shot = axis_shade.SHOTS[number - 1]
            assert shot["first"] <= frame <= shot["last"]
            cues.append({"code": f"D{number:02d}", "label": label, "frame": frame})
        return {**item(title, FIRST, LAST, path), "cues": cues}

    if inserts:
        import detail_print

        modes["detail"] = print_mode("精细版", detail_print.VIDEO, inserts)
    if finished:
        import final76

        assert inserts and set(map(int, finished)) == final76.CHOICE.keys()
        modes["master"] = print_mode("终剪", final76.VIDEO, finished)
    if span:
        import span_cut76 as cut

        if not finished or preview:
            raise ValueError("The continuous 4K segment requires the finished film")
        modes["span"] = item("图书馆到月雅湖 · 原生 4K", cut.START, cut.END, cut.VIDEO)
    return modes


def build(preview=False, *, uhd=False, detail=False, master=False, span=False):
    if uhd and preview:
        raise ValueError("No film links in a design preview")
    include_plates = not preview and axis_seasons.PAGE.exists()
    if include_plates:
        axis_seasons.check()
    data = routes(preview)
    inserts = ()
    if detail:
        import detail_print

        assert not preview
        inserts = detail_print.inspect()["shots"]
    finished = ()
    if master:
        import final76

        assert detail and uhd and not preview
        finished = final76.inspect()["shots"]
    data["players"] = players(preview, inserts, finished, span=span)
    if preview:
        pilot = Path("scratch/xiasha76-shutter-study")
        pictures = {
            at: jpeg(pilot / f"{orig}.png", 960)
            for at, orig in zip(MOMENTS, (57153, 57233, 57280, 57336), strict=True)
        }
        warning = (
            '<div class="warning">内部排版检查　·　仅显示第 76 版试帧，未接入媒体</div>'
        )
    else:
        pictures = frames_from_movie(verify_media())
        warning = ""
    gallery = []
    for frame, (season, name, text) in zip(MOMENTS, TEASERS, strict=True):
        gallery.append(
            f'<button type="button" class="moment" data-cue="{frame}">'
            f'<img src="{pictures[frame]}" alt="{name}" loading="lazy" width="1024" height="576">'
            f'<span class="season"><b>{season}</b><strong>{name}</strong>'
            f'<small>F{frame} ↗</small></span><span class="description">{text}</span></button>'
        )
    select = []
    for shot in data["shots"]:
        minute, second = divmod((shot["a"] - FIRST) // FPS, 60)
        select.append(
            f'<option value="{shot["a"]}">{minute:02}:{second:02}　{escape(shot["name"])}</option>'
        )
    values = {
        "WARNING": warning,
        "SPANNOTE": (
            "全片第 41 至 82 秒，切换「终剪」和「4K 连映」可对看同一帧。"
            if span
            else ""
        ),
        "SPANTAB": (
            '<button type="button" data-source="span" aria-pressed="false" '
            'aria-label="图书馆到月雅湖，原生 4K，41 秒">4K<span> 连映</span><small>00:41</small></button>'
            if span
            else ""
        ),
        "SPANFILE": (
            f'<a href="{data["players"]["span"]["src"]}">图书馆到月雅湖 <span>原生 4K　41 秒</span></a>'
            if span
            else ""
        ),
        "SPANEDIT": (
            '<a href="../scenes/xiasha76-cut-4k.blend">八镜 4K 剪辑 <span>BLEND</span></a>'
            if span
            else ""
        ),
        "MASTERTAB": (
            '<button type="button" data-source="master" aria-pressed="false">终剪<small>01:36</small></button>'
            if master
            else ""
        ),
        "MASTERFILE": (
            f'<a href="{data["players"]["master"]["src"]}">逐光 · 终剪 <span>六镜精修　96 秒</span></a>'
            if master
            else ""
        ),
        "MASTEREDIT": (
            '<a href="../scenes/xiasha76-cut-master.blend">终剪工程 <span>BLEND</span></a>'
            if master
            else ""
        ),
        "DETAILEDIT": (
            '<a href="../scenes/xiasha76-cut-detail.blend">精细版剪辑 <span>BLEND</span></a>'
            if detail
            else ""
        ),
        "DETAILTAB": (
            '<button type="button" data-source="detail" aria-pressed="false">精细<span>版</span><small>01:36</small></button>'
            if detail
            else ""
        ),
        "DETAILFILE": (
            f'<a href="{data["players"]["detail"]["src"]}">逐光 · 精细版 <span>1080p　96 秒</span></a>'
            if detail
            else ""
        ),
        "PLAN": roam.plan(76) + mast(),
        "POSTER": pictures[MOMENTS[0]] if preview else pictures[FIRST],
        "GALLERY": "".join(gallery),
        "STILLS": (
            f'<a href="{path_url(axis_seasons.PAGE)}">同一机位的四季 ↗</a>'
            if include_plates
            else ""
        ),
        "UHD": native_links() if uhd else "",
        "CHAPTERS": "".join(select),
        "CONFIG": json.dumps(
            data, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).replace("<", "\\u003c"),
        "CODE": PLAYER.read_text(),
    }
    page = re.sub(r"@([A-Z]+)@", lambda m: values[m[1]], TEMPLATE.read_text())
    assert not re.search(r"@[A-Z]+@", page)
    assert not any(
        term in page for term in ("/home/", "../references/", "file:///", 'src="http')
    )
    return page


class Manifest(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.fragments = set()
        self.members = set()
        self.images = 0
        self.takes = {}

    def collect(self, raw):
        if raw.startswith("data:image/jpeg;base64,"):
            picture = base64.b64decode(raw.split(",", 1)[1], validate=True)
            assert picture[:2] == b"\xff\xd8" and picture[-2:] == b"\xff\xd9"
            self.images += 1
            return
        uri = urlsplit(raw)
        assert not uri.scheme and not uri.netloc
        if not uri.path:
            self.fragments.add(uri.fragment)
            return
        path = OUT / unquote(uri.path)
        assert (
            path.is_file()
            and not path.is_symlink()
            and path.resolve().is_relative_to(Path.cwd())
        ), path
        self.members.add(path.resolve().relative_to(Path.cwd()))

    def handle_starttag(self, tag, attrs):
        if tag == "a" and "data-native" in (values := dict(attrs)):
            key = values["data-native"]
            assert key not in self.takes
            self.takes[key] = (
                values["href"],
                values["data-stills"],
                values["data-root"],
            )
        for key, val in attrs:
            if key == "id":
                assert val not in self.ids, val
                self.ids.add(val)
            if key in ("poster", "href", "src"):
                self.collect(val)


def record(page):
    html = page.read_text()
    m = Manifest()
    m.feed(html)
    m.close()
    assert m.images == 5 and m.fragments <= m.ids
    assert not page.is_symlink() and "内部排版检查" not in html
    data = json.loads(
        html.split('<script id="data" type="application/json">')[1].split(
            "</script>", 1
        )[0]
    )
    inserts = ()
    if "detail" in data["players"]:
        import detail_print

        inserts = detail_print.inspect()["shots"]
    finished = ()
    if "master" in data["players"]:
        import final76

        finished = final76.inspect()["shots"]
        assert {int(key[1:]) for key in m.takes} == final76.CHOICE.keys()
    span = "span" in data["players"]
    assert data == {
        **routes(False),
        "players": players(False, inserts, finished, span=span),
    }
    for cfg in data["players"].values():
        m.collect(cfg["src"])
    for extra in (BOOK, WALK):
        m.collect(path_url(extra))
    for key in m.takes:
        m.members.update(native_stills(int(key[1:])))
    m.members.add(axis_rhythm.REPORT)
    files = sorted(m.members)
    if axis_seasons.PAGE in files:
        axis_seasons.check()
    movies = {MOVIE, axis_shade.VIDEO, axis_compare.TARGET}
    if inserts:
        import print_edit

        assert print_edit.BLEND in files
        print_edit.check()
        movies.add(detail_print.VIDEO)
        assert 'data-source="detail"' in html
    movies.update(axis_clips.OUT / name for _, _, name in axis_clips.CASES.values())
    if finished:
        assert final76.EDIT in files and 'data-source="master"' in html
        final76.review("movie", "check")
        movies.add(final76.VIDEO)
    if span:
        import span_cut76
        import span_finish76

        assert finished and span_cut76.BLEND in files and 'data-source="span"' in html
        assert span_cut76.check()["video_sha256"] == span_finish76.inspect()["sha256"]
        movies.add(span_cut76.VIDEO)
    movies.update(check_native(m.takes, finished or inserts))
    assert {p for p in files if p.suffix == ".mp4"} == movies
    assert (
        sum(p.suffix == ".blend" for p in files)
        == 3 + bool(inserts) + bool(finished) + span
    )
    return {
        "revision": "xiasha76",
        "sha256": digest(page),
        "bytes": page.stat().st_size,
        "dependencies": {str(p): digest(p) for p in files},
        "script_sha256": {
            str(p): digest(p) for p in (TEMPLATE, PLAYER, Path("scripts/axis_desk.py"))
        },
        "frames": len(data["path"]),
        "comparison_frames": len(data["previous"]),
        "route_change": list(FLIGHT),
    }


def check():
    verify_media()
    result = record(PAGE)
    assert result == json.loads(REPORT.read_text())
    print(
        "VERIFIED",
        PAGE,
        result["sha256"],
        len(result["dependencies"]),
        "local dependencies",
    )
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions for publishing")
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--preview", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument(
        "--with-uhd",
        action="store_true",
        help="include verified native 3840 × 2160 takes and their lossless stills",
    )
    parser.add_argument(
        "--with-detail",
        action="store_true",
        help="include the independently checked full-length fine print",
    )
    parser.add_argument(
        "--with-master",
        action="store_true",
        help="include all six UHD clips, the four-shot print and the verified six-shot finish",
    )
    parser.add_argument(
        "--with-span",
        action="store_true",
        help="add the native 41-second release and its eight-shot editor",
    )
    opt = parser.parse_args()
    if opt.with_span:
        opt.with_master = True
    if opt.with_master:
        opt.with_detail = opt.with_uhd = True
    if opt.with_detail and (opt.check or opt.preview):
        parser.error("--with-detail is a publishing option")
    if opt.check:
        check()
    elif opt.preview:
        DRAFT.parent.mkdir(parents=True, exist_ok=True)
        DRAFT.write_text(build(True))
        print("PREVIEW ONLY", DRAFT)
    else:
        if REPORT.exists() or PAGE.exists():
            raise FileExistsError(PAGE)
        with tempfile.TemporaryDirectory(dir=OUT) as temp:
            p = Path(temp, PAGE.name)
            p.write_text(
                build(
                    False,
                    uhd=opt.with_uhd,
                    detail=opt.with_detail,
                    master=opt.with_master,
                    span=opt.with_span,
                )
            )
            proof = record(p)
            PAGE.hardlink_to(p)
            save(REPORT, proof)
        check()
