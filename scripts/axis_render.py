"""Render D13 and its adjacent cuts first, preserving timeline order on disk.

The shared producer is also part of older hash-locked editions. Adapt its
batch order only inside this process. It remains responsible for locking,
checking every frame, recording clean exits and resuming partial batches.
"""

import sys

import axis_edit
import produce_sky as core

split_chronologically = core.split
SOURCES = ("axis_render", "axis_edit", "axis_year", "flight", "windrows", "crown_snow")


def priority(spec, batch):
    """Keep each group chronological and avoid reloading the scene across nights."""
    assert spec["revision"] == "xiasha76"
    plan = list(split_chronologically(spec, batch))
    order = {13: 0, 12: 1, 14: 2}
    yield from sorted(plan, key=lambda row: order.get(row[0], 3))


def main():
    if sys.argv[1:2] != ["xiasha76"]:
        raise SystemExit("usage: python scripts/axis_render.py xiasha76 [produce_sky options]")
    previous = (core.FILES, core.SHOTS, core.split)
    try:
        core.FILES = [*core.FILES, *SOURCES]
        core.SHOTS = list(axis_edit.edit())
        core.split = priority
        core.main()
    finally:
        core.FILES, core.SHOTS, core.split = previous


if __name__ == "__main__":
    main()
