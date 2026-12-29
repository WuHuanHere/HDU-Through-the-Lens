"""Resume the bounded HD pickup shoot with one image per Blender process.

This workstation profile uses the existing, verified oneTBB build. The
temporary file budget affects only the child renderer. The production
manifest still checks the camera, Cycles configuration and denoiser.
"""

import os
import shutil
import subprocess
from pathlib import Path

import worker_buffers76 as worker


def main():
    if not __debug__ or worker.ROOT != Path.cwd():
        raise SystemExit("Run from the project root with assertions enabled")
    os.umask(0o077)
    if (
        subprocess.run(
            ["pgrep", "-x", "blender"], capture_output=True, check=False
        ).returncode
        != 1
    ):
        raise SystemExit("Check other Blender processes before resuming")
    free = shutil.disk_usage(".").free // 2**20
    mem = {
        line.split(":")[0]: int(line.split()[1]) // 1024
        for line in Path("/proc/meminfo").read_text().splitlines()
        if line.startswith(("MemAvailable:", "SwapFree:"))
    }
    vram = int(
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            text=True,
        ).strip()
    )
    print("Free at start (MiB)", mem, "disk", free, "GPU", vram, flush=True)
    if (
        free < 25000
        or mem["MemAvailable"] < 6200
        or mem["SwapFree"] < 4700
        or vram < 6020
    ):
        raise SystemExit("Insufficient headroom for HD render worker")
    # Limit matches campus_heap_begin in the checked, process-local allocator.
    # The file is unlinked from creation and released on process exit.
    worker.BUDGET = 12288
    worker.launch("daybreak", ["--ram", "8750", "--swap", "1720", "--batch", "1"])


if __name__ == "__main__":
    main()
