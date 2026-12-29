"""Complete just the holes in a continuous D11–D18 native 4K projection.

Read the saved 76 scene and retain all five already rendered shots. The
first three samples of each missing shot are also part of the final cache.
Run as a standalone process in the same Linux worker environment as D17.
"""

import argparse
import fcntl
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import axis_edit
import axis_uhd
import native_resume
import produce_sky as core
from axis_uhd import doc

SHOTS = tuple(axis_edit.edit())
# Centres of the largest tracked excursions in the original HD delivery.
PILOT = {11: 56999, 12: 57113, 16: 57580}
HD_SAMPLES = {11: 64, 12: 56, 16: 48}
START, END = 56985, 57968
LENGTH = END - START + 1
STUDY = Path("data/metadata/xiasha76-span-study.json")


def shot(number):
    if number not in PILOT:
        raise ValueError(number)
    return SHOTS[number - 1]


def folder(number):
    shot(number)
    return Path(f"renders/xiasha76-span-d{number}-3840")


def frames(number):
    centre = PILOT[number]
    return centre - 1, centre, centre + 1


def ranges(number):
    cut = shot(number)
    a, b = cut["first"], cut["last"]
    left, _, right = frames(number)
    assert a < left < right < b
    return [[left, right], [a, left - 1], [right + 1, b]]


def recipe(number):
    spec = axis_uhd.plan(False)
    base = doc(axis_uhd.FEATURE / "source.json")
    other = doc(axis_uhd.RAW / "source.json")
    for key, value in other.items():
        if key != "ranges" and value != spec.get(key):
            raise ValueError(f"Incompatible D13 recipe for {key}")
    spec["ranges"] = ranges(number)
    for module in ("span_render76", "native_resume"):
        spec["scripts"][module] = core.digest(f"scripts/{module}.py")
    assert base["scripts"].items() <= spec["scripts"].items()
    for key in ("sha256", "shutter", "fps", "backend", "seed", "sampling", "denoise"):
        assert base[key] == spec[key]
    old = base["shots"][number - 1]
    assert old["samples"] == HD_SAMPLES[number]
    assert spec["shots"][number - 1] == {**old, "samples": 72}
    assert all(k == number and n == 72 for k, _, _, n in core.split(spec, 1))
    return spec


def validate(number, spec, out, *, complete=False):
    if out.resolve(strict=True) != core.ROOT / folder(number):
        raise ValueError(out)
    assert doc(out / "source.json") == spec
    with axis_uhd.cpu_logs(core):
        rows = core.load_records(out, spec, True)
    item = shot(number)
    expected = {str(f) for f in range(item["first"], item["last"] + 1)}
    assert {str(f) for f in frames(number)} <= rows.keys() <= expected
    if complete:
        assert rows.keys() == expected
    for f, row in rows.items():
        batch = doc(out / "batches" / row["batch"] / "status.json")
        assert batch["exit"] == 0 and batch["samples"] == row["samples"] == 72
        assert batch["first"] == int(f) == batch["last"]
    return rows


def render(number, action):
    spec = recipe(number)
    out = (core.ROOT / folder(number)).resolve()
    if out != core.ROOT / folder(number):
        raise ValueError(out)
    keys = set(map(str, frames(number)))
    if action == "pilot":
        out.mkdir(exist_ok=True)
    opts = SimpleNamespace(
        threads=4,
        ram="11000M",
        swap="6100M",
        direct=False,
        batch=1,
        verify=False,
        first_batch=action == "pilot",
        retries=0,
    )
    with (out / ".lock").open("a+") as lock, axis_uhd.cpu_logs(core):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "pilot":
            for _ in range(len(keys)):
                if (out / "source.json").exists():
                    assert doc(out / "source.json") == spec
                    if keys <= core.load_records(out, spec, True).keys():
                        break
                if shutil.disk_usage(out).free < 16 * 2**30:
                    raise OSError("Insufficient space for a pilot")
                core.run(opts, out, spec)
        keep = validate(number, spec, out)
        if action in ("render", "verify"):
            from span_study76 import check

            check(number, keep)
            length = sum(b - a + 1 for a, b in spec["ranges"])
            if action == "render" and len(keep) < length:
                needed = 16 * 2**30 + (length - len(keep)) * 26 * 2**20
                if shutil.disk_usage(out).free < needed:
                    raise OSError("Insufficient free space for this shot")
                native_resume.render_missing(opts, out, spec)
            result = validate(number, spec, out, complete=True)
            assert all(result[k] == v for k, v in keep.items())
        else:
            result = keep
    print("SPAN VERIFIED", number, action, len(result), flush=True)


def launch(numbers, action, *, worker=False):
    if not __debug__ or Path.cwd() != core.ROOT:
        raise SystemExit("Run from project root with assertions enabled")
    if action in ("plan", "verify", "check-pilot") or worker:
        for number in numbers:
            if action == "plan":
                spec = recipe(number)
                print(number, spec["ranges"], spec["sha256"], flush=True)
            else:
                render(number, action)
        return
    scratch = core.ROOT / "scratch"
    if scratch.resolve(strict=True) != scratch or not shutil.which("blender"):
        raise ValueError("Check Blender and the project scratch directory")
    with tempfile.TemporaryDirectory(dir=scratch, prefix="span-tmp-") as tmp:
        env = native_resume.disk_environment(Path(tmp), shutil.which("blender"))
        command = [
            sys.executable,
            "scripts/worker_memory.py",
            sys.executable,
            "-u",
            "scripts/span_render76.py",
            *sys.argv[1:],
            "--worker",
        ]
        print("BLENDER TEMP", env["TMPDIR"], flush=True)
        subprocess.run(command, check=True, env=env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("plan", "pilot", "check-pilot", "render", "verify")
    )
    parser.add_argument("numbers", type=int, nargs="+", choices=sorted(PILOT))
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if len(args.numbers) != len(set(args.numbers)):
        parser.error("Choose each shot once")
    launch(args.numbers, args.action, worker=args.worker)
