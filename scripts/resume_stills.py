"""Resume a single same-version reference study in bounded Cycles batches.

Use only with the existing passing study and its preserved partial render log.
A completed image needs a completion line, full decoding, a calibrated
sensor size and the same saved study. A fresh batch is rendered off to the
side. No duplicate writes to a completed location and no partial publication
if Cycles fails to exit cleanly. Nothing is run after this process exits.
"""

import argparse
import json
import os
import re
import resource
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image
from produce_sky import ROOT, digest, render_errors, save
from studies import models
from study_record import from_logs


def checked(path, dimensions):
    if path.is_symlink() or not path.is_file():
        raise ValueError(path)
    with Image.open(path) as im:
        assert list(im.size) == dimensions and im.mode == "RGB" and im.format == "PNG"
        im.load()
    return digest(path)


def state(revision, previous):
    assert re.fullmatch(r"xiasha[0-9]+", revision) and int(revision[6:]) >= 73
    scene = Path("scenes", revision + "-explore.blend")
    folder = Path("renders", revision, "registration")
    saved = json.loads(Path("data/metadata", scene.stem + "-flight.json").read_text())
    assert (
        not scene.is_symlink()
        and not saved["issues"]
        and digest(scene) == saved["scene_sha256"]
    )
    sizes = {
        k: row["dimensions"]
        for group in models(int(revision[6:])).values()
        for k, row in group["cameras"].items()
    }
    assert len(sizes) == 86 and all(
        re.fullmatch("[A-Za-z0-9]+", name) for name in sizes
    )
    times = from_logs(previous, revision)
    for log in previous:
        lines = log.read_text(errors="replace").splitlines()
        assert not render_errors(lines), log
        assert (
            any(line.startswith("DEVICE OPTIX ") for line in lines)
            and "DENOISE GPU" in lines
        )
    existing = {p.stem: p for p in folder.glob("*.png")}
    assert {p.parent.as_posix() for p in times} == {"registration"}
    assert {p.stem for p in times} == set(existing) <= set(sizes)
    brief = {
        "version": revision,
        "scene": str(scene),
        "scene_sha256": saved["scene_sha256"],
        "settings": {"device": "OPTIX", "denoise": "GPU", "samples": 24},
        "files": {k: checked(p, sizes[k]) for k, p in sorted(existing.items())},
        "inputs": {
            s: digest("scripts/" + s)
            for s in (
                "reference_sky.sh",
                "render.py",
                "studies.py",
                "resume_stills.py",
                "worker_memory.py",
            )
        },
        "logs": [digest(p) for p in previous],
    }
    return folder, sizes, brief


def take(folder, sizes, brief, batch, threads, ram, swap):
    scratch = ROOT / "scratch" / (brief["version"] + "-reference-checks")
    scratch.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=scratch, prefix="batch-"))
    assert shutil.disk_usage(stage).free > 2 * 1024**3
    assert digest(brief["scene"]) == brief["scene_sha256"]
    command = [
        "systemd-run",
        "--user",
        "--scope",
        "-p",
        "MemoryMax=" + str(ram) + "M",
        "-p",
        "MemorySwapMax=" + str(swap) + "M",
        "nice",
        "-n",
        "6",
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        str(threads),
        "--disable-depsgraph-on-file-load",
        brief["scene"],
        "--python-exit-code",
        "1",
        "-P",
        "scripts/render.py",
        "--",
        "--out",
        str(stage),
        "--device",
        "OPTIX",
        "--denoise-device",
        "GPU",
        "--samples",
        "24",
        "--cameras",
        *batch,
    ]
    print("BATCH", stage, *batch, flush=True)
    logfile = stage / "worker.log"
    with logfile.open("xb") as log:
        result = subprocess.run(
            command, stdout=log, stderr=subprocess.STDOUT, check=False
        )
    lines = logfile.read_text(errors="replace").splitlines()
    record = {
        "exit": result.returncode,
        "log": digest(logfile),
        "batch": batch,
        "threads": threads,
        "ram_mib": ram,
        "swap_mib": swap,
        "source": brief["scene_sha256"],
    }
    save(stage / "outcome.json", record)
    if result.returncode or render_errors(lines) or "Blender quit" not in lines:
        raise RuntimeError(f"Batch not published. Inspect {logfile}")
    assert (
        any(line.startswith("DEVICE OPTIX ") for line in lines)
        and "DENOISE GPU" in lines
    )
    header = [line for line in lines if line.startswith("PROJECT HDU ")]
    assert len(header) == 1 and " " + brief["version"] + "-explore " in header[0]
    draws = [line[7:].rsplit(" ", 1) for line in lines if line.startswith("RENDER ")]
    files = [stage / (k + ".png") for k in batch]
    assert [Path(path) for path, _ in draws] == files and all(
        float(t) > 0 for _, t in draws
    )
    assert digest(brief["scene"]) == brief["scene_sha256"]
    checks = {p.stem: checked(p, sizes[p.stem]) for p in files}
    assert all(not (folder / p.name).exists() for p in files)
    for line in lines:
        if line.startswith(("DEVICE OPTIX ", "DENOISE GPU", "PROJECT HDU ")):
            print(line, flush=True)
    for p, (_, time) in zip(files, draws, strict=True):
        target = folder / p.name
        os.link(p, target)
        p.unlink()
        print("RENDER", target.resolve(), time, flush=True)
    save(stage / "accepted.json", checks)
    return checks


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision")
    cli.add_argument("logs", nargs="+", type=Path)
    cli.add_argument("--batch", type=int, choices=range(1, 9), default=5)
    cli.add_argument("--threads", type=int, choices=range(1, 7), default=3)
    cli.add_argument("--ram", type=int, default=10500)
    cli.add_argument("--swap", type=int, default=6624)
    cli.add_argument("--inspect", action="store_true")
    args = cli.parse_args()
    if not __debug__ or ROOT != Path.cwd():
        raise SystemExit("Run from root with checks enabled")
    root, sizes, brief = state(args.revision, args.logs)
    completed = brief["files"].copy()
    pending = [k for k in sizes if k not in completed]
    print(
        "INTACT", len(completed), "MISSING", len(pending), "OF", len(sizes), flush=True
    )
    if args.inspect:
        return
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    folder = ROOT / "scratch" / (args.revision + "-reference-checks")
    folder.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=folder, prefix="recovery-"))
    save(work / "before.json", brief)
    for start in range(0, len(pending), args.batch):
        batch = pending[start : start + args.batch]
        completed.update(
            take(root, sizes, brief, batch, args.threads, args.ram, args.swap)
        )
    assert set(completed) == set(sizes)
    assert all(
        checked(root / (k + ".png"), sizes[k]) == value
        for k, value in completed.items()
    )
    save(work / "result.json", completed)
    print("CALIBRATED STILLS", args.revision, len(completed), flush=True)


if __name__ == "__main__":
    main()
