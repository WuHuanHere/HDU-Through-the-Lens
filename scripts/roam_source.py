"""Bind cached stages to a single read-only capture and the relevant code."""

import hashlib
import json
from zipfile import ZIP_STORED, ZipFile

from produce_sky import digest
from walk_edition import MODEL

GEOMETRY_FILES = [
    "scripts/walk_edition.py",
    "scripts/roam_capture.py",
    "scripts/layout_view.py",
    "scripts/roam_source.py",
    "scripts/roam_floor.cpp",
    "scripts/roam_floor.py",
    "scripts/roam_sun.cpp",
    "scripts/roam_sun.py",
    "scripts/roam_model.py",
    "scripts/roam_leaves.py",
    "scripts/surface_classes.py",
]
INPUT_FILES = (
    "scripts/walk_edition.py",
    "scripts/roam_capture.py",
    "scripts/layout_view.py",
    "scripts/roam_source.py",
)


def extraction(model=MODEL):
    """The ZIP timestamp can change. Verify every named NPY, not the wrapper."""
    inventory = {}
    with ZipFile(model) as z:
        entries = z.infolist()
        if len(entries) > 20_000:
            raise ValueError("too many arrays for the campus capture")
        for member in entries:
            name = member.filename
            if (
                member.compress_type != ZIP_STORED
                or not name.endswith(".npy")
                or name in inventory
                or "/" in name
                or "\\" in name
            ):
                raise ValueError("expected unique stored NPY arrays")
            with z.open(member) as f:
                inventory[name] = hashlib.file_digest(f, "sha256").hexdigest()
    payload = json.dumps(inventory, sort_keys=True).encode()
    return {
        "arrays": len(inventory),
        "arrays_sha256": hashlib.sha256(payload).hexdigest(),
    }


def recipe(model=MODEL, inputs=GEOMETRY_FILES):
    return {"capture": extraction(model), "source": {f: digest(f) for f in inputs}}
