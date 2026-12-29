"""Finite, single-frame Daybreak HD worker for this 8 GiB NVIDIA workstation.

Use the already verified oneTBB build. Let Cycles place eligible buffers in
host memory if needed. Release a temporary CUDA allocation as soon as the
integrator begins, before the GPU denoiser runs. No scene, kernel, tile,
sampling, denoising or compositor settings are changed. This is opt-in only.
"""

import ctypes as c
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import worker_buffers76 as worker
from daybreak_assets76 import RAW

BATCHES = RAW / "batches"


def memory():
    available = {
        line.split(":")[0]: int(line.split()[1]) // 1024
        for line in Path("/proc/meminfo").read_text().splitlines()
        if line.startswith(("MemAvailable:", "SwapFree:"))
    }
    free = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
        text=True,
    ).splitlines()
    if len(free) != 1:
        raise RuntimeError("This profile is for one GPU")
    return available["MemAvailable"], available["SwapFree"], int(free[0])


def reserve_until_sampling(log):
    """Run in a short-lived helper. Only this helper's CUDA memory is freed."""
    ram, swap, vram = memory()
    if vram < 5150 or vram >= 6620 or ram < 1500 or swap < 2450:
        print("No temporary allocation", ram, swap, vram, flush=True)
        return
    cuda = c.CDLL("/usr/lib/libcuda.so.1")

    def check(func, *args):
        status = getattr(cuda, func)(*args)
        if status:
            raise RuntimeError((func, status))

    check("cuInit", 0)
    count = c.c_int()
    check("cuDeviceGetCount", c.byref(count))
    if count.value != 1:
        raise RuntimeError("Expected a single CUDA device")
    device = c.c_int()
    check("cuDeviceGet", c.byref(device), 0)
    ctx = c.c_void_p()
    check("cuDevicePrimaryCtxRetain", c.byref(ctx), device)
    try:
        check("cuCtxSetCurrent", ctx)
        ptr = c.c_uint64()
        check("cuMemAlloc_v2", c.byref(ptr), c.c_size_t(570 << 20))
        try:
            print("Reserve 570 MiB", log.parent.name, ram, swap, vram, flush=True)
            limit = time.monotonic() + 100
            with log.open("rb") as stream:
                while time.monotonic() < limit:
                    stream.seek(max(0, os.fstat(stream.fileno()).st_size - 8192))
                    chunk = stream.read()
                    if any(
                        k in chunk for k in (b"| Sample ", b"ERROR ", b"Blender quit")
                    ):
                        break
                    time.sleep(0.1)
        finally:
            check("cuMemFree_v2", ptr)
    finally:
        check("cuCtxSetCurrent", c.c_void_p())
        check("cuDevicePrimaryCtxRelease_v2", device)
    print("Released before denoise", log.parent.name, flush=True)


def run():
    if (
        subprocess.run(
            ["pgrep", "-x", "blender"], capture_output=True, check=False
        ).returncode
        != 1
    ):
        raise SystemExit("Check other Blender processes before resuming")
    disk = shutil.disk_usage(".").free // 2**20
    ram, swap, vram = memory()
    print(
        "Initial free MiB (RAM / swap / GPU / disk)", ram, swap, vram, disk, flush=True
    )
    if disk < 25000 or ram < 6200 or swap < 4700 or vram < 5500:
        raise SystemExit("Insufficient headroom for the HD worker")
    before = set(BATCHES.iterdir())
    with subprocess.Popen([sys.executable, "-u", __file__, "shoot"]) as child:
        while child.poll() is None:
            for folder in set(BATCHES.iterdir()) - before:
                log = folder / "blender.log"
                if not log.is_file() or folder.is_symlink() or log.is_symlink():
                    continue
                with log.open("rb") as stream:
                    start = stream.read(65536)
                if b"DAYBREAK TAKE" not in start:
                    continue
                before.add(folder)
                subprocess.run(
                    [sys.executable, "-u", __file__, "reserve", str(log)], check=True
                )
            time.sleep(0.5)
        if child.returncode:
            raise SystemExit(child.returncode)


if __name__ == "__main__":
    if not __debug__ or worker.ROOT != Path.cwd():
        raise SystemExit("Run in the project root with assertions enabled")
    os.umask(0o077)
    if sys.argv[1:] == ["shoot"]:
        # Maximum allowed by campus_heap_begin. The per-process temporary file
        # has no name and is released by the OS as soon as Blender exits.
        worker.BUDGET = 12288
        worker.launch("daybreak", ["--ram", "8750", "--swap", "1720", "--batch", "1"])
    elif len(sys.argv) == 3 and sys.argv[1] == "reserve":
        path = Path(sys.argv[2])
        if (
            path.name != "blender.log"
            or path.resolve().parent.parent != BATCHES.resolve()
        ):
            raise SystemExit("Unexpected worker log")
        reserve_until_sampling(path)
    elif len(sys.argv) == 1:
        run()
    else:
        raise SystemExit("Run without options to resume the HD sequence")
