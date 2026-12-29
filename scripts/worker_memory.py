"""Local launch option for Linux Blender builds already using oneTBB malloc.

Run from the project root. Only child Blender batch commands with the expected
factory-startup form opt in. The Python setup runs before loading the campus.
No edit to the .blend, allocator library, kernel limits or shell profile.
"""

import ctypes
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def release_buffers():
    import bpy
    from bpy.app.handlers import persistent

    # Use the public oneTBB API from scalable_allocator.h. RTLD_NOLOAD
    # prevents pulling a different allocator into an incompatible Blender.
    for name in ("libtbbmalloc_proxy.so.2", "libtbbmalloc.so.2"):
        lib = ctypes.CDLL(name, mode=os.RTLD_NOLOAD)
    mode = lib.scalable_allocation_mode
    mode.argtypes = [ctypes.c_int, ctypes.c_ssize_t]
    clean = lib.scalable_allocation_command
    clean.argtypes = [ctypes.c_int, ctypes.c_void_p]
    # TBBMALLOC_SET_SOFT_HEAP_LIMIT is advisory. Live scene data may exceed it.
    if mode(1, 4000 * 1024**2) != 0:
        raise RuntimeError("oneTBB did not accept the soft heap limit")

    @persistent
    def release_unused(*unused):
        # TBBMALLOC_CLEAN_ALL_BUFFERS frees only unused allocator buffers.
        print("TBB CLEAN", clean(0, None), flush=True)

    bpy.app.handlers.load_post.append(release_unused)
    bpy.app.handlers.render_complete.append(release_unused)
    print("TBB SOFT 4000", flush=True)


def launch(command):
    if not command:
        raise SystemExit("usage: python scripts/worker_memory.py command [args...]")
    if not sys.platform.startswith("linux"):
        raise SystemExit("requires Linux Blender linked to oneTBB malloc")
    blender = Path(shutil.which("blender") or "/nonexistent").resolve(strict=True)
    root = Path(__file__).resolve().parents[1]
    if root != Path.cwd():
        raise SystemExit("run from the project root")
    setup = shlex.quote(str(Path(__file__).resolve()))
    binary = shlex.quote(str(blender))
    # The render orchestrator forwards PATH to its memory-limited services.
    # Use a private directory for this invocation only. Version queries pass
    # through to the original executable without starting a Blender session.
    script = f"""#!/bin/bash
set -eu
if [[ "${{1:-}}" == -b && "${{2:-}}" == --factory-startup && "${{3:-}}" == -t ]]; then
    exec {binary} "${{@:1:4}}" --python-exit-code 1 -P {setup} "${{@:5}}"
fi
exec {binary} "$@"
"""
    scratch = root / "scratch"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="allocator-", dir=scratch) as directory:
        shim = Path(directory, "blender")
        shim.write_text(script)
        shim.chmod(0o700)
        env = dict(os.environ, PATH=directory + os.pathsep + os.environ["PATH"])
        return subprocess.run(command, env=env, check=False).returncode


if __name__ == "__main__":
    if "bpy" in sys.modules:
        release_buffers()
    else:
        sys.exit(launch(sys.argv[1:]))
