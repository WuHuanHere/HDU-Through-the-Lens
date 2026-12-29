"""Resume a tested native take on the 16 GiB Linux render machine.

All image settings, program signatures, CPU OIDN checks and frame receipts
come from native_pass. Only worker resource limits, batch length and the
location of Blender's temporary EXR tiles differ. Run one take at a time.
"""

import argparse
import fcntl
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import native_pass
from axis_uhd import cpu_logs, doc
from native_pass import core

TRAILER = "Error: Not freed memory blocks: 3, total unfreed memory 0.000061 MB"


def retry_frame(error, out, plan):
    """Recognize the late exit message only to request a completely fresh render.

    The failed batch is never imported. All other errors stop the job.
    """
    prefix = f"inspect {out / 'batches'}/"
    if not str(error).startswith(prefix):
        return None
    match = re.fullmatch(r"(\d+)-\1-\d+/blender\.log", str(error)[len(prefix) :])
    if not match:
        return None
    frame = int(match[1])
    if not any(a <= frame <= b for a, b in plan["ranges"]):
        return None
    log = Path(str(error).removeprefix("inspect "))
    status = log.with_name("status.json")
    if not all(p.is_file() and p.resolve() == p for p in (status, log)):
        return None
    details = doc(status)
    if (
        details.get("exit") != 0
        or details.get("first") != frame
        or details.get("last") != frame
        or details.get("samples") != 72
    ):
        return None
    lines = log.read_text(errors="replace").splitlines()
    if lines[-2:] != ["Blender quit", TRAILER] or core.render_errors(lines) != [
        TRAILER
    ]:
        return None
    if not any(l.startswith(f"RENDER {log.parent / str(frame)}.png ") for l in lines):
        return None
    return frame


def render_missing(opts, out, plan):
    retried = set()
    while True:
        try:
            core.run(opts, out, plan)
            return
        except RuntimeError as error:
            if opts.first_batch:
                raise
            frame = retry_frame(error, out, plan)
            if frame is None or frame in retried:
                raise
            retried.add(frame)
            print("RETRY FROM SIGNED CACHE", frame, "rejected", error, flush=True)


def disk_environment(base, blender):
    """systemd-run forwards PATH. Set TMPDIR inside the actual Blender process."""
    base = base.resolve(strict=True)
    program = Path(blender).resolve(strict=True)
    if not program.is_file() or not os.access(program, os.X_OK):
        raise ValueError(program)
    tmp, folder = base / "tmp", base / "bin"
    tmp.mkdir(mode=0o700)
    folder.mkdir(mode=0o700)
    shim = folder / "blender"
    with shim.open("x") as out:
        print("#!/bin/sh", file=out)
        print("set -eu", file=out)
        print("export TMPDIR=" + shlex.quote(str(tmp)), file=out)
        print("exec " + shlex.quote(str(program)) + ' "$@"', file=out)
    shim.chmod(0o700)
    return dict(
        os.environ,
        PATH=str(folder) + os.pathsep + os.environ["PATH"],
        TMPDIR=str(tmp),
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="2",
        MALLOC_ARENA_MAX="2",
    )


def resume(number, first):
    folder = native_pass.folder(number)
    out = folder.resolve(strict=True)
    if out != core.ROOT / folder:
        raise ValueError(folder)
    opts = SimpleNamespace(
        threads=4,
        ram="11000M",
        swap="6100M",
        direct=False,
        batch=1,
        verify=False,
        first_batch=first,
        retries=0,
    )
    with (out / ".lock").open("a+") as lock, cpu_logs(core):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = native_pass.recipe(number)
        if plan != doc(out / "source.json"):
            raise ValueError("Use the same saved scene, code and recipe")
        old = native_pass.validate(number, plan, True)
        native_pass.check_trial(number, old)
        size = sum(b - a + 1 for a, b in plan["ranges"])
        print("RETAINED", len(old), "of", size, flush=True)
        if len(old) < size:
            render_missing(opts, out, plan)
        result = native_pass.validate(number, plan, first)
        assert all(result[k] == v for k, v in old.items())
        assert len(result) == (min(size, len(old) + 1) if first else size)
    print(f"VERIFIED D{number:02d}", len(result), flush=True)


def main():
    if not __debug__ or Path.cwd() != core.ROOT or not sys.platform.startswith("linux"):
        raise SystemExit("Run checked Python from the project root on Linux")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int, choices=sorted(native_pass.CENTRES))
    parser.add_argument("--first-batch", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        resume(args.number, args.first_batch)
        return
    blender = shutil.which("blender")
    if not blender:
        raise SystemExit("Blender not found on PATH")
    scratch = core.ROOT / "scratch"
    scratch.mkdir(exist_ok=True)
    if scratch.resolve() != scratch:
        raise ValueError(scratch)
    command = [
        sys.executable,
        "scripts/worker_memory.py",
        sys.executable,
        "-u",
        "scripts/native_resume.py",
        *sys.argv[1:],
        "--worker",
    ]
    with tempfile.TemporaryDirectory(prefix="native-tmp-", dir=scratch) as base:
        env = disk_environment(Path(base), blender)
        print("BLENDER TEMP", env["TMPDIR"], flush=True)
        subprocess.run(command, check=True, env=env)


if __name__ == "__main__":
    main()
