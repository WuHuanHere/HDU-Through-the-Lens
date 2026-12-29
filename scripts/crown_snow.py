"""Snow supported by the deformed branch rings on both sides of Xuelin St.

A column of wood or leaves directly upwind intercepts some of the snowfall.
Sample exposed forks and broad upper sides, interrupted by steeper patches.
Retain one topology through winter. Grow each lobe *out of* the wood along
its own section, without particles, texture billboards or camera drivers.
"""

from math import cos, sin, pi, tau
import numpy as np
from scipy.spatial import cKDTree
from boughs import unit

FAMILIES = 3


def interception(limbs, wind, evergreen):
    points = np.vstack([p for _, p, _ in limbs])
    projected = points[:, :2] + points[:, 2, None] * wind
    shadow = cKDTree(projected).query_pairs(0.427 if evergreen else 0.273, output_type="ndarray")
    a, b = shadow.T
    dz = points[a, 2] - points[b, 2]
    blocked = np.where(dz > 0.241, b, np.where(dz < -0.241, a, -1))
    counts = np.bincount(blocked[blocked >= 0], minlength=len(points))
    exposure = 0.345 + 0.655 * np.exp(-counts * (0.057 if evergreen else 0.042))
    return np.split(exposure, np.cumsum([len(p) for _, p, _ in limbs])[:-1])


def accrete(rng, limbs, wind, evergreen):
    """Arced cross-sections with a slightly curled lip. Embed all boundaries."""
    light = interception(limbs, wind, evergreen)
    verts, refs, faces = [], [], []
    records = []
    index = 0
    for (large, p, widths), sky in zip(limbs, light):
        steps = np.linalg.norm(np.diff(p, axis=0), axis=1)
        knots = np.r_[0.0, steps.cumsum()]
        axes = unit(np.gradient(p, axis=0))
        slope = np.clip((0.88 - np.abs(axes[:, 2])) / 0.489, 0.0, 1.0)
        trap = sky * slope
        rate = (0.84 if large else 0.375) * (0.58 if evergreen else 1.0)
        if trap.max() < 0.085 or rng.random() > rate * (0.48 + 0.75 * trap.max()):
            continue
        # Bias toward a sheltered crotch immediately after the insertion.
        chance = trap * (1.0 + 0.71 * np.exp(-knots * 3.719))
        centre = knots[rng.choice(len(p), p=chance / chance.sum())]
        span = min(knots[-1] * 0.94, rng.uniform(0.354, 0.954) if large else rng.uniform(0.111, 0.516))
        a = max(0.007, min(centre - 0.56 * span, knots[-1] - span - 0.007))
        if span < 0.072:
            continue
        count = max(5, int(span / 0.073) + 3)
        cross = 9 if large else 7
        t = np.linspace(0.0, 1.0, count)
        d = a + span * t

        def interp(values):
            return np.interp(d, knots, values)

        axis = np.stack([interp(k) for k in p.T], axis=1)
        tangent = unit(np.gradient(axis, axis=0))
        across = unit(np.cross(tangent, [0.0, 0.0, 1.0]))
        vertical = unit(np.cross(across, tangent))
        # Only add powder where there is actual upper-facing support.
        radius = interp(widths)
        pocket = interp(trap)
        if (vertical[:, 2] < 0.31).any():
            continue
        arc = np.linspace(-2.207, 2.207, cross)
        windward = across[:, :2] @ wind
        angle = arc[None, :] + windward[:, None] * 0.719
        pinch = np.sin(pi * t).clip(0.0, 1.0) ** 0.39
        ripple = (
            1.0 + 0.193 * np.sin(12.6 * t + rng.uniform(0, tau)) + 0.119 * np.cos(27.2 * t + centre)
        )
        thickness = (0.317 * radius + rng.uniform(0.015, 0.061)) * ripple * pocket
        thickness = np.minimum(thickness, 1.38 * radius)
        swell = pinch * (0.397 + 0.612 * np.sqrt(pocket))
        u = radius * 0.412 + (radius * 0.623 + thickness * 0.396) * swell
        v = radius * 0.24 + (radius * 0.485 + thickness) * swell
        rough = 1.0 + rng.normal(0.0, 0.064, (count, cross)) * pinch[:, None]
        dx = u[:, None] * np.sin(angle) * rough
        dz = radius[:, None] * 0.334 + v[:, None] * np.cos(angle) * rough
        # Whole rim is recessed into the support, including the melt boundary.
        dx[:, [0, -1]] *= 0.594
        dz[:, [0, -1]] *= 0.441
        offset = across[:, None] * dx[:, :, None] + vertical[:, None] * dz[:, :, None]
        shell = axis[:, None] + offset
        buried = axis[:, None] + offset * 0.284
        verts.append(shell.reshape(-1, 3))
        refs.append(buried.reshape(-1, 3))
        edge = np.linalg.norm(offset, axis=2) / radius[:, None]
        assert edge[[0, -1], :].max() < 0.81 and edge[:, [0, -1]].max() < 1.05
        records.append((span, np.max(dz - radius[:, None]), bool(large)))
        grid = index + np.arange(count * cross).reshape(count, cross)
        # d(across) cross d(axis) points up at the summit.
        left = grid[:-1, :-1].ravel()
        faces.append(np.column_stack((left, left + 1, left + 1 + cross, left + cross)))
        index += count * cross
    return np.vstack(refs), np.vstack(verts), np.vstack(faces), records


def build(kit, layer):
    rng = np.random.default_rng(710083)
    stats = []
    users = list(kit.info["instances"])

    def supported(row):
        if row[-1].get("verge") in {"north", "south", "outer"}:
            return True
        return (kit.info["edition"] == 76 and row[-1].get("reading_plant") == "canopy"
                and row[1].startswith(("Ginkgo ", "Camphor ")))

    for name in sorted(kit.limbs):
        trees = [i for i in users if i[1] == name and supported(i)]
        if not trees:
            continue
        for k in range(FAMILIES):
            key = f"木末 · {name} · {k + 1}"
            # Resolve a world wind vector into each tree's rotated frame.
            local = tau * k / FAMILIES
            assigned = [
                r for r in trees if int(np.floor((1.28 - r[4]) * FAMILIES / tau + 0.5)) % FAMILIES == k
            ]
            if not assigned:
                continue
            wind = 0.265 * np.array((cos(local), sin(local)))
            dry, wet, quads, records = accrete(rng, kit.limbs[name], wind, name.startswith("Camphor"))
            assert len(wet) == len(dry) and quads.max() == len(dry) - 1
            ix = str(len(kit.info["objects"]))
            kit.info["objects"].append(["MASTER", key, {"smooth_sprays": True}, ["snowSoft"]])
            kit.data["v" + ix] = dry.astype("f")
            kit.data["i" + ix] = quads.ravel().astype("i")
            kit.data["f" + ix] = np.zeros(len(quads), "i")
            kit.data["o" + ix] = np.arange(len(quads), dtype="i") * 4
            code = "thaw" + ix
            kit.data[code] = wet.astype("f")
            for _, _, p, scale, angle, _ in assigned:
                kit.instance(
                    layer,
                    key,
                    p,
                    scale,
                    angle,
                    weather_effect="bough",
                    within_crown=name,
                    exposed=code,
                    basis="Art-directed snowfall, retained by actual branch sections",
                )
            stats.append(
                dict(
                    name=key,
                    lobes=len(records),
                    instances=len(assigned),
                    quads=len(quads),
                    max_protrusion_m=round(float(max(r[1] for r in records)), 4),
                    length_m=round(float(sum(r[0] for r in records)), 2),
                )
            )
    assert sum(r["instances"] for r in stats) == sum(
        supported(r) for r in users
    )
    return stats
