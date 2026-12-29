"""Native UHD D13 on the saved Xiasha 76 campus.

Keep the feature, single-frame tests and UHD shot in three distinct caches.
Use only measured settings for this machine. The saved compositor, shutter,
denoising passes, focus and physical camera stay the same as the feature.
"""

import argparse
import fcntl
import json
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import axis_edit
import axis_render
import produce_sky as core
from oidn_budget import CORE, MARK, VERSION, checked

EDITION = "xiasha76"
SHOT = list(axis_edit.edit())[12]
START, END = SHOT["first"], SHOT["last"]
LENGTH = END - START + 1
SAMPLES = 72
PILOT = (57153, 57237, 57336)
STUDY = Path("scratch/xiasha76-axis-uhd-study")
RAW = Path("renders/xiasha76-axis-3840")
POST = Path("renders/xiasha76-axis-post-3840")
FEATURE = Path("renders/xiasha76-sky-1920")
META = Path("data/metadata")
TRIAL_PROOF = META / "xiasha76-axis-uhd-study.json"
EXTRA = (*axis_render.SOURCES, "host_composite", "produce_sky", "axis_uhd", "worker_memory")
CPU_LIBRARY = CORE.with_name("libOpenImageDenoise_device_cpu.so." + VERSION)
TILE = 2048
standard_times = core.clean_times


def doc(path):
    return json.loads(path.read_bytes())


def cpu_times(stage, spec):
    """Validate the CPU RT filters, then the common Blender exit and frame log.

    produce_sky is source-locked to the 1080p feature. Its optional RT budget
    check is GPU-only. Cover the CPU library and actual filter creation here,
    preserving all its device, timestamp, tile, error and compositor checks.
    """
    event = doc(stage / "status.json")
    lines = (stage / "blender.log").read_text(errors="replace").splitlines()
    a, b = event["first"], event["last"]
    if (
        spec["denoise_device"] != "CPU"
        or spec["oidn_budget"]["maxMemoryMB"] != 300
        or spec["cpu_oidn_sha256"] != core.digest(CPU_LIBRARY)
        or event["samples"] != spec["shots"][12]["samples"]
        or lines.count("DENOISE CPU") != 1
        or any(x.startswith("DENOISE ") and x != "DENOISE CPU" for x in lines)
        or lines.count(MARK) < 3
        or "TBB SOFT 4000" not in lines
        or not any(x.startswith("DEVICE OPTIX ") for x in lines)
        or f"LOCKED {spec['revision']} [{a}, {b}] {spec['width']} {event['samples']}" not in lines
    ):
        return {}
    return standard_times(stage, {k: v for k, v in spec.items() if k != "oidn_budget"})


@contextmanager
def cpu_logs(module):
    """Scope this policy to the standalone UHD process, including resumes."""
    previous = module.clean_times
    try:
        module.clean_times = cpu_times
        yield
    finally:
        module.clean_times = previous


def ranges(pilot):
    assert (START, END, LENGTH) == (57153, 57344, 192)
    assert SHOT["name"] == axis_edit.CAMERA and SHOT["weather"] == "seasons"
    return [[i, i] for i in PILOT] if pilot else [[START, END]]


def plan(pilot):
    original = core.FILES, core.SHOTS
    try:
        core.FILES = [*core.FILES, *EXTRA]
        core.SHOTS = list(axis_edit.edit())
        spec = core.recipe(EDITION, 3840, SAMPLES, {}, "OPTIX", ranges(pilot), "CPU")
    finally:
        core.FILES, core.SHOTS = original
    # GPU OIDN ran out of memory at both 4096 and 2048. Keep OptiX tracing.
    spec.update(tile_size=TILE, compositor="CPU FULL", oidn_budget=checked(),
                cpu_oidn_sha256=core.digest(CPU_LIBRARY))
    assert spec["sha256"] == doc(META / "xiasha76-axis.json")["scene_sha256"]
    assert (spec["width"], spec["height"], spec["fps"]) == (3840, 2160, 24)
    assert all(row[0] == 13 for row in core.split(spec, 6))
    return spec


def trial_report(spec, out):
    assert spec["ranges"] == ranges(True) and out == STUDY
    assert spec == doc(out / "source.json")
    entries = doc(out / "frames.json")
    assert set(entries) == set(map(str, PILOT))
    stats = {}
    for f in PILOT:
        row = entries[str(f)]
        stage = out / "batches" / row["batch"]
        event = doc(stage / "status.json")
        assert event["exit"] == 0 and event["samples"] == SAMPLES
        assert row["seconds"] == cpu_times(stage, spec)[str(f)]
        assert row["sha256"] == core.inspect_png(out / f"{f}.png", spec)
        stats[str(f)] = {
            "sha256": row["sha256"],
            "seconds": row["seconds"],
            "elapsed": event["elapsed"],
            "sampled_peaks": event["peaks"],
        }
    return {
        "revision": EDITION,
        "scene_sha256": spec["sha256"],
        "spec_sha256": core.digest(out / "source.json"),
        "frames_sha256": core.digest(out / "frames.json"),
        "wh": [spec["width"], spec["height"]],
        "samples": SAMPLES,
        "denoise_device": spec["denoise_device"],
        "cpu_oidn_sha256": spec["cpu_oidn_sha256"],
        "tile_size": spec["tile_size"],
        "tests": stats,
    }


def main():
    if not __debug__ or Path.cwd() != core.ROOT:
        raise SystemExit("Run checked Python from the project root")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--batch", type=int, choices=range(1, 13), default=6)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--first-batch", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = p.parse_args()
    out = STUDY if args.pilot else RAW
    if out.is_symlink() or out.parent.is_symlink():
        p.error("Refusing a linked frame directory")
    spec = plan(args.pilot)
    opts = SimpleNamespace(
        threads=4,
        ram="10500M",
        swap="8100M",
        direct=False,
        batch=args.batch,
        verify=args.verify,
        first_batch=args.first_batch,
        retries=0 if args.pilot else 3,
    )
    if args.plan:
        print(
            out,
            spec["sha256"],
            spec["ranges"],
            len(list(core.split(spec, args.batch))),
            "batches",
        )
        return
    if not (args.pilot or args.verify):
        # The trial proves the host can actually denoise the three seasons
        # at UHD. Its PNGs never get copied over or included in the shot.
        assert trial_report(plan(True), STUDY) == doc(TRIAL_PROOF)
    if not args.verify:
        out.mkdir(parents=True, exist_ok=True)
    with (out / ".lock").open("a+") as fp:
        fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with cpu_logs(core):
            core.run(opts, out.resolve(), spec)
        if args.verify and args.pilot:
            report = trial_report(spec, out)
            if TRIAL_PROOF.exists():
                assert doc(TRIAL_PROOF) == report
            else:
                core.save(TRIAL_PROOF, report)
            print("PILOT", report["tests"])


if __name__ == "__main__":
    main()
