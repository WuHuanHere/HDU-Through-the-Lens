"""Build or verify the *private* campus working copy from the saved revision.

This module cannot release a public kit. Input provenance goes under output,
not into a resumable frame cache. It never includes reference photography,
private GIS orders, motion recordings, the legacy source MP3, generation
state, or .git history. The newer film includes its original listening copy.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from campus_assets import manifest, validate
from campus_edit import FIRST, LAST, TOTAL, edit
from film_tones import summary as tone_summary
from package import ROOT, digest, local_inputs, verify_archive, write
from PIL import Image
from route_reader import trace
from score_sky import check as check_audio
from sky_credits import credit_text
from sky_visit import check_tour, tour_files
from sky_walk import PLATES
from verify_stage import check as check_stage

META = Path("data/metadata")
TRACKED_ROOT = {
    "README.md",
    "PROJECT_STATE.md",
    "SOURCES.md",
    "TODO.md",
    "AGENTS.md",
    "LICENSE",
    "LICENSES.md",
    "requirements.txt",
    ".gitignore",
}
PREFIXES = ("data/processed/", "data/metadata/", "scripts/", "docs/", "assets/props/")


def git(*args):
    return subprocess.check_output(["git", *args])


def clean_name(p):
    q = Path(p)
    return (
        bool(q.parts)
        and not q.is_absolute()
        and ".." not in q.parts
        and "\\" not in str(p)
    )


def source_tree(tmp):
    """Freeze the last local commit, never add untracked files through a glob."""
    tracked = (
        git("ls-tree", "-r", "--name-only", "-z", "HEAD")
        .decode()
        .rstrip("\0")
        .split("\0")
    )
    result = {}
    dirty = set(
        git("diff", "--name-only", "-z", "HEAD").decode().strip("\0").split("\0")
    ) - {""}
    for key in tracked:
        assert clean_name(key) and (
            key in TRACKED_ROOT
            or key.startswith(PREFIXES)
            or key == "assets/library/blender_assets.cats.txt"
        ), key
        assert Path(key).suffix.lower() not in (
            ".zip",
            ".mp3",
            ".png",
            ".blend",
            ".mp4",
            ".amc",
            ".asf",
            ".jpg",
            ".jpeg",
            ".webp",
            ".mov",
            ".exr",
            ".hdr",
            ".pbf",
            ".npy",
            ".npz",
            ".pyc",
        ), key
        if key in dirty:
            if key != "docs/report.html":
                raise ValueError("save the project milestone before archiving: " + key)
            # This earlier report template is not used by the new book.
            item = tmp / "prior-report.html"
            item.write_bytes(git("show", "HEAD:" + key))
            result[key] = item
        else:
            result[key] = key
        path = Path(result[key])
        assert not path.is_symlink() and path.is_file(), path
        assert (
            b"/home/" + os.fsencode(Path.home().name) + b"/" not in path.read_bytes()
        ), path
    return result


def inputs(v):
    entries = local_inputs(v)
    for path, spec in manifest().items():
        assert clean_name(path), path
        src = Path("assets/cache") / path
        assert src.resolve().is_relative_to(ROOT / "assets/cache")
        validate(src.read_bytes(), spec)
        entries[str(src)] = src
    for name in ("scratch/signs.otf", f"assets/cache/{v}-epdm.png"):
        entries[name] = name
    base = Path("audio/through-sky")
    if v == "xiasha76":
        import axis_audio

        axis_audio.verify(base.parent)
    else:
        check_audio(base)
    for item in (
        "score.json",
        "CREDITS.txt",
        "flight.wav",
        "place.wav",
        "track.wav",
        "master.wav",
    ):
        path = base / item
        entries[str(path)] = path
    assert all(Path(p).is_file() and not Path(p).is_symlink() for p in entries.values())
    return entries


def movie_entries(v, width, *, from_archive=False):
    """Check finished, portable media independently of the renderer installation."""
    dest = Path("output") / (v + "-sky")
    entries = {}

    def add(path):
        assert path.is_file() and not path.is_symlink(), path
        entries[str(path)] = path

    book = Path(f"output/HDU-review-{v}.html")
    assert "../references/" not in book.read_text()
    add(book)
    for name in ("shots.csv", "CREDITS.txt"):
        add(dest / name)
    assert (dest / "CREDITS.txt").read_text() == credit_text()
    stills = META / f"{v}-covers.json"
    frames = json.loads(stills.read_text())
    assert frames["revision"] == v and frames["scene_sha256"] == digest(
        f"scenes/{v}.blend"
    )
    assert {"cover.png", "winter-library.png"} <= set(frames["pictures"])
    add(stills)
    for name, desc in frames["pictures"].items():
        assert name == Path(name).name and name.endswith(".png")
        image = dest / name
        assert digest(image) == desc["sha256"]
        with Image.open(image) as im:
            assert im.size == (3840, 2160)
            im.verify()
        add(image)
    for w in dict.fromkeys([1920, width]):
        f = META / f"film-{v}-{w}.json"
        rec = json.loads(f.read_text())
        assert (
            rec["revision"] == v
            and rec["original_width"] == width
            and rec["width"] == w
        )
        assert rec["decoded"] == rec["pts_checked"] == TOTAL and rec["keyed_cuts"] == 21
        assert rec["duration_s"] == 96 and rec["audio"]["pcm_samples"] == 4608000
        assert rec["no_graphics"] and rec["scene_sha256"] == digest(f"scenes/{v}.blend")
        path = dest / f"HDU Through the Lens - {v} - {w}.mp4"
        assert str(path) == rec["video"] and digest(path) == rec["sha256"]
        assert rec["score_sha256"] == digest("audio/through-sky/master.wav")
        assert rec["credits_sha256"] == digest(dest / "CREDITS.txt")
        add(path)
        add(f)
    editor_data = META / f"{v}-editor.json"
    editor = json.loads(editor_data.read_text())
    light = Path("scenes") / f"{v}-cut.blend"
    assert editor["revision"] == v and editor["width"] == width
    assert editor["movie"]["blend_sha256"] == digest(light)
    assert editor["movie"]["source_sha256"] == rec["sha256"]
    assert editor["movie"]["score_sha256"] == rec["score_sha256"]
    assert all(len(editor[k]["samples"]) == 63 for k in ("frames", "movie"))
    add(editor_data)
    add(light)
    evidence = dest / "provenance"
    src = Path(rec["source"])
    post = Path(rec["post_source"])
    assert src.parent == post.parent == Path("renders") and src != post
    assert src.name.startswith(v + "-") and post.name.startswith(v + "-")

    def proof(key, origin, expected):
        name = evidence / key
        where = name if from_archive else origin
        assert where.is_file() and not where.is_symlink(), where
        assert digest(where) == expected, where
        entries[str(name)] = where
        return json.loads(where.read_text())

    if v == "xiasha72":
        sphere, receipt = tour_files(v)
        survey = check_tour(v, rec["scene_sha256"])
        add(sphere)
        add(receipt)
        text = book.read_text()
        assert f'href="{sphere.name}"' in text
        add(META / f"{v}-positions.json")
        trace_data = trace(v, digest(f"scenes/{v}-explore.blend"))
        assert (
            f'<script type="application/json" id="paths">{trace_data}</script>' in text
        )
        assert text.count('id="walkFrame"') == text.count('id="traceToggle"') == 1
        from sky_spheres import FINAL as folder

        for station in survey["views"]:
            xyz = None
            for moment in station["variants"]:
                key = moment["plate"]
                pose = proof(
                    "spheres/" + key + ".json",
                    folder / (key + ".json"),
                    survey["plates"][key]["pose"],
                )
                assert all(pose[k] == value for k, value in PLATES[key].items())
                assert pose["revision"] == v and pose["camera"] == station["key"]
                assert xyz is None or xyz == pose["xyz"]
                xyz = pose["xyz"]
                assert [round(val, 2) for val in (xyz[0], -xyz[1], xyz[2])] == [
                    station[axis] for axis in "xyz"
                ]
                for axis in ("yaw", "tilt"):
                    assert round(pose[axis], 4) == station[axis]

    spec = proof("source.json", src / "source.json", rec["spec_sha256"])
    frame_list = proof("frames.json", src / "frames.json", rec["frames_sha256"])
    assert spec["sha256"] == rec["scene_sha256"] and spec["ranges"] == [[FIRST, LAST]]
    if v == "xiasha76":
        import axis_render
        import axis_repeat

        assert set(axis_render.SOURCES) <= set(spec["scripts"])
        assert spec["revision"] == v and spec["width"] == width
        assert spec["shots"][12]["samples"] == 72 and spec["shutter"] == 0.44
        axis_repeat.check_export(rec["spec_sha256"], frame_list)
        add(axis_repeat.REPORT)
        for key in ("seasons", "context"):
            excerpt = json.loads((META / f"{v}-clip-{key}.json").read_text())
            assert excerpt["source_sha256"] == rec["spec_sha256"]
    assert all(digest(f"scripts/{k}.py") == h for k, h in spec["scripts"].items())
    assert set(frame_list) == {str(i) for i in range(FIRST, LAST + 1)}
    for shot, item in zip(edit(), rec["post"], strict=True):
        a, b = shot["first"], shot["last"]
        name = f"{a}-{b}.json"
        report = proof("post/" + name, post / name, item["receipt_sha256"])
        assert report["input"]["shot"] == shot["name"] == item["name"]
        assert report["input"]["source"] == [
            frame_list[str(i)]["sha256"] for i in range(a, b + 1)
        ]
        assert report["input"]["code"] == [
            digest("scripts/" + key + ".py") for key in ("stabilize_light", "temporal")
        ]
        assert [q["frame"] for q in report["frames"]] == list(range(a, b + 1))
    for key in ("signal", "stability", "production", "matched"):
        path = META / f"{v}-{key}.json"
        add(path)
    report = json.loads((META / f"{v}-signal.json").read_text())
    assert report["sha256"] == rec["sha256"] and report["count"] >= 63
    if v in {"xiasha72", "xiasha74", "xiasha76"}:
        levels = report["levels"]
        text = book.read_text()
        assert levels["frames"] == TOTAL
        assert levels == tone_summary(levels["sequence"], list(edit()))
        assert report["count"] == len(report["observations"])
        for obs in report["observations"]:
            row = levels["sequence"][obs["frame"] - FIRST]
            assert row["frame"] == obs["frame"]
            assert abs(row["mean"] - obs["native_Y"]["mean"]) < 0.0001
            assert all(
                row[k] == obs["native_Y"][k] for k in ("below_6_pct", "above_249_pct")
            )
        assert text.count('class="framejump"') >= 2 * len(rec["post"])
        assert 'id="seek"' in text
    assert json.loads((META / f"{v}-stability.json").read_text())["frames"] == TOTAL
    paired = json.loads((META / f"{v}-matched.json").read_text())
    assert paired["frames_sha256"] == rec["frames_sha256"]
    assert paired["spec_sha256"] == rec["spec_sha256"]
    assert paired["summary"]["triples"] == TOTAL - 2 * len(rec["post"])
    for item, receipt in zip(paired["shots"], rec["post"], strict=True):
        assert item["receipt_sha256"] == receipt["receipt_sha256"]
        assert item["script_sha256"] == digest("scripts/compare_light.py")
    if v in {"xiasha72", "xiasha74", "xiasha76"}:
        path = META / f"{v}-detail.json"
        detail = json.loads(path.read_text())
        assert detail["frames_sha256"] == rec["frames_sha256"]
        assert detail["wh"] == [width, rec["height"]]
        assert detail["summary"]["interior_frames"] == TOTAL - 2 * len(rec["post"])
        assert detail["summary"]["max_abs_change"] <= 7
        for item, receipt in zip(detail["shots"], rec["post"], strict=True):
            assert item["spec_sha256"] == rec["spec_sha256"]
            assert item["receipt_sha256"] == receipt["receipt_sha256"]
            assert item["script_sha256"] == digest("scripts/verify_detail.py")
        add(path)
    if v == "xiasha72":
        native_path = META / f"{v}-native.json"
        native = json.loads(native_path.read_text())
        assert native["revision"] == v
        assert native["detail_sha256"] == digest(path)
        assert native["matched_sha256"] == digest(META / f"{v}-matched.json")
        assert native["script_sha256"] == digest("scripts/inspect_native.py")
        add(native_path)
        comparison_path = META / f"{v}-static.json"
        trial = json.loads(comparison_path.read_text())
        assert trial["trial"] and trial["scene"] == rec["scene_sha256"]
        assert len(trial["rows"]) == 10
        for row in trial["rows"].values():
            assert row["position_gap_m"] < 1e-5 and row["orientation_deg"] < 0.0001
            assert row["max_abs_change"] <= 1 and not row["over1"]
        add(comparison_path)
    return entries


def timeline_entries(v, width):
    """A separate self-contained edit with the post PNGs, never the old clips."""
    entries = {}

    def add(path, expected=None):
        path = Path(path)
        assert clean_name(path) and not path.is_symlink() and path.is_file()
        assert path.resolve().is_relative_to(ROOT)
        if expected:
            assert digest(path) == expected, path
        entries[str(path)] = path

    cut = META / f"{v}-editor.json"
    film = META / f"film-{v}-{width}.json"
    movie, editor = (json.loads(p.read_text()) for p in (film, cut))
    assert movie["revision"] == editor["revision"] == v
    assert movie["original_width"] == movie["width"] == editor["width"] == width
    assert movie["decoded"] == TOTAL and movie["no_graphics"]
    assert movie["scene_sha256"] == editor["frames"]["scene_sha256"]
    assert editor["frames"]["score_sha256"] == movie["score_sha256"]
    add(cut)
    add(film)
    add(Path("scenes") / f"{v}-cut-frames.blend", editor["frames"]["blend_sha256"])
    add(Path("output") / (v + "-sky") / "CREDITS.txt", movie["credits_sha256"])
    add("audio/through-sky/CREDITS.txt")
    add("audio/through-sky/master.wav", movie["score_sha256"])
    add(Path("output") / (v + "-sky") / "shots.csv")
    for name in ("LICENSES.md", "SOURCES.md", "LICENSE"):
        add(name)
    # Allow the PNG-only project to be reopened and checked in isolation.
    for module in (
        "cutting_room",
        "campus_edit",
        "flight_edit",
        "track_course",
        "sky_credits",
        *(("axis_edit",) if v == "xiasha76" else ()),
    ):
        path = Path("scripts") / (module + ".py")
        assert path.read_bytes() == git("show", f"HEAD:{path}")
        add(path)
    folder = Path(movie["post_source"])
    assert folder.parent == Path("renders") and folder.name.startswith(v + "-")
    stamp = hashlib.sha256()
    for s, post in zip(edit(), movie["post"], strict=True):
        a, b = s["first"], s["last"]
        path = folder / f"{a}-{b}.json"
        add(path, post["receipt_sha256"])
        stamp.update(bytes.fromhex(post["receipt_sha256"]))
        doc = json.loads(path.read_text())
        assert doc["input"]["shot"] == post["name"] == s["name"]
        for number, frame in zip(range(a, b + 1), doc["frames"], strict=True):
            assert frame["frame"] == number
            add(folder / f"{number}.png", frame["sha256"])
    assert editor["frames"]["source_sha256"] == stamp.hexdigest()
    assert sum(path.suffix == ".png" for path in entries.values()) == TOTAL
    if v == "xiasha76" and (META / "xiasha76-detail-print.json").exists():
        import frame_edit

        # The two timelines share every unaltered image. The only additional
        # PNGs are the verified, unencoded replacements in the second cut.
        for source in frame_edit.check():
            add(source)
        for source in (
            frame_edit.BLEND,
            frame_edit.REPORT,
            frame_edit.DETAIL,
            frame_edit.SHADE,
            Path("scripts/frame_edit.py"),
            Path("scripts/shadow_track.py"),
            Path("docs/EDITING-76.md"),
        ):
            add(source)
        proof = json.loads(frame_edit.REPORT.read_bytes())
        assert sum(path.suffix == ".png" for path in entries.values()) == (
            TOTAL + proof["changed"]
        )
        if (META / "xiasha76-master-print.json").exists():
            import final76

            for source in final76.review("frames", "check"):
                add(source)
            for source in (
                final76.FRAMES,
                final76.TIMELINE,
                final76.REPORT,
                final76.PROOF,
                Path("scripts/final76.py"),
            ):
                add(source)
            # The four-shot and six-shot timelines share all D13/14/15/18 images.
            assert (
                sum(path.suffix == ".png" for path in entries.values()) == TOTAL + 840
            )
            if (META / "xiasha76-wind-frames.json").is_file():
                import wind_bundle76 as wind

                for item in sorted(wind.frame_files()):
                    if item.suffix == ".py":
                        assert item.read_bytes() == git("show", f"HEAD:{item}")
                    add(item)
                assert sum(p.suffix == ".png" for p in entries.values()) == 3630
    return entries


def export(name, entries):
    print(
        "PRIVATE FILES",
        len(entries),
        sum(Path(p).stat().st_size for p in entries.values()),
        flush=True,
    )
    write(name, entries)
    output = Path("output") / (name + ".zip")
    verify_archive(output)
    output.with_suffix(".zip.sha256").write_text(f"{digest(output)}  {output.name}\n")


def diagnostic_entries(v):
    """Images only from the checked scene folders. Never take local photo paths."""
    base = Path("renders") / v
    allowed = {
        ".",
        "weather",
        "explore",
        "registration",
        "story",
        "reverse",
        "sky-watch/edit",
        "sky-watch/dusk",
        "sky-watch/rooms",
        "sky-watch/details",
        "sky-watch/snow",
    }
    out = {}
    for img in base.rglob("*.png"):
        if str(img.parent.relative_to(base)) not in allowed:
            continue
        assert img.resolve().is_relative_to(base.resolve()) and not img.is_symlink()
        out[str(img)] = img
    assert len(list((base / "registration").glob("*.png"))) == 86
    return out


def axis_files(width, diagnostic):
    """Bind the 76 viewing, navigation and comparison files to one delivery.

    The original photos and street comparison never enter the feature.
    Restrict all dependencies of the generated page to an explicit list.
    """
    import axis_clips
    import axis_compare
    import axis_desk
    import axis_edit
    import axis_plates
    import axis_pulse
    import axis_seasons
    import axis_shade
    import axis_uhd
    import axis_uhd_finish
    import place_editions
    import reference_receipt
    import study_record

    v = "xiasha76"
    assert width == 1920 and len(diagnostic) == 339
    report = axis_desk.check()
    axis = axis_desk.read(v + "-axis")
    web = axis_desk.read(v + "-web")
    leaves = axis_desk.read(v + "-web-leaves")
    assert (
        leaves["capture"] == web["capture"]
        and leaves["scene_sha256"] == web["scene_sha256"]
    )
    assert all(digest(k) == h for k, h in leaves["source"].items())
    assert axis["scene_sha256"] == digest("scenes/xiasha76.blend")
    assert axis["section"] == axis_edit.SECTION
    assert report["frames"] == TOTAL and report["comparison_frames"] == 192
    assert report["route_change"] == [57153, 57344]
    gallery = study_record.record(v, diagnostic.values())
    assert gallery == axis_desk.read(v + "-gallery")
    reference_receipt.verify(v, axis_desk.read(v + "-registration-run"))
    place_editions.verify(
        axis_desk.read(v + "-retrieval"),
        (*place_editions.EDITIONS, 76),
        current_only=True,
    )
    subprocess.run(
        [sys.executable, "scripts/roam.py", "verify"],
        env=dict(os.environ, HDU_WALK_EDITION="76"),
        check=True,
    )
    page = axis_desk.BOOK.read_text()
    trace_data = trace(v, digest("scenes/xiasha76-explore.blend"))
    assert f'<script type="application/json" id="paths">{trace_data}</script>' in page
    assert page.count('id="axisFrame"') == 1 and page.count('id="walkFrame"') == 1
    assert all(
        key not in page for key in ("HDU-field-", "HDU-inspect-", "HDU-arbor-xiasha73")
    )
    assert "HDU-walk-xiasha76.html#VineInside" in page
    assert 'id="route13"' in page and 'id="cam-ForumSouth"' in page
    assert (axis_clips.OUT / "CREDITS.txt").read_text() == credit_text()
    hd = axis_clips.inspect(axis_compare.SOUND, "seasons")
    extra = [
        axis_pulse.check(1920, hd),
        axis_desk.PAGE,
        axis_desk.REPORT,
        axis_desk.WALK,
        axis_compare.TARGET,
        axis_compare.REPORT,
        axis_shade.VIDEO,
        axis_shade.REPORT,
        axis_clips.OUT / "CREDITS.txt",
        *(axis_clips.OUT / name for _, _, name in axis_clips.CASES.values()),
        *(axis_clips.receipt(k) for k in axis_clips.CASES),
        *(
            META / f"xiasha76-{stem}.json"
            for stem in (
                "gallery",
                "web",
                "web-leaves",
                "registration-run",
                "retrieval",
                "positions",
                "axis",
                "explore-axis",
                "axis-delta",
                "pilot",
                "calendar",
                "explore-calendar",
                "d14-motion",
            )
        ),
    ]
    if str(axis_seasons.PAGE) in report["dependencies"]:
        assert axis_seasons.check()["revision"] == v
        extra.extend(
            [
                axis_seasons.PAGE,
                axis_seasons.REPORT,
                axis_plates.RECORD,
                *(axis_plates.OUT / name for name in axis_plates.SPECIMENS.values()),
            ]
        )
    import detail_print

    if str(detail_print.VIDEO) in report["dependencies"]:
        fine = detail_print.inspect()
        assert fine["scene_sha256"] == axis["scene_sha256"]
        import print_edit

        edit = print_edit.check()
        assert edit["source_sha256"] == fine["sha256"]
        extra.extend(
            [
                detail_print.VIDEO,
                detail_print.REPORT,
                print_edit.RECEIPT,
                print_edit.BLEND,
            ]
        )
    import final76

    if str(final76.VIDEO) in report["dependencies"]:
        import playback76

        assert str(detail_print.VIDEO) in report["dependencies"]
        assert playback76.receipt()["total_decoded_uhd"] == 840
        extra.append(playback76.REPORT)
        assert final76.review("movie", "check")["source_sha256"] == digest(
            final76.VIDEO
        )
        extra.extend(
            (final76.VIDEO, final76.REPORT, final76.PROOF, final76.EDITOR, final76.EDIT)
        )
    import span_cut76 as span

    if str(span.VIDEO) in report["dependencies"]:
        import span_motion76
        import span_render76

        assert str(span.BLEND) in report["dependencies"]
        assert span_motion76.check()["video_sha256"] == digest(span.VIDEO)
        extra.extend(
            (
                span.VIDEO,
                span.BLEND,
                span.MEDIA,
                span.RECORD,
                span_render76.STUDY,
                span_motion76.REPORT,
            )
        )
    if str(axis_uhd_finish.CLIP) in report["dependencies"]:
        native = axis_uhd_finish.inspect()
        assert native["scene_sha256"] == axis["scene_sha256"]
        extra.extend(
            [
                axis_pulse.check(3840, native),
                axis_uhd_finish.CLIP,
                axis_uhd_finish.REPORT,
                axis_uhd.TRIAL_PROOF,
            ]
        )
    for number, (movie, receipt) in axis_desk.native_files().items():
        if str(movie) not in report["dependencies"]:
            continue
        if number != 13:
            extra.extend((movie, receipt))
        stills = axis_desk.native_stills(number)
        assert all(str(path) in report["dependencies"] for path in stills)
        extra.extend(stills)
    dependencies = set(report["dependencies"])
    if (META / "xiasha76-wind-room.json").is_file():
        import wind_bundle76 as wind

        additional, required = wind.local_files()
        extra.extend(sorted(additional.difference(extra)))
        dependencies.update(required)
    assert all(
        path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT)
        for path in extra
    )
    assert len(set(extra)) == len(extra)
    return {str(path): path for path in extra}, dependencies


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("revision")
    arg.add_argument("--width", type=int, default=3840)
    arg.add_argument("--suffix", default="")
    sel = arg.add_mutually_exclusive_group()
    sel.add_argument(
        "--verify-local",
        action="store_true",
        help="check after unpacking; no Git required",
    )
    sel.add_argument("--check-inputs", action="store_true")
    sel.add_argument("--dry-run", action="store_true")
    sel.add_argument(
        "--png-edit",
        action="store_true",
        help="independent archive with all post frames",
    )
    opts = arg.parse_args()
    v = opts.revision
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 71
    assert re.fullmatch(r"[-a-zA-Z0-9]*", opts.suffix)
    if opts.png_edit:
        entries = timeline_entries(v, opts.width)
        with tempfile.TemporaryDirectory(prefix="sky-editor-") as folder:
            note = Path(folder) / "EDIT.txt"
            plus = (
                "四镜精细版请打开 scenes/xiasha76-cut-detail-frames.blend。\n"
                "第 2 轨带星号的片段用原生 4K 缩至高清。第 3 轨可分别关闭两处树荫效果。\n"
                "第 4、5 轨留给字幕和图形。使用说明见 docs/EDITING-76.md。\n"
                "python scripts/frame_edit.py check\n"
                "blender -b --factory-startup -t 3 scenes/xiasha76-cut-detail-frames.blend "
                "--python-exit-code 1 -P scripts/frame_edit.py -- inspect\n\n"
                if f"scenes/{v}-cut-detail-frames.blend" in entries
                else ""
            )
            if f"scenes/{v}-cut-master-frames.blend" in entries:
                plus = (
                    "《逐光》终剪打开 scenes/xiasha76-cut-master-frames.blend。六镜使用原生 4K 缩至高清。\n"
                    "python scripts/final76.py frames check\n"
                    "blender -b --factory-startup -t 3 scenes/xiasha76-cut-master-frames.blend "
                    "--python-exit-code 1 -P scripts/final76.py -- frames inspect\n\n"
                    + plus
                )
            if "scenes/xiasha76-cut-wind-frames.blend" in entries:
                plus = (
                    "新版《风起下沙》先打开 scenes/xiasha76-cut-wind-frames.blend。\n"
                    "前两轨是配乐和环境，第 3 轨为 21 组原图，第 4 轨可单独调整三处树荫。\n"
                    "时间线从第 1 帧开始。请用相机名和校园帧号共同定位。见 docs/EDITING-76.md。\n"
                    "python scripts/wind_bundle76.py --frames\n"
                    "blender -b --factory-startup -t 3 scenes/xiasha76-cut-wind-frames.blend "
                    "--python-exit-code 1 -P scripts/wind_cut76.py -- check --frames\n"
                    "请保留 output/xiasha76-wind/CREDITS.txt。\n\n"
                    + plus
                )
            note.write_text(
                f"HDU Through the Lens　{v}\n"
                "先将整个包解压到一个空目录，用 Blender 5.3.1 打开所选剪辑。\n\n"
                f"{plus}"
                f"原光比版请打开 scenes/{v}-cut-frames.blend。\n"
                "保留 renders 子目录。剪辑第 1–2304 帧对应三维工程的 56001–58304 帧。\n"
                "第 1 轨是内嵌的 48 kHz 立体声母带，第 2 轨是按镜头切开的 PNG。\n"
                "导出前另选文件名。完整三维资产和源代码在独立本地工程包。\n"
                f"仅供本地使用。请保留署名，查阅 LICENSES.md 和 output/{v}-sky/CREDITS.txt。\n"
                "Run sha256sum --check --quiet SHA256SUMS in this directory.\n"
                "可选复验命令会检查内嵌音轨、分镜和逐帧校验值。\n"
                f"blender -b --factory-startup -t 5 scenes/{v}-cut-frames.blend "
                f"--python-exit-code 1 -P scripts/cutting_room.py -- {v} "
                f"--method frames --width {opts.width} --verify\n"
            )
            entries["EDIT.txt"] = note
            export(f"HDU-{v}-edit-frames" + opts.suffix, entries)
        return
    entries = inputs(v)
    if opts.check_inputs:
        print(
            "INPUTS",
            len(entries),
            sum(Path(p).stat().st_size for p in entries.values()),
        )
        return
    check_stage(v)
    entries.update(movie_entries(v, opts.width, from_archive=opts.verify_local))
    diagnostics = diagnostic_entries(v)
    entries.update(diagnostics)
    dependencies = set()
    if v == "xiasha76":
        media, dependencies = axis_files(opts.width, diagnostics)
        entries.update(media)
    if opts.verify_local:
        lines = Path("SHA256SUMS").read_text().splitlines()
        verified = {}
        for line in lines:
            sha, name = line.split("  ", 1)
            assert clean_name(name) and Path(name).resolve().is_relative_to(ROOT)
            assert name not in verified and digest(name) == sha, name
            verified[name] = sha
        assert set(entries) <= set(verified) and TRACKED_ROOT <= set(verified)
        assert dependencies <= set(verified)
        print("LOCAL ARCHIVE INPUTS AND DELIVERY VERIFIED", len(verified))
        return
    with tempfile.TemporaryDirectory(prefix="sky-release-") as folder:
        tmp = Path(folder)
        entries.update(source_tree(tmp))
        assert dependencies <= set(entries), dependencies - set(entries)
        for stem in (
            "geometry-" + v,
            "geometry-" + v + "-explore",
            v + "-race",
            v + "-explore-reproject",
            v + "-classrooms",
            v + "-flight",
        ):
            assert f"data/metadata/{stem}.json" in entries, stem
        info = tmp / "source-revision.txt"
        entry_points = ""
        if v == "xiasha76":
            entry_points = (
                "HDU Through the Lens　/　下沙校区 · 第 76 版\n"
                "本包只供本地使用。请完整解压，保留相对目录，另存副本后编辑。\n\n"
            )
            if "scenes/xiasha76-cut-wind.blend" in entries:
                entry_points += (
                    "先打开 output/HDU-wind-xiasha76.html 看《风起下沙》。可切换原剪，单听配乐或拟音。\n"
                    "三维工程和四个新机位在 scenes/xiasha76-wind.blend。\n"
                    "单独剪辑可打开 scenes/xiasha76-cut-wind.blend。\n"
                    "逐帧调色另有独立剪辑包。两轨无损声音都已嵌入。\n\n"
                )
            entry_points += (
                "用浏览器打开 output/HDU-axis-xiasha76.html 可看《逐光》和分镜。\n"
                "从南门出发请打开 output/HDU-walk-xiasha76.html。\n"
                "用 Blender 5.3.1 打开 scenes/xiasha76-explore.blend 漫游和编辑，"
                "或打开 scenes/xiasha76.blend 进行渲染。\n"
            )
            if "scenes/xiasha76-cut-master.blend" in entries:
                entry_points += (
                    "终剪请打开 scenes/xiasha76-cut-master.blend。"
                    "如需使用压制前的原图，另解压逐帧剪辑包。\n"
                )
            if "scenes/xiasha76-cut-4k.blend" in entries:
                entry_points += (
                    "图书馆到月雅湖的原生 4K 连续片请在放映页选择「4K 连映」。"
                    "八镜时间线位于 scenes/xiasha76-cut-4k.blend。\n"
                )
            entry_points += (
                "离线构建与复验见 docs/BUILD.md。取景、实拍依据和误差见 docs/EVIDENCE-76.md。\n"
                "本机总入口、原始实拍、历史版本和完整成帧缓存留在原工作机。\n\n"
            )
        info.write_text(
            entry_points
            + "Private local reconstruction. Do not redistribute this archive.\n"
            + "Source revision "
            + git("rev-parse", "HEAD").decode()
            + "Use sha256sum --check --quiet SHA256SUMS from the extracted root.\n"
            + "See README.md, SOURCES.md, LICENSES.md and docs/BUILD.md before use.\n"
        )
        entries["LOCAL.txt"] = info
        if opts.dry_run:
            print(
                "PRIVATE FILES",
                len(entries),
                sum(Path(p).stat().st_size for p in entries.values()),
            )
        else:
            export(f"HDU-{v}-local" + opts.suffix, entries)


if __name__ == "__main__":
    main()
