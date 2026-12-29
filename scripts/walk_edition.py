"""Select one offline build per process. Also imported by Blender without SciPy."""

import os
from pathlib import Path

value = os.environ.get("HDU_WALK_EDITION", "73")
if value not in ("73", "74", "76"):
    raise ValueError("Use HDU_WALK_EDITION=73, 74 or 76")
EDITION = int(value)
V = "xiasha" + value
NAME = V + "-explore"
BASE = Path("scratch", "web" + value)
SCENE = Path("scenes", NAME + ".blend")
MODEL = BASE / (NAME + "-base-view.npz")
# Evaluated visible geometries (including slot variants) at daylight frame 57464.
# Stored datablocks and inactive winter instances use different counts.
MESHES, INSTANCES = {73: (2860, 60365), 74: (2890, 60959), 76: (2890, 60959)}[EDITION]
