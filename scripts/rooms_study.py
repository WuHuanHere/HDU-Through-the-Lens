"""Bounded native-resolution test for the fast window/foliage pass in D14.

The first nine images are three complete, chronological triples. They use
the same signed recipe and directory as the optional remaining 63 frames.
No images are fetched from the D13 shot or moved from a rejected batch.
"""

import argparse
import fcntl
from pathlib import Path
from types import SimpleNamespace

import axis_edit
import axis_uhd
import produce_sky as core

BASE = Path("renders/xiasha76-rooms-3840")
STUDY = Path("scratch/xiasha76-rooms-study")
SHOT = list(axis_edit.edit())[13]
FIRST, LAST = SHOT["first"], SHOT["last"]
CENTRES = (57409, 57401, 57353)
PILOT = tuple(i for m in CENTRES for i in (m - 1, m, m + 1))


def intervals():
    """Prioritize the measured peak and two other viewpoints, exactly once."""
    assert (FIRST, LAST, SHOT["name"]) == (57345, 57416, "D14 Rooms")
    groups = [[i - 1, i + 1] for i in CENTRES]
    start = FIRST
    for a, b in sorted(groups):
        assert start <= a <= b <= LAST
        if a > start:
            groups.append([start, a - 1])
        start = b + 1
    if start <= LAST:
        groups.append([start, LAST])
    order = [i for a, b in groups for i in range(a, b + 1)]
    assert order[: len(PILOT)] == list(PILOT)
    assert sorted(order) == list(range(FIRST, LAST + 1))
    return groups


def recipe():
    # Reuse the tested device settings. The uniform sample count is important
    # because the CPU OIDN verifier also checks the D13 sample count.
    spec = axis_uhd.plan(False)
    hd = axis_uhd.doc(axis_uhd.FEATURE / "source.json")
    spec["ranges"] = intervals()
    spec["scripts"]["rooms_study"] = core.digest(__file__)
    assert hd["sha256"] == spec["sha256"]
    assert hd["scripts"].items() <= spec["scripts"].items()
    assert hd["shots"][13]["samples"] == 48
    assert spec["shots"][13] == {**hd["shots"][13], "samples": 72}
    assert spec["shots"][12]["samples"] == spec["shots"][13]["samples"]
    assert all(i == 14 and n == 72 for i, a, b, n in core.split(spec, 2))
    for k in ("shutter", "fps", "backend", "seed", "sampling", "compositor", "denoise"):
        assert spec[k] == hd[k]
    return spec


def validate(out, spec, pilot):
    assert out.resolve() == core.ROOT / BASE
    assert axis_uhd.doc(out / "source.json") == spec
    rows = core.load_records(out, spec, True)
    want = PILOT if pilot else range(FIRST, LAST + 1)
    for i in want:
        row = rows[str(i)]
        assert row["samples"] == spec["shots"][13]["samples"]
        event = axis_uhd.doc(out / "batches" / row["batch"] / "status.json")
        assert FIRST <= event["first"] <= i <= event["last"] <= LAST
        assert event["exit"] == 0
    print("D14 VERIFIED", len(want), "OF", len(rows), flush=True)
    return rows


def run(mode, batch):
    spec = recipe()
    if mode == "plan":
        print(spec["sha256"], spec["shots"][13], spec["ranges"])
        return
    if BASE.resolve() != core.ROOT / BASE:
        raise ValueError("Expected a local, independent cache")
    if mode == "pilot":
        BASE.mkdir(parents=True, exist_ok=True)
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
    out = BASE.resolve()
    with (out / ".lock").open("a+") as fp, axis_uhd.cpu_logs(core):
        fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if mode == "pilot":
            # One native recipe lets a successful study resume without
            # another render of the trial images. Recheck before every batch.
            for _ in range(len(PILOT)):
                if (out / "source.json").is_file():
                    assert axis_uhd.doc(out / "source.json") == spec
                    rows = core.load_records(out, spec, False)
                    if all(str(i) in rows for i in PILOT):
                        break
                core.run(opts, out, spec)
        elif mode == "render":
            validate(out, spec, True)
            core.run(opts, out, spec)
        validate(out, spec, mode in ("pilot", "check-pilot"))


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != core.ROOT:
        raise SystemExit("Use checked Python in the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "mode", choices=("plan", "pilot", "check-pilot", "render", "verify")
    )
    cli.add_argument("--batch", type=int, choices=(1, 2), default=1)
    args = cli.parse_args()
    run(args.mode, args.batch)
