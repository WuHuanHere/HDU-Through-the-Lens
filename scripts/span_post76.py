"""Finish the native D11, D12, D16 fills and a restrained D15 print.

Each shot has its own temporal context. The 4K vine print starts again from
lossless Cycles frames. Its full-size luma is checked against the separately
preserved, original-grade UHD export. Only temporary RGB post frames expire.
"""

import argparse
import fcntl
import shutil
import subprocess
import tempfile
from pathlib import Path

import axis_shade
import conform_sky as film
import film_tones
import lake_cut
import native_excerpts as native
import native_pass
import span_render76 as render
import span_study76 as pilot
from axis_uhd import doc
from produce_sky import ROOT, digest, save
from production_report import largest
from sky_credits import credit_text

WORK = Path("scratch/xiasha76-span")
NEW = (11, 12, 15, 16)
SIZE = lake_cut.SIZE
CANOPY = "D15 native post, BT.709 limited Y 17..54 only, cubic toe at 0.51"


def paths(number, parent=WORK):
    if number not in NEW:
        raise ValueError(number)
    return tuple(parent / f"d{number}.{suffix}" for suffix in ("mp4", "json"))


def code():
    return {
        **native.code(),
        **pilot.codes(),
        **{k: digest(f"scripts/{k}.py") for k in ("span_post76", "axis_shade")},
    }


def fixed(number, scene_sha):
    shot = render.SHOTS[number - 1]
    if number == 15:
        _, proof = native.files(15)
        original = doc(proof)
        assert original["scene_sha256"] == scene_sha
        source = original["source_sha256"]
    else:
        proof = render.STUDY
        study = doc(proof)
        assert study["scene_sha256"] == scene_sha and study["scripts"] == pilot.codes()
        row = study["pilots"][str(number)]
        assert row["hd_replay_equal"] and row["centre"] == render.PILOT[number]
        source = row["recipe_sha256"]
    return {
        "revision": "xiasha76",
        "shot": shot["name"],
        "scene_sha256": scene_sha,
        "range": [shot["first"], shot["last"]],
        "fps": film.FPS,
        "samples": 72,
        "size": list(SIZE),
        "no_graphics": True,
        "score_sha256": digest(film.MASTER),
        "grade": CANOPY if number == 15 else native.GRADE,
        "trial_sha256": digest(proof),
        "source_sha256": source,
        "code": code(),
    }


def sources(number):
    if number == 15:
        raw = native_pass.folder(15)
        spec = native_pass.recipe(15)
        records = native_pass.validate(15, spec, False)
        native_pass.check_trial(15, records)
        assert native.inspect(15)["frames_sha256"] == digest(raw / "frames.json")
    else:
        raw = render.folder(number)
        spec = render.recipe(number)
        records = render.validate(number, spec, raw, complete=True)
        pilot.check(number, records)
    assert spec["sha256"] == axis_shade.feature()["scene_sha256"]
    assert (spec["width"], spec["height"]) == SIZE
    return raw, spec, records


def canopy_encode(post, path, first, length):
    # Author only the picture. Reuse the local, time-aligned AAC track of
    # the four-second D15 excerpt for independent inspection of this shot.
    ref, _ = native.files(15)
    assert (first, length) == (57417, 96) and axis_shade.GAINS[15] == 0.51
    convert = axis_shade.CONVERT.replace("1920:1080", "3840:2160")
    command = [
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-framerate",
        "24",
        "-start_number",
        str(first),
        "-i",
        str(post / "%05d.png"),
        "-i",
        str(ref),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        ",".join((convert, axis_shade.lut(15), axis_shade.MARK)),
        "-fps_mode",
        "passthrough",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "13",
        "-threads",
        "2",
        "-g",
        "48",
        "-force_key_frames",
        "0",
        "-color_range",
        "tv",
        "-color_primaries",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-video_track_timescale",
        "24000",
        "-c:a",
        "copy",
        "-metadata",
        f"title={film.TITLE}",
        "-metadata",
        "artist=HDU Through the Lens",
        "-metadata",
        "comment=" + credit_text().strip(),
        "-movflags",
        "+faststart",
        "-t",
        str(length // film.FPS),
        str(path),
    ]
    subprocess.run(axis_shade.FF + command, check=True)
    assert axis_shade.packets(path, "a:0") == axis_shade.packets(ref, "a:0")


def shade_metrics(original, graded):
    """Use matching full frames and compare the change in mean, not its level."""
    first, last = 57417, 57512
    expected = list(range(first, last + 1))
    for rows in (original, graded):
        assert [r["frame"] for r in rows] == expected

    def by_dark(row):
        return row["below_6_pct"]

    lift = [b["mean"] - a["mean"] for a, b in zip(original, graded, strict=True)]
    peaks = [max(rows, key=by_dark) for rows in (original, graded)]
    at = peaks[0]["frame"]
    pulse = max(abs(b - (a + c) / 2) for a, b, c in zip(lift, lift[1:], lift[2:]))
    assert -0.08 < min(lift) <= max(lift) < 3.5 and pulse < 0.5
    assert by_dark(peaks[1]) < by_dark(peaks[0])
    return {
        "before_peak": peaks[0],
        "same_frame_after": graded[at - first],
        "after_peak": peaks[1],
        "max_mean_lift": round(max(lift), 5),
        "max_added_pulse": round(pulse, 5),
    }


def shade_review(movie):
    def levels(path):
        return [
            film_tones.inspect(raw, SIZE, frame)
            for frame, raw in film_tones.planes(path, SIZE, 57417, 96)
        ]

    return shade_metrics(levels(native.files(15)[0]), levels(movie))


def finish(number, stage):
    import compare_light
    import cv2 as cv
    import stabilize_light
    import verify_detail

    cv.setNumThreads(3)
    raw, spec, records = sources(number)
    shot = render.SHOTS[number - 1]
    first, last = shot["first"], shot["last"]
    count = last - first + 1
    expected = fixed(number, spec["sha256"])
    assert expected["source_sha256"] == digest(raw / "source.json")
    film.check_audio(film.AUDIO)
    if shutil.disk_usage(stage).free < count * 30 * 2**20 + 12 * 2**30:
        raise OSError("Check scratch space before processing this shot")
    post = stage / "post"
    receipt = stabilize_light.filter_shot(raw, post, first, last, tag=shot["name"])
    assert receipt["input"]["source"] == [
        records[str(i)]["sha256"] for i in range(first, last + 1)
    ]
    for name in ("detail", "matched"):
        (stage / name).mkdir()
    checked = verify_detail.check(shot, raw, post, stage / "detail", spec, records)
    matched = compare_light.measure(
        raw, post, stage / "matched", spec, shot, first, last, records
    )
    quality = {}
    for name, module, result in (
        ("detail", verify_detail, checked),
        ("matched", compare_light, matched),
    ):
        assert len(result["rows"]) == count - 2
        quality[name] = {
            "method": module.METHOD,
            **result["inputs"],
            **result["summary"],
        }
    path, report = paths(number, stage)
    if number == 15:
        canopy_encode(post, path, first, count)
    else:
        film.encode(
            post, path, SIZE[0], first=first, length=count, crf="13", excerpt=True
        )
    verified = lake_cut.readback(path, shot, post)
    assert verified == lake_cut.readback(path, shot, post)
    batches = [
        doc(raw / "batches" / name / "status.json")
        for name in sorted({r["batch"] for r in records.values()})
    ]
    info = {
        **expected,
        "sha256": digest(path),
        "bytes": path.stat().st_size,
        "frames_sha256": digest(raw / "frames.json"),
        "post_sha256": digest(post / f"{first}-{last}.json"),
        "quality": quality,
        "accepted_batches": len(batches),
        "accepted_s": round(sum(e["elapsed"] for e in batches), 3),
        "sampled_peaks": largest([e["peaks"] for e in batches]),
        **verified,
    }
    if number == 15:
        info["shade"] = shade_review(path)
        print("VINE CURVE", info["shade"], flush=True)
    native.validate(info, expected)
    save(report, info)
    return info


def verify(number, parent=WORK):
    path, report = paths(number, parent)
    data = doc(report)
    assert all(p.is_file() and p.resolve() == ROOT / p for p in (path, report))
    native.validate(data, fixed(number, digest("scenes/xiasha76.blend")))
    assert data["sha256"] == digest(path) and data["bytes"] == path.stat().st_size
    if number == 15:
        assert shade_review(path) == data["shade"]
    return data


def run(number, bake):
    WORK.mkdir(exist_ok=True)
    assert WORK.resolve() == ROOT / WORK
    with (WORK / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        targets = paths(number)
        if bake and not all(p.is_file() for p in targets):
            if any(p.exists() or p.is_symlink() for p in targets):
                raise FileExistsError(targets)
            with tempfile.TemporaryDirectory(dir=WORK, prefix=f"post{number}-") as tmp:
                stage = Path(tmp)
                result = finish(number, stage)
                assert verify(number, stage) == result
                for source, target in zip(paths(number, stage), targets, strict=True):
                    target.hardlink_to(source)
        data = verify(number)
        print(
            "NATIVE POST VERIFIED", number, data["decoded"], data["sha256"], flush=True
        )


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Run checked Python at the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("post", "check"))
    parser.add_argument("numbers", type=int, nargs="+", choices=NEW)
    args = parser.parse_args()
    for n in args.numbers:
        run(n, args.mode == "post")
