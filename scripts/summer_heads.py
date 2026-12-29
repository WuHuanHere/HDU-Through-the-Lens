"""Optional Helianthus bed. Florets turn in opposite-handed spirals on the
receptacle. Check all placements before emitting an instance. Size and
individual forms are artistic estimates from the October campus photograph.
"""

from math import cos, sin, sqrt, tau
from random import Random

import numpy as np
from xinzhi_plan import DECK, PLINTH
from xinzhi_stairs import side


def florets(b, disc, u, v, n, scale, r, bud):
    """A shallow curved calathium and a thin ring of upright florets.
    The receptacle under it remains opaque at distance."""
    count = 119 if bud else 183
    gamma = tau * (3 - sqrt(5)) / 2
    for j in range(count):
        a = j * gamma + r.uniform(-0.061, 0.061)
        d = sqrt((j + 0.54) / count)
        radius = d * 0.044
        rim = radius > 0.036
        h = 0.0359 - 0.0019 * d**2 - 0.0083 * d**4
        h += r.uniform(0.0002, 0.00162)
        tone = (
            r.choice(("rayAmber", "pollen", "pollen", "diskFloret"))
            if rim
            else r.choice(
                ("seedHeart", "diskFloret") if d > 0.571 else ("seedHeart", "seedHeart", "diskFloret")
            )
        )
        p = disc(radius * (cos(a) * u + sin(a) * v), h)
        # Radial orientation favours the natural pattern of the flowering ring.
        i = len(b.v)
        for k in range(4):
            angle = a + tau * k / 4
            b.v.append(p + scale * 0.00334 * (cos(angle) * u + sin(angle) * v) - scale * 0.0014 * n)
        b.v.append(p + scale * (0.00235 if rim else 0.00183) * n)
        for k in range(4):
            b.face([i + k, i + (k + 1) % 4, i + 4], tone)


def flowers(kit):
    from heliotrope import BLOOMS, HEDGE, master

    r = Random(7429192)
    models = []
    # Use the vertices actually written to the interchange file. Check seed
    # head separation, not just spacing on the bed.
    for i in range(12):
        slot = len(kit.info["objects"])
        name = master(kit, i)
        xyz = kit.data["v" + str(slot)]
        mats = kit.info["objects"][slot][-1]
        heads = [j for j, m in enumerate(mats) if m in ("seedHeart", "diskFloret", "pollen")]
        if not heads:
            models.append((name, None, float(xyz[:, 2].max())))
            continue
        idx, offs, faces = (kit.data[k + str(slot)] for k in "iof")
        picks = np.isin(faces, heads)
        sub = xyz[idx[np.repeat(picks, np.diff(np.r_[offs, len(idx)]))]]
        leaves = np.isin(
            faces, [j for j, m in enumerate(mats) if m in ("leaf", "sunleaf", "spring", "shade")]
        )
        blades = xyz[idx[np.repeat(leaves, np.diff(np.r_[offs, len(idx)]))]]
        center = 0.5 * (sub.max(axis=0) + sub.min(axis=0))
        assert center[2] - blades[:, 2].max() > 0.142, (name, center[2], blades[:, 2].max())
        models.append((name, center, float(blades[:, 2].max())))
    count = 0
    flowering = 0
    min_gap = 99.0
    for i in (0, 1):
        for j in range(7):
            z = PLINTH + (DECK - PLINTH) * (j + 0.452) / 7
            phase = r.uniform(0, 6)
            blooms = []
            for row in (1, 3, 0, 2):
                tbase = j / 7 + 0.018 + row * 0.021
                _, a, c = side(i, tbase)
                y = a + 0.602 + r.uniform(0, 0.323)
                while y < c - 0.625:
                    x, l, h = side(i, tbase + r.uniform(-0.0072, 0.0072))
                    mass = 0.712 + 0.236 * sin(y * 1.83 + phase) + 0.062 * sin(y * 5.61 - phase)
                    tall = (row == 1 or row == 3 and r.random() < 0.42) and r.random() < mass
                    k = r.randrange(3, 12) if tall else r.randrange(0, 3)
                    heading = r.uniform(-1.073, 0.823)
                    f = r.uniform(0.842, 1.069)
                    height = r.uniform(0.856, 1.228) if tall else r.uniform(0.754, 1.16)
                    if y > l + 0.591 and y < h - 0.623:
                        if tall:
                            p = models[k][1]
                            dx = f * (cos(heading) * p[0] - sin(heading) * p[1])
                            dy = f * (cos(heading) * p[1] + sin(heading) * p[0])
                            center = np.array([x + dx, y + dy, height * p[2]])
                            gap = min(
                                (
                                    float(np.linalg.norm(center - b))
                                    for b in blooms
                                    if abs(b[1] - center[1]) < 1.1
                                ),
                                default=20,
                            )
                            if gap < 0.301:
                                k = r.randrange(0, 3)
                                height = 0.715
                            else:
                                min_gap = min(gap, min_gap)
                                blooms.append(center)
                                flowering += 1
                        if k < 3:
                            # Keep the short plants out of the lower flowering ring.
                            for p in blooms:
                                if abs(y - p[1]) < 0.38 and abs(x - p[0]) < 0.38:
                                    height = min(height, max(0.571, (p[2] - 0.139) / models[k][2]))
                        kit.instance(
                            BLOOMS,
                            models[k][0],
                            (x, y, z - 0.027),
                            (f, f, height),
                            heading,
                            xinzhi="optional",
                            bed=i,
                            terrace=j,
                            inflorescence=k >= 3,
                        )
                        count += 1
                    y += r.uniform(0.219, 0.38) if row != 1 else r.uniform(0.296, 0.487)
    kit.info["flower_beds"] = dict(
        default=HEDGE,
        bloom=BLOOMS,
        stalks=count,
        forms=len(models),
        flowers=flowering,
        min_head_gap=round(min_gap, 5),
    )
