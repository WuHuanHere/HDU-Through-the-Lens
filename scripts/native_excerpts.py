"""Export individual native 76 takes with their own sections of the local mix.

D13 and D18 have independent verified exports. Use their tested encoder,
same-angle source checks, temporal pass and UHD decoder for the other shots.
No resizing, captions, frame interpolation or extra display curves. The
temporary lossless post images live for two independent full-size readbacks.
The raw Cycles caches and the HD edit never change.
"""

import argparse
import fcntl
import shutil
import tempfile
from pathlib import Path

import axis_compare
import axis_shade
import conform_sky as film
import lake_cut
import native_pass
import rooms_study
from axis_uhd import META, doc
from produce_sky import ROOT, digest, save
from production_report import largest
from sky_credits import credit_text

NAMES = {
    5: ("xinyi", "信义楼"),
    14: ("wenyi", "文一苑"),
    15: ("vine-walk", "藤廊"),
    17: ("sprint", "田径场"),
}
WORK = Path("scratch/xiasha76-excerpts")
SIZE = (3840, 2160)
GRADE = "Scene exposure, temporal filter at native resolution, no display lift"


def files(number):
    slug, _ = NAMES[number]
    return (
        lake_cut.VIDEO.with_name(slug + "-3840.mp4"),
        META / f"xiasha76-d{number:02}-uhd.json",
    )


def code():
    return {
        **lake_cut.code(),
        **{
            name: digest(f"scripts/{name}.py")
            for name in (
                "native_excerpts",
                "resolve_shot",
                "rooms_study",
                "production_report",
            )
        },
    }


def fixed(number, scene_sha):
    shot = native_pass.SHOTS[number - 1]
    a, b = shot["first"], shot["last"]
    assert shot["name"].startswith(f"D{number:02d} ")
    trial = native_pass.report(number)
    assert not trial.is_symlink()
    pilot = doc(trial)
    if number == 14:
        keys = rooms_study.PILOT
    else:
        keys = native_pass.pilot_frames(number)
        assert pilot["shot"] == shot["name"]
    assert set(pilot["frames"]) == set(map(str, keys))
    assert all(a <= i <= b for i in keys)
    assert all(digest(f"scripts/{k}.py") == h for k, h in pilot["scripts"].items())
    return {
        "revision": "xiasha76",
        "shot": shot["name"],
        "scene_sha256": scene_sha,
        "size": list(SIZE),
        "samples": 72,
        "fps": film.FPS,
        "range": [a, b],
        "no_graphics": True,
        "video": str(files(number)[0]),
        "score_sha256": digest(film.MASTER),
        "grade": GRADE,
        "trial_sha256": digest(trial),
        "source_sha256": pilot["recipe_sha256"],
        "code": code(),
    }


def validate(data, expected):
    """The portable checks require neither a GPU nor the raw RGB frames."""
    assert all(data[k] == val for k, val in expected.items())
    a, b = expected["range"]
    count = b - a + 1
    assert count == data["decoded"] == data["pts_checked"] and count % 24 == 0
    assert data["audio"]["pcm_samples"] == 2000 * count
    assert data["accepted_batches"] > 0 and data["accepted_s"] > 0
    assert len(data["frames_sha256"]) == 64
    error, peak = data["largest_error_and_frame"]
    assert a <= peak <= b and 0 <= data["median_mean_abs_error"] <= error < 7
    for key, module in (("matched", "compare_light"), ("detail", "verify_detail")):
        row = data["quality"][key]
        assert row["receipt_sha256"] == data["post_sha256"]
        assert row["spec_sha256"] == expected["source_sha256"]
        assert row["script_sha256"] == expected["code"][module]
    matched, detail = (data["quality"][key] for key in ("matched", "detail"))
    assert 0 < matched["valid_triples"] <= matched["triples"] == count - 2
    assert detail["interior_frames"] == count - 2 and detail["max_abs_change"] <= 7


def inspect(number, *, stage=None, scene_sha=None):
    video, report = files(number)
    if stage is not None:
        video, report = stage / video.name, stage / report.name
    for path in (report, video):
        assert not path.is_symlink() and path.resolve(strict=True) == ROOT / path
    data = doc(report)
    validate(data, fixed(number, scene_sha or axis_shade.feature()["scene_sha256"]))
    assert data["bytes"] == video.stat().st_size and data["sha256"] == digest(video)
    assert data["audio_hash"] == axis_compare.audio_packets(video)
    probe = film.ffprobe(video, "-show_streams", "-show_format")
    packets = film.ffprobe(
        video,
        "-select_streams",
        "v",
        "-show_packets",
        "-show_entries",
        "packet=pts,duration,flags",
    )["packets"]
    lake_cut.stream(probe, packets, data["decoded"])
    return data


def candidate(number, stage):
    import compare_light
    import cv2 as cv
    import resolve_shot
    import stabilize_light
    import verify_detail

    cv.setNumThreads(3)
    raw, shot, sources = resolve_shot.sources(number)
    a, b = shot["first"], shot["last"]
    spec, rows = doc(raw / "source.json"), doc(raw / "frames.json")
    expected = fixed(number, spec["sha256"])
    assert expected["source_sha256"] == digest(raw / "source.json")
    assert all(sources[n]["native"] == rows[str(n)]["sha256"] for n in range(a, b + 1))
    events = [
        doc(raw / "batches" / key / "status.json")
        for key in sorted({r["batch"] for r in rows.values()})
    ]
    assert all(e["exit"] == 0 and e["samples"] == 72 for e in events)
    film.check_audio(film.AUDIO)
    movie, report = files(number)
    assert (movie.parent / "CREDITS.txt").read_text() == credit_text()
    assert shutil.disk_usage(stage).free > (b - a + 1) * 32 * 2**20 + 12 * 2**30
    post = stage / "post"
    stabilize_light.filter_shot(raw, post, a, b, tag=shot["name"])
    for name in ("detail", "matched"):
        (stage / name).mkdir()
    quality = {}
    results = {
        "detail": (
            verify_detail,
            verify_detail.check(shot, raw, post, stage / "detail", spec, rows),
        ),
        "matched": (
            compare_light,
            compare_light.measure(raw, post, stage / "matched", spec, shot, a, b, rows),
        ),
    }
    for name, (module, result) in results.items():
        assert len(result["rows"]) == b - a - 1
        quality[name] = {
            "method": module.METHOD,
            **result["inputs"],
            **result["summary"],
        }
    path = stage / movie.name
    print("ENCODING", path, flush=True)
    film.encode(post, path, SIZE[0], first=a, length=b - a + 1, crf="13", excerpt=True)
    decoded = lake_cut.readback(path, shot, post)
    data = {
        **expected,
        "sha256": digest(path),
        "bytes": path.stat().st_size,
        "frames_sha256": digest(raw / "frames.json"),
        "post_sha256": digest(post / f"{a}-{b}.json"),
        "quality": quality,
        "accepted_batches": len(events),
        "accepted_s": round(sum(e["elapsed"] for e in events), 3),
        "sampled_peaks": largest([e["peaks"] for e in events]),
        **decoded,
    }
    save(stage / report.name, data)
    assert inspect(number, stage=stage) == data
    assert lake_cut.readback(path, shot, post) == decoded
    return data


def run(number, mode):
    movie, report = files(number)
    if mode == "check":
        return inspect(number)
    assert WORK.resolve() == ROOT / WORK
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / f"d{number}.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if mode == "build":
            targets = [WORK / movie.name, WORK / report.name]
            assert not any(p.exists() or p.is_symlink() for p in targets)
            with tempfile.TemporaryDirectory(dir=WORK, prefix=f"d{number:02}-") as tmp:
                stage = Path(tmp).resolve().relative_to(ROOT)
                data = candidate(number, stage)
                for p in targets:
                    p.hardlink_to(stage / p.name)
                assert inspect(number, stage=WORK) == data
            return data
        assert mode == "keep"
        data = inspect(number, stage=WORK)
        assert not any(p.exists() or p.is_symlink() for p in (movie, report))
        for dst in (movie, report):
            origin = WORK / dst.name
            with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
                other = Path(tmp) / dst.name
                shutil.copyfile(origin, other)
                assert digest(origin) == digest(other)
                dst.hardlink_to(other)
        assert inspect(number) == data
        return data


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python at the project root")
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("shot", type=int, choices=sorted(NAMES))
    arg.add_argument("mode", choices=("build", "keep", "check"))
    args = arg.parse_args()
    result = run(args.shot, args.mode)
    print(args.mode, result["shot"], result["decoded"], result["sha256"])
