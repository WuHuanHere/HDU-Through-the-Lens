"""Two D13 camera positions, each observed at four separate calendar frames.

The 960px studies and native UHD originals are separate, resumable runs.
Compare the saved lens, focus, Sun, calendar and actual object transform before
accepting an image. No viewpoint-specific editing or source photography.
"""

import argparse
import fcntl
import math
import shutil
from pathlib import Path

import axis_edit
from axis_render import SOURCES
from cover_plates import recipe as cover_recipe
from oidn_budget import MARK
from phenology import CONTROLS, time, year
from produce_sky import ROOT, digest, inspect_png, render_errors, save
from vine_field import capture, read

EDITION = "xiasha76"
PLACES = {"pool": 57161, "garden": 57280}
DAYS = {"spring": 57161, "summer": 57220, "autumn": 57272, "winter": 57338}
SPECIMENS = {
    f"{at}-{when}": f"{site}-{season}.png"
    for site, at in PLACES.items()
    for season, when in DAYS.items()
}
STUDY = Path("scratch/xiasha76-axis-plate-study")
WORK = Path("renders/xiasha76-axis-plates")
OUT = Path("output/xiasha76-axis/seasonal")
RECORD = Path("data/metadata/xiasha76-plates.json")
STUDY_RECORD = STUDY / "review.json"
POSE = ("eye", "quaternion", "forward", "up", "lens", "sensor", "fstop", "focus")


def settings(study):
    spec = cover_recipe(EDITION, "--cpu-oidn-300")
    for key in ("blue", "winter", "winter_frame"):
        del spec[key]
    for module in (*SOURCES, "axis_plates", "axis_plate_camera"):
        spec["scripts"][module] = digest(f"scripts/{module}.py")
    spec.update(angles=PLACES, seasons=DAYS, study=study)
    if study:
        spec.update(edge=960, width=960, height=540, samples=6)
    return spec


def check_pose(pose, spec, key):
    at, when = map(int, key.split("-"))
    assert key in SPECIMENS
    assert (pose["pose_at"], pose["season_at"]) == (at, when)
    assert all(
        pose[k] == spec[k]
        for k in ("revision", "width", "height", "samples", "tile_size")
    )
    shot = list(axis_edit.edit())[12]
    eye, aim, bank = axis_edit.pose(shot, at)
    d = math.dist(eye, aim)
    f = [(y - x) / d for x, y in zip(eye, aim, strict=True)]
    assert pose["source"] == shot["name"] and pose["lens"] == shot["lens"]
    assert pose["sensor"] == 36 and abs(shot["fstop"] - pose["fstop"]) < 1e-5
    assert abs(d - pose["focus"]) < 1e-4 and math.dist(eye, pose["eye"]) < 1e-4
    assert math.dist(f, pose["forward"]) < 1e-5
    # Blender rotates about camera +Z, with +Y as its local up axis.
    horizontal = math.hypot(f[0], f[1])
    right = [f[1] / horizontal, -f[0] / horizontal, 0]
    up = [-f[0] * f[2] / horizontal, -f[1] * f[2] / horizontal, horizontal]
    rolled = [
        u * math.cos(bank) - r * math.sin(bank) for u, r in zip(up, right, strict=True)
    ]
    assert math.dist(rolled, pose["up"]) < 1e-5
    # A consistent translation can still mask a drifting roll, or a mismatched
    # orientation recorded alongside the expected look vector. Reconstruct
    # local -Z and +Y independently from the saved Blender WXYZ rotation.
    w, x, y, z = pose["quaternion"]
    assert abs(math.hypot(w, x, y, z) - 1) < 1e-5
    view = (-2 * (x * z + w * y), 2 * (w * x - y * z), 2 * (x * x + y * y) - 1)
    top = (2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x))
    assert math.dist(view, f) < 1e-5 and math.dist(top, rolled) < 1e-5
    values, weather = year(time(when))
    assert set(pose["calendar"]) == set(CONTROLS)
    assert math.dist([pose["calendar"][name] for name in CONTROLS], values) < 1e-5
    assert abs(pose["sun"] - weather[2]) < 1e-5
    assert abs(pose["exposure"] - weather[6]) < 1e-5


def inspect(folder, spec, key, sky):
    event, log = read(folder / "status.json"), folder / "blender.log"
    assert event["exit"] == 0 and event["log"] == digest(log)
    assert event["source"] == digest(folder.parent / "source.json") and sky == "seasons"
    pose = read(folder / "pose.json")
    check_pose(pose, spec, key)
    lines = log.read_text(errors="replace").splitlines()
    assert "Blender quit" in lines and not render_errors(lines)
    assert any(r.startswith("DEVICE OPTIX ") for r in lines)
    assert lines.count("DENOISE CPU") == lines.count("COMPOSITOR CPU FULL") == 1
    assert lines.count(MARK) >= 3
    assert (
        lines.count(f"FIXED {pose['pose_at']} {pose['season_at']} {pose['tile_size']}")
        == 1
    )
    (call,) = [line for line in lines if line.startswith("RENDER ")]
    name, elapsed = call.rsplit(" ", 1)
    assert name.endswith("/view.png") and 0 < float(elapsed) <= event["seconds"]
    return {
        "pose": pose,
        "sha256": inspect_png(folder / "view.png", spec),
        "log_sha256": event["log"],
        "seconds": float(elapsed),
    }


def same_cameras(views):
    assert views.keys() == SPECIMENS.keys()
    assert len({entry["sha256"] for entry in views.values()}) == 8
    for at in PLACES.values():
        poses = [views[f"{at}-{when}"]["pose"] for when in DAYS.values()]
        assert all(row[k] == poses[0][k] for row in poses for k in POSE)
    for when in DAYS.values():
        poses = [views[f"{at}-{when}"]["pose"] for at in PLACES.values()]
        assert all(
            row[k] == poses[0][k]
            for row in poses
            for k in ("sun", "exposure", "calendar")
        )


def check():
    """An extracted copy can check all eight originals with no scratch inputs."""
    report = read(RECORD)
    spec, views = report["spec"], report["views"]
    assert spec["revision"] == EDITION and not spec["study"]
    assert spec["angles"] == PLACES and spec["seasons"] == DAYS
    assert [spec[k] for k in ("width", "height", "samples")] == [3840, 2160, 128]
    assert spec["sha256"] == digest(spec["scene"])
    assert all(digest(f"scripts/{k}.py") == s for k, s in spec["scripts"].items())
    assert report["images"] == SPECIMENS
    same_cameras(views)
    for key, name in SPECIMENS.items():
        p = OUT / name
        check_pose(views[key]["pose"], spec, key)
        assert p.is_file() and not p.is_symlink() and digest(p) == views[key]["sha256"]
    print("STILL PAIRS VERIFIED", len(views), digest(RECORD))
    return report


def run(study, verify):
    base = STUDY if study else WORK
    assert base.resolve() == ROOT / base
    spec = settings(study)
    stamp, report = base / "source.json", STUDY_RECORD if study else RECORD
    if not verify:
        base.mkdir(parents=True, exist_ok=True)
    with (base / ".lock").open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if stamp.exists():
            assert read(stamp) == spec
        else:
            assert not verify and not any(p.name != ".lock" for p in base.iterdir())
            save(stamp, spec)
        if not study and not verify:
            assert read(STUDY_RECORD)["spec"] == settings(True)
            same_cameras(read(STUDY_RECORD)["views"])
        views = {}
        for key, name in SPECIMENS.items():
            folder = base / key
            if not folder.exists() and not verify:
                work = capture(
                    base,
                    spec,
                    key,
                    "seasons",
                    4,
                    program="axis_plate_camera",
                    validate=inspect,
                    host=True,
                )
                work.rename(folder)
            assert folder.is_dir() and not folder.is_symlink()
            entry = views[key] = inspect(folder, spec, key, "seasons")
            if not study:
                target = OUT / name
                assert target.resolve() == ROOT / target
                if not verify and not target.exists():
                    OUT.mkdir(parents=True, exist_ok=True)
                    tmp = target.with_suffix(".part")
                    shutil.copyfile(folder / "view.png", tmp)
                    assert digest(tmp) == entry["sha256"]
                    tmp.replace(target)
                assert digest(target) == entry["sha256"]
            print("VERIFIED", key, name, entry["seconds"], "s", flush=True)
        same_cameras(views)
        record = {"spec": spec, "views": views, "images": SPECIMENS}
        if report.exists() or verify:
            assert read(report) == record
        else:
            save(report, record)
        if not study:
            check()


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python in the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "stage", choices=("study", "render", "study-verify", "verify", "check")
    )
    choice = cli.parse_args().stage
    if choice == "check":
        check()
    else:
        run(choice.startswith("study"), choice.endswith("verify"))
