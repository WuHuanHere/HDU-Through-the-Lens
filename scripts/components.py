"""Portable asset library. Generate local geometry without GIS, signage or campus references."""

import random
from pathlib import Path

import botany
import facade
import furniture
from mesh import Kit

k = Kit()
k.info["daylight"] = True
botany.masters(k)
furniture.objects(k)
for i, kind in enumerate(["school", "dorm", "fins", "canteen"]):
    length = 27.6 if kind != "dorm" else 26.9
    n = 3 if kind != "fins" else 6
    h = 26.8 if kind == "fins" else 11.55
    with k.mesh("MASTER", "Bay " + kind) as b:
        b.box(0, 0.6, 0, length, 1.2, h, "brick" if i < 3 else "tile")
        facade.facade(
            b, b.frame((-length / 2, 0), (length / 2, 0)), n, h, kind, random.Random(1507 + i), True
        )
Path("scratch").mkdir(exist_ok=True)
k.write("scratch/components.npz")
