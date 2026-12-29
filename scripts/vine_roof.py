"""Physical clearance of training wires, leaves and the pergola's solid roofs.

Only certain bays have solid panels. Raise a whole cluster if necessary.
Do not flatten the pinnate leaves or alter the canopy with a camera mask.
All coordinates below are in the local frame of the long arcade.
"""

from math import cos, sin

import numpy as np
from vine_bays import BACK_COVER, BAYS, CANOPY, COVERED, between, floor


class Roof:
    def __init__(self, site, alternate):
        self.site = site
        self.facets = []
        line = [(site.x(i), 0, 0) for i in range(BAYS + 1)]
        for matrix, panels, level in (
            (line, COVERED, floor),
            (site.arc, BACK_COVER, alternate),
        ):
            for i in panels:
                p, q = matrix[i : i + 2]
                for sign in (-1, 1):
                    corners = np.array(
                        [
                            (
                                *between(p, q, t, d * sign),
                                level(i) * (1 - t) + level(i + 1) * t + h + 0.072,
                            )
                            for t in (0.027, 0.973)
                            for d, h in ((0, 3.234), (1.28, 2.687))
                        ]
                    )
                    # Include both diagonals of non-planar fan panels.
                    for ids in ([0, 1, 3], [0, 3, 2], [0, 1, 2], [1, 3, 2]):
                        tri = corners[ids]
                        xy = tri[:, :2]
                        inverse = np.linalg.inv(np.column_stack((xy, np.ones(3))))
                        plane = inverse @ tri[:, 2]
                        self.facets.append(
                            (xy.min(0) - 0.073, xy.max(0) + 0.073, inverse, plane)
                        )

    def height(self, a):
        low, high = a[:, :2].min(0), a[:, :2].max(0)
        heights = np.full(len(a), -100.0)
        for lo, hi, inverse, plane in self.facets:
            if high[0] < lo[0] or high[1] < lo[1] or low[0] > hi[0] or low[1] > hi[1]:
                continue
            x, y = a[:, 0], a[:, 1]
            ids = np.flatnonzero((x > lo[0]) & (y > lo[1]) & (x < hi[0]) & (y < hi[1]))
            if not len(ids):
                continue
            bary = a[ids, :2] @ inverse[:2] + inverse[2]
            ids = ids[np.min(bary, axis=1) >= -0.041]
            heights[ids] = np.maximum(heights[ids], a[ids, :2] @ plane[:2] + plane[2])
        return heights

    def guide(self, b, start):
        # Curve ends just above the slab. A monotonic bend leaves the
        # tube thickness nonzero on both sides of the lowest branches.
        xyz = np.array(b.v[start:])
        delta = self.height(xyz) + 0.055 - xyz[:, 2]
        hit = delta > 0
        xyz[hit, 2] += 0.92 * delta[hit]
        b.v[start:] = list(map(tuple, xyz))

    def train(self, kit):
        models = {
            key: kit.data[f"v{j}"].astype("f8")
            for j, (group, key, *_) in enumerate(kit.info["objects"])
            if group == "MASTER" and key.startswith(("Wisteria ", "Twining · "))
        }
        changed, lift, count = 0, [], 0
        pruned = set()
        foliage = 0
        for record in kit.info["instances"]:
            group, key, p, scale, angle, _ = record
            if group != CANOPY:
                continue
            count += 1
            phi = angle - self.site.angle
            u, v = cos(phi), sin(phi)
            rotation = np.array([[u, v, 0], [-v, u, 0], [0, 0, 1]])
            offset = (*self.site.local(*p[:2]), p[2])

            def correction(model, scale=scale, rotation=rotation, offset=offset):
                xyz = (models[model] * scale) @ rotation + offset
                return float((self.height(xyz) - xyz[:, 2]).max())

            dz = correction(key)
            if dz > -0.025 and key.startswith("Wisteria "):
                # Train the upper sprays horizontally. Use the original
                # weeping form at the eaves and where the sky is visible.
                key = "Wisteria · raised " + key.split()[-1]
                record[1] = key
                changed += 1
                dz = correction(key)
            if dz > -0.025:
                delta = dz + 0.026
                if delta > 0.204:
                    # Do not create unattached bunches high above the truss.
                    # Reject the candidate everywhere, whatever the camera.
                    pruned.add(id(record))
                    foliage += int(key.startswith("Wisteria "))
                    continue
                record[2] = (p[0], p[1], p[2] + delta)
                lift.append(delta)
        kit.info["instances"] = [r for r in kit.info["instances"] if id(r) not in pruned]
        kit.info["vine_support"] = {
            "sprays": count - len(pruned),
            "pruned": len(pruned),
            "raised": changed - foliage,
            "lifted": len(lift),
            "peak_m": round(max(lift, default=0), 5),
        }
        print("VINE SUPPORT", kit.info["vine_support"], flush=True)
        return foliage
