"""Resource-bounded Blender launches for the xiasha76 diagnostic contact sheets.

Wrap only CLI processes in this child PATH. Pass through version queries.
The installed Blender, the canonical render script and earlier receipts are
untouched. Linux oneTBB and the locally verified OIDN build are optional.
"""

import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from oidn_budget import checked, environment

ROOT = Path(__file__).resolve().parents[1]


def launch(command):
    if not command or Path.cwd() != ROOT:
        raise ValueError("Run scripts/axis_workers.py command [arg...] from project root")
    binary = Path(shutil.which("blender") or "missing_blender").resolve(strict=True)
    library = shlex.join(environment(checked()))
    executable = shlex.quote(str(binary))
    shim = f"""#!/bin/bash
set -euo pipefail
if [[ "${{1:-}}" != "-b" || "${{2:-}}" != "--factory-startup" ]]; then
    exec {executable} "$@"
fi
shift 2
if [[ "${{1:-}}" == "-t" ]]; then shift 2; fi
base=({executable} -b --factory-startup -t 4 --python-exit-code 1 -P scripts/worker_memory.py)
more=()
render=0
for arg in "$@"; do
    if [[ "$arg" == scripts/render.py ]]; then
        more+=(scripts/host_composite.py -P)
        render=1
    fi
    more+=("$arg")
done
if ((render)); then
    exec {library} "${{base[@]}}" "${{more[@]}}"
fi
exec "${{base[@]}}" "${{more[@]}}"
"""
    with tempfile.TemporaryDirectory(dir=ROOT / "scratch", prefix="diagnostic-") as tmp:
        path = Path(tmp) / "blender"
        path.write_text(shim)
        path.chmod(0o700)
        env = os.environ.copy()
        env.update(
            PATH=tmp + os.pathsep + env["PATH"],
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="3",
            MALLOC_ARENA_MAX="3",
        )
        return subprocess.run(command, env=env, check=False).returncode


if __name__ == "__main__":
    sys.exit(launch(sys.argv[1:]))
