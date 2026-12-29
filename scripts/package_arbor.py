"""Private working archive of the 72 and 74 films and 73 Wenyi revision.

Combine the three allowlists so the common textures and scores appear only
once. The lossless *full edit* is an optional, separate package_sky archive.
There is no public mode. Never copy photographs, captured video, local photo
indices, third-party data orders or Blender worker logs into this file.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import library_book
import library_delta
import place_editions
import reference_receipt
from campus_edit import edit
from package_sky import (
    TRACKED_ROOT,
    check_stage,
    clean_name,
    diagnostic_entries,
    export,
    git,
    inputs,
    movie_entries,
    source_tree,
)
from produce_sky import ROOT, digest
from route_reader import trace
from screening import PAGE, offline_links, source, verify
from sky_walk import PLATES as SPHERES
from study_record import record
from vine_delta import compare, snapshot
from vine_field import CAMERAS, SKIES, root
from vine_movie import (
    AFTER,
    BEFORE,
    CLIP,
    META,
    OUT,
    POST,
    PROOF,
    RECEIPT,
    check_published,
    post_inputs,
    read,
    require_hash,
)
from vine_movie import FILES as ARBOR_FILES

NAME = "HDU-xiasha72-73-74-local"
BOOK = Path(f"output/HDU-review-{AFTER}-draft.html")
FIELD = Path(f"output/HDU-arbor-{AFTER}.html")
STATIONS = META / f"{AFTER}-stationary.json"
STUDIES = META / f"{AFTER}-gallery.json"
DELTA = META / f"{AFTER}-vine-delta.json"
WALKS = {v: Path(f"output/HDU-walk-{v}.html") for v in (AFTER, library_book.CURRENT)}


def published_media():
    """Closed set of finished files. No glob over private workspace folders."""
    paths = {
        PAGE,
        BOOK,
        FIELD,
        *WALKS.values(),
        library_book.ALBUM,
        Path("output/HDU-360-xiasha72.html"),
    }
    paths.update(library_book.ART / (key + ".png") for key in library_book.NOTES)
    paths.update(OUT / key for key in [*ARBOR_FILES, "CREDITS.txt"])
    paths.update(
        OUT / "provenance" / (key + ".json")
        for key in ("72-post", "73-post", "detail", "frames", "matched", "source")
    )
    for v, widths in ((BEFORE, (1920, 3840)), (library_book.CURRENT, (1920,))):
        films = Path("output", v + "-sky")
        paths.add(films.parent / f"HDU-review-{v}.html")
        paths.update(films / f"HDU Through the Lens - {v} - {w}.mp4" for w in widths)
        paths.update(
            films / p
            for p in (
                "CREDITS.txt",
                "shots.csv",
                "cover.png",
                "lake-alternate.png",
                "winter-library.png",
                "winter-alternate.png",
                "provenance/source.json",
                "provenance/frames.json",
            )
        )
        paths.update(
            films / "provenance/post" / f"{s['first']}-{s['last']}.json" for s in edit()
        )
        if v == BEFORE:
            paths.update(films / "provenance/spheres" / f"{p}.json" for p in SPHERES)
    return frozenset(paths)


MEDIA = published_media()


def permitted(filename):
    p = Path(filename)
    if (
        not clean_name(p)
        or p.as_posix() != filename
        or ":" in filename
        or any(ord(c) < 32 for c in filename)
    ):
        return False
    if p.parts[0] in {"references", ".git", ".geo", ".venv"} or p.parts[:2] == (
        "data",
        "raw",
    ):
        return False
    if p.suffix.lower() in {
        ".heic",
        ".avif",
        ".mp3",
        ".zip",
        ".mov",
        ".pbf",
        ".amc",
        ".asf",
        ".pyc",
        ".log",
        ".so",
        ".dll",
        ".dylib",
        ".exe",
    }:
        return False
    if p.parts[0] == "output":
        return p in MEDIA
    if p.suffix.lower() in {".mp4", ".mkv", ".webm"}:
        return False
    return filename in TRACKED_ROOT | {"LOCAL.txt"} or p.parts[0] in {
        "docs",
        "data",
        "scripts",
        "assets",
        "scratch",
        "audio",
        "renders",
        "scenes",
    }


def field_files():
    """Read only the 18 finished photographs of the model and their poses."""
    station = read(STATIONS)
    field = read(META / f"{AFTER}-vine.json")
    spec = station["source"]
    assert station["edition"] == spec["revision"] == field["revision"] == AFTER
    assert (
        spec["sha256"] == field["scene_sha256"]
        and spec["construction"] == field["construction_sha256"]
    )
    assert not spec["trial"] and (spec["edge"], spec["samples"]) == (2048, 96)
    assert station["template"] == digest("docs/vine_compare.html")
    assert spec == read(root(AFTER) / "source.json")
    require_hash(FIELD, station["page"])
    paths = {str(p): p for p in [FIELD, STATIONS]}
    content = FIELD.read_text()
    assert (
        "../references/" not in content
        and "/home/" not in content
        and "data:image/" not in content
    )
    for name, sha in station["comparison"].items():
        assert re.fullmatch(
            r"renders/xiasha7[23]/sky-watch/details/Vine(Gate|Rows)\.png", name
        )
        require_hash(name, sha)
        assert name in content
    for file in ("views.json", "source.json"):
        p = root(AFTER) / file
        paths[str(p)] = p
    ledger = station["renders"]
    assert ledger == read(root(AFTER) / "views.json")
    assert set(ledger) == {cam + "-" + mode for cam in CAMERAS for mode in SKIES}
    for camera in CAMERAS:
        poses = []
        for sky in SKIES:
            name = camera + "-" + sky
            for file, key in (("view.png", "png"), ("pose.json", "pose")):
                path = root(AFTER) / name / file
                require_hash(path, ledger[name][key])
                paths[str(path)] = path
                if file == "view.png":
                    assert str(path) in content
                else:
                    data = read(path)
                    assert (data["camera"], data["sky"], data["samples"]) == (
                        camera,
                        sky,
                        96,
                    )
                    poses.append(
                        [
                            data[k]
                            for k in (
                                "xyz",
                                "forward",
                                "orientation",
                                "lens",
                                "width",
                                "height",
                            )
                        ]
                    )
        assert poses[0] == poses[1] == poses[2]
    return paths


def motion_files():
    report = check_published()
    files = [PROOF, OUT / "CREDITS.txt"]
    files.extend(OUT / name for name in report["files"])
    files.extend(OUT / "provenance" / name for name in report["evidence"])
    receipt = read(POST / RECEIPT)
    assert receipt == read(OUT / "provenance/73-post.json")
    post_inputs(POST, receipt, read(OUT / "provenance/frames.json"))
    files.append(POST / RECEIPT)
    files.extend(POST / f"{i}.png" for i in CLIP)
    return {str(p): p for p in files}


def library_files(local):
    v = library_book.CURRENT
    result = movie_entries(v, 1920, from_archive=local)
    result.update(library_book.verify())
    registered = META / (v + "-registration-run.json")
    reference_receipt.verify(v, read(registered))
    result[str(registered)] = registered
    place_editions.verify(read(place_editions.REPORT))
    result[str(place_editions.REPORT)] = place_editions.REPORT
    delta = library_delta.compare(
        library_delta.snapshot(Path("."), AFTER), library_delta.snapshot(Path("."), v)
    )
    assert not delta["outside_both_windows"] and not delta["paths_changed"]
    path = META / f"{v}-library-delta.json"
    assert json.loads(json.dumps(delta)) == read(path)
    book = Path("output", f"HDU-review-{v}.html").read_text()
    assert book.count('<section id="cam-') == 86
    assert "HDU-library-xiasha74.html#StudySouth-sun" in book
    track = trace(v, digest(Path("scenes", v + "-explore.blend")))
    assert f'<script type="application/json" id="paths">{track}</script>' in book
    assert "HDU-arbor-xiasha73.html#C" in book
    assert book.count('id="walkFromFrame"') == 1
    for position in (
        "ArrivalWalk",
        "StepsWalk",
        "StudySeat",
        "VineInside",
        "EastGate",
        "Lake",
        "frame-56001",
        "frame-57727",
    ):
        assert f'href="{WALKS[v].name}#{position}"' in book
    for item in (path, META / f"{v}-positions.json", META / "library-porch-study.json"):
        result[str(item)] = item
    return result


def walk_files():
    """Verify each daylight model with the paths, terrain and geometry of that edition."""
    files = [META / "xiasha73-web-replay.json"]
    for version, html in WALKS.items():
        subprocess.run(
            [sys.executable, "scripts/roam.py", "verify"],
            check=True,
            env=dict(os.environ, HDU_WALK_EDITION=version[6:]),
        )
        log = META / (version + "-web.json")
        report = read(log)
        assert report["edition"] == version and report["page_sha256"] == digest(html)
        assert report["scene_sha256"] == digest(
            Path("scenes", version + "-explore.blend")
        )
        files.extend([html, log])
    return {str(p): p for p in files}


def delivery(local):
    selected = {}
    for v in (BEFORE, AFTER, library_book.CURRENT):
        check_stage(v, study=v == AFTER)
        selected.update(inputs(v))
        images = diagnostic_entries(v)
        if v != BEFORE:
            studies = META / (v + "-gallery.json")
            assert read(studies) == record(v, images)
            selected[str(studies)] = studies
        selected.update(images)
    selected.update(movie_entries(BEFORE, 3840, from_archive=local))
    selected.update(field_files())
    selected.update(motion_files())
    selected.update(library_files(local))
    selected.update(walk_files())
    diff = compare(
        snapshot(Path(f"scratch/{BEFORE}.npz")), snapshot(Path(f"scratch/{AFTER}.npz"))
    )
    assert read(DELTA) == json.loads(json.dumps(diff))
    trail = trace(AFTER, digest(f"scenes/{AFTER}-explore.blend"))
    doc = BOOK.read_text()
    assert "../references/" not in doc and 'href="HDU-arbor-xiasha73.html#C"' in doc
    assert f'<script type="application/json" id="paths">{trail}</script>' in doc
    assert doc.count('<section id="cam-') == 86
    for p in (
        PAGE,
        BOOK,
        DELTA,
        META / f"{AFTER}-positions.json",
    ):
        selected[str(p)] = p
    assert PAGE.read_text() == source(False)
    return selected


def verify_contents(selected, manifest):
    assert TRACKED_ROOT <= set(manifest) and set(selected) <= set(manifest)
    for key in manifest:
        assert permitted(key), key
        if Path(key).parts[0] not in {"docs", "data", "scripts"} and key not in (
            TRACKED_ROOT | {"LOCAL.txt"}
        ):
            assert key in selected or key.startswith("assets/props/"), key
    present = {Path(k) for k in manifest if k.startswith("output/")}
    assert present == MEDIA, present ^ MEDIA
    verify(PAGE.read_text(), manifest)
    angles = Path("docs/places.html")
    paths = offline_links(angles, angles.read_text(), manifest)
    gallery = read(STUDIES)["images"]
    assert len([file for file in paths if file in gallery]) == 24
    for k in manifest:
        if k.startswith("output/") and k.endswith(".html"):
            doc = Path(k).read_text()
            assert (
                "../references/" not in doc
                and "IMG2026" not in doc
                and "/home/" not in doc
            )
            print("OFFLINE LINKS", k, len(offline_links(k, doc, manifest)), flush=True)
            del doc


def extracted():
    verified = {}
    for line in Path("SHA256SUMS").read_text().splitlines():
        sha, name = line.split("  ", 1)
        assert permitted(name) and name not in verified
        require_hash(name, sha)
        verified[name] = sha
    selected = delivery(True)
    verify_contents(selected, verified)
    print("VERIFIED LOCAL CAMPUS", len(verified), flush=True)


def package(dry):
    selected = delivery(False)
    with tempfile.TemporaryDirectory(prefix="campus-") as tmp:
        entries = source_tree(Path(tmp))
        for name, src in selected.items():
            if name in entries:
                assert Path(entries[name]) == Path(src), name
            entries[name] = src
        info = Path(tmp) / "LOCAL.txt"
        head = git("rev-parse", "HEAD").decode().strip()
        info.write_text(
            "HDU Through the Lens · 本机工作副本，请勿公开分发\n"
            "解压后打开 output/HDU-Through-the-Lens.html。保留相对目录。\n"
            "74 版含整校、1080p 正片、剪辑、九张 4K 建筑取景和原尺寸封面。\n"
            "72 版含 4K 正片、全景和剪辑。73 版含独立全校、藤廊单镜和 96 张后期 PNG。\n"
            "浏览器自由漫游见 output/HDU-walk-xiasha74.html，离线查看白天的简化模型。另存有第 73 版。\n"
            "校内照片对照只在原机。请看 README.md、SOURCES.md 和 LICENSES.md。\n"
            "Use sha256sum --check --quiet SHA256SUMS from the extracted root.\n"
            f"Private working copy. Do not redistribute. Source revision {head}\n"
        )
        entries["LOCAL.txt"] = info
        verify_contents(selected, entries)
        if dry:
            print(
                "PRIVATE WORKSPACE",
                len(entries),
                sum(Path(p).stat().st_size for p in entries.values()),
            )
        else:
            export(NAME, entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verify-local", action="store_true")
    group.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run from the extracted root with assertions enabled")
    if args.verify_local:
        extracted()
    else:
        package(args.dry_run)
