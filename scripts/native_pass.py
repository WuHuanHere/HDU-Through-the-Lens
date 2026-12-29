"""Run native Cycles trials for fine structures outside the seasons and rooms.

Each independent shot starts with preselected triples. Approval to render
the rest is a separate command that requires a measurement of those trials.
Use in the project root, not in the redistributable components repository.
"""

import argparse
import fcntl
from pathlib import Path
from types import SimpleNamespace

import axis_edit
import axis_uhd
import produce_sky as core
from axis_uhd import doc

# D05, D15, D18 include the peak motion residual measured on the HD film.
# 57911 is an approximate skyline match to 65's 49265. D17 is the shoulder.
CENTRES = {5: (56480,), 15: (57493,), 17: (57723,), 18: (57911, 57849)}
SHOTS = list(axis_edit.edit())
SAMPLES = {5: 48, 15: 56, 17: 56, 18: 56}


def folder(number):
    if number not in CENTRES:
        raise ValueError(number)
    return Path(f"renders/xiasha76-d{number:02d}-3840")


def report(number):
    return axis_uhd.META / f"xiasha76-d{number:02d}-study.json"


def pilot_frames(number):
    return [n for i in CENTRES[number] for n in (i - 1, i, i + 1)]


def intervals(number):
    """Schedule pilots first, with no overlap or spill past a cut."""
    pts = pilot_frames(number)
    item = SHOTS[number - 1]
    a, b = item["first"], item["last"]
    if len(pts) != len(set(pts)) or not all(a <= p <= b for p in pts):
        raise ValueError((number, pts))
    sections = [[i - 1, i + 1] for i in CENTRES[number]]
    sections.extend([i, j] for i, j in core.gaps(a, b, {str(n) for n in pts}))
    assert sorted(i for a, b in sections for i in range(a, b + 1)) == list(
        range(a, b + 1)
    )
    return sections


def recipe(number):
    spec = axis_uhd.plan(False)
    hd = doc(axis_uhd.FEATURE / "source.json")
    spec["ranges"] = intervals(number)
    spec["scripts"]["native_pass"] = core.digest(__file__)
    assert hd["scripts"].items() <= spec["scripts"].items()
    for k in (
        "sha256",
        "shutter",
        "fps",
        "backend",
        "seed",
        "sampling",
        "compositor",
        "denoise",
    ):
        assert hd[k] == spec[k], k
    shot = hd["shots"][number - 1]
    assert shot["samples"] == SAMPLES[number]
    assert spec["shots"][number - 1] == {**shot, "samples": 72}
    assert all(k == number and n == 72 for k, _, _, n in core.split(spec, 2))
    return spec


def validate(number, spec, pilot):
    out = folder(number)
    assert out.resolve() == core.ROOT / out
    assert doc(out / "source.json") == spec
    with axis_uhd.cpu_logs(core):
        rows = core.load_records(out, spec, True)
    shot = SHOTS[number - 1]
    a, b = shot["first"], shot["last"]
    assert set(rows) <= {str(i) for i in range(a, b + 1)}
    wanted = pilot_frames(number) if pilot else range(a, b + 1)
    for i in wanted:
        row = rows[str(i)]
        event = doc(out / "batches" / row["batch"] / "status.json")
        assert event["samples"] == row["samples"] == 72 and event["exit"] == 0
        assert a <= event["first"] <= i <= event["last"] <= b
    return rows


def check_trial(number, rows):
    path = report(number)
    trial = doc(path)
    assert not path.is_symlink()
    assert trial["shot"] == SHOTS[number - 1]["name"]
    assert trial["recipe_sha256"] == core.digest(folder(number) / "source.json")
    assert [r["centre"] for r in trial["rows"]] == list(CENTRES[number])
    for k, h in trial["scripts"].items():
        assert core.digest(f"scripts/{k}.py") == h
    for i in pilot_frames(number):
        assert trial["frames"][str(i)]["native"] == rows[str(i)]["sha256"]
    return trial


def run(number, mode, batch):
    spec = recipe(number)
    if mode == "plan":
        print(spec["shots"][number - 1], spec["ranges"], spec["sha256"])
        return
    path = folder(number)
    out = path.resolve()
    if out != core.ROOT / path:
        raise ValueError("Keep each shot in its own project directory")
    if mode == "pilot":
        out.mkdir(parents=True, exist_ok=True)
    opts = SimpleNamespace(
        threads=4,
        ram="10500M",
        swap="8100M",
        direct=False,
        batch=batch,
        verify=False,
        first_batch=mode == "pilot",
        retries=0,
    )
    with (out / ".lock").open("a+") as lock, axis_uhd.cpu_logs(core):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if mode == "pilot":
            required = pilot_frames(number)
            for _ in required:
                if (out / "source.json").exists():
                    assert doc(out / "source.json") == spec
                    rows = core.load_records(out, spec, False)
                    if all(str(i) in rows for i in required):
                        break
                core.run(opts, out, spec)
        if mode in ("render", "verify"):
            check_trial(number, validate(number, spec, True))
            if mode == "render":
                core.run(opts, out, spec)
        rows = validate(number, spec, mode in ("pilot", "check-pilot"))
    print("VERIFIED", SHOTS[number - 1]["name"], mode, len(rows), flush=True)


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != core.ROOT:
        raise SystemExit("Use checked Python at project root")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("number", type=int, choices=sorted(CENTRES))
    args.add_argument(
        "mode", choices=("plan", "pilot", "check-pilot", "render", "verify")
    )
    args.add_argument("--batch", type=int, choices=(1, 2), default=1)
    opts = args.parse_args()
    run(opts.number, opts.mode, opts.batch)
