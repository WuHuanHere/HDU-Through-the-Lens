"""Localized snow deposits on the surveyed avenue. External topology pass.

Reference: the 2017 HDU snow galleries for coverage, Real Snow 1.3.2 for
the idea of combining upper-facing deposits. We use a seeded scalar field
in metres instead of a particle/emitter simulation or per-frame meshing.
No local historical snow depth or exact snow line is claimed.
"""

import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from scipy.spatial.transform import Rotation
import shapely as shp
from math import pi

LAYER = "81c · 小雪 | Late winter"
# Upper surfaces of the actual road, planting strip, cycle lane, footway.
# Lateral station ranges exclude mapped service lanes at the intersections.
PROFILES = (
    ("路肩", 0.074, 3.08, 4.498, 0.079, 0.049),
    ("树池边", 0.164, 4.541, 6.648, 0.15, 0.107),
    ("非机动车道", 0.086, 6.642, 9.396, 0.17, 0.119),
    ("步道", 0.136, 9.574, 13.765, 0.215, 0.163),
)


def add(kit, title, vertices, faces, mat, **tags):
    key = str(len(kit.info["objects"]))
    assert len(vertices) > 0 and len(faces) > 0 and np.isfinite(vertices).all()
    assert faces.max() < len(vertices) and faces.min() == 0
    kit.info["objects"].append([LAYER, title, tags, [mat]])
    kit.data["v" + key] = np.asarray(vertices, dtype=np.float32)
    kit.data["i" + key] = np.asarray(faces.ravel(), dtype=np.int32)
    kit.data["o" + key] = np.arange(len(faces), dtype=np.int32) * faces.shape[1]
    kit.data["f" + key] = np.zeros(len(faces), dtype=np.int32)


def blur(rng, shape, scale):
    a = gaussian_filter(rng.normal(size=shape), scale)
    return a / max(1e-7, a.std())


def relief(grid, x, y, h, level, side):
    """Refine just the wet edge of the road. Suppress isolated grid spikes.

    The new interior samples are from a continuous cubic height field.
    All cells across the margin share their vertices and spacing. Grow a
    submerged lip so the intersections don't read as vertical edges.
    """
    wet = h > -.0015
    top = wet[:-1,:-1] | wet[1:,:-1] | wet[1:,1:] | wet[:-1,1:]
    a,b = np.nonzero(top)
    u,v = np.indices((3,2)).reshape(2,-1)
    bases = (3*a[:,None] + u)*(2*grid.shape[1]) + 2*b[:,None]+v
    stride=2*grid.shape[1]
    cells=bases.ravel()[:,None]+[0,stride,stride+1,1]
    if side<0:cells=cells[:,::-1]
    ids,faces=np.unique(cells.ravel(),return_inverse=True)
    loc=np.array([(ids//stride)/3,(ids%stride)/2])
    world=[map_coordinates(f,loc,order=1) for f in (x,y)]
    softened=.49*h+.51*gaussian_filter(h,(.568,.654))
    z=map_coordinates(softened,loc,order=3,mode="nearest")
    j=faces.reshape(-1,4)
    j=j[z[j].max(axis=1)>-.0024]
    used,remap=np.unique(j.ravel(),return_inverse=True)
    return np.column_stack([world[0][used],world[1][used],z[used]+level]),remap.reshape(-1,4)


def banks(kit, rng, site):
    line, island, cycle, walk, junctions, pits = site
    knots = np.array(line.coords)
    restrict = shp.union_all(pits).buffer(0.054, quad_segs=3)
    surfaces = (None, island.difference(restrict), cycle, walk)
    info = []
    for k, (label, level, lo, hi, dx, dy) in enumerate(PROFILES):
        base = surfaces[k]
        if base is not None:
            shp.prepare(base)
        for side in (-1, 1):
            # Use the continuous mapped axis, independent fields on the two banks.
            longitudinal = np.arange(knots[0, 0] + 0.28, knots[-1, 0] - 0.28, dx)
            x, r = np.meshgrid(
                longitudinal, np.linspace(lo, hi, int((hi - lo) / dy) + 1), indexing="ij"
            )
            r[1:-1, 1:-1] += rng.uniform(-0.153, 0.153, r[1:-1, 1:-1].shape) * dy
            x[1:-1, 1:-1] += rng.uniform(-0.185, 0.185, r[1:-1, 1:-1].shape) * dx
            y = np.interp(x, knots[:, 0], knots[:, 1]) + r * side
            if base is None:
                active = np.ones_like(x, dtype=bool)
                for station, half_width, _ in junctions:
                    active &= np.abs(x - line.interpolate(station).x) > half_width + 0.531
            else:
                active = shp.contains_xy(base, x, y)
            active[[0, -1]] = False
            active[:, [0, -1]] = False
            distance = distance_transform_edt(active, sampling=(dx, dy))
            edge = np.minimum(1.0, distance / 0.181)
            # Wind transports snow to discontinuous pockets. Add overlapping
            # oblique lobes, low-frequency shelter, and grain at a separate scale.
            shelter = blur(rng, x.shape, (6.0 / dx, 1.2 / dy))
            swirl = blur(rng, x.shape, (0.94 / dx, 0.38 / dy))
            crust = blur(rng, x.shape, (0.163 / dx, 0.139 / dy))
            gust = blur(rng, x.shape, (2.65 / dx, 1.16 / dy))
            density = 0.014 * shelter + 0.011 * swirl + 0.0062 * crust
            if k == 0:
                crest = 4.267 + 0.082 * gust + 0.079 * swirl
                height = 0.058 * np.exp(-(((r - crest) / (0.151 + 0.082 * np.tanh(shelter))) ** 2))
                pressure = blur(rng, x.shape, (0.413 / dx, 0.141 / dy))
                density += height * (0.882 + 0.414 * np.tanh(gust)) - 0.048 - 0.021 * (4.5 - r)
                density += 0.014 * pressure + 0.008 * rng.normal(size=x.shape)
                density -= 0.031 * np.clip(-swirl - 0.28, 0.0, 1.0)
            elif k == 1:
                density += (
                    0.018 - 0.026 * np.exp(-(((r - 5.52) / 0.398) ** 2)) + 0.013 * gust + 0.017 * crust
                )
            elif k == 2:
                density += 0.028 * np.exp(-(((r - 6.875) / 0.331) ** 2))
                density += 0.029 * np.exp(-(((r - 9.169) / 0.313) ** 2)) - 0.029
            else:
                density += 0.029 * np.exp(-(((r - 9.94) / 0.291) ** 2)) + 0.035 * np.exp(
                    -(((r - 13.35) / 0.63) ** 2)
                )
                density += 0.012 * gust - 0.011
                density -= 0.017 * np.exp(-(((r - 11.853 - 0.29 * swirl) / 0.59) ** 2))
            # Compact raised mounds, broken up by pressure and slush.
            for i in rng.integers(4, len(x) - 5, int(line.length * (2.1 if k == 1 else 1.42))):
                j = min(len(x), i + 20)
                a = max(0, i - 19)
                mean = (4.241, 5.723, 6.941, 13.149)[k]
                off = mean + rng.uniform(-0.417, 0.211)
                if k >= 2 and rng.random() < 0.41:
                    off = (9.114 if k == 2 else 9.953) + rng.uniform(-0.184, 0.186)
                xx = x[a:j] - longitudinal[i]
                rr = r[a:j] - off - xx * rng.uniform(-0.23, 0.23)
                v = (xx / rng.uniform(0.118, 0.642)) ** 2 + (rr / rng.uniform(0.095, 0.357)) ** 2
                density[a:j] += rng.uniform(0.014, 0.046) * np.exp(-v)
            if k == 0:
                # Small detached pieces of churned, damp snow. Their tips
                # melt into the substrate rather than ending in a vertical seam.
                pebbles = rng.random(x.shape)
                seeds = np.where(pebbles > 0.992, rng.uniform(0.076, 0.194, x.shape), 0.0)
                lobes = gaussian_filter(seeds, (0.994, 0.873))
                cluster = gaussian_filter(seeds, (2.193,1.948))
                crusted = lobes*.794+cluster*1.347+.0043*crust
                density = np.maximum(density, crusted - 0.011 - 0.017 * np.clip(4.21 - r, 0., 1.))
                density = gaussian_filter(density, 0.487)
            h = np.clip(density * edge - (1 - edge) * 0.015, -0.022, 0.101)
            # Rounded compaction near the maximum depth, no planed-off tips.
            h = np.where(h>.047,.047+.061*np.tanh((h-.047)/.061),h)
            h[~active] = -0.017
            # Retain a submerged border of every mound. Geometry Nodes varies
            # the exposed thickness without a discontinuous remesh.
            visible = h > 0.0003
            eligible = visible[:-1, :-1] | visible[1:, :-1] | visible[:-1, 1:] | visible[1:, 1:]
            grid = np.arange(h.size, dtype="i").reshape(h.shape)
            corners = np.stack((grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]), axis=-1)
            cells = corners[eligible]
            if side == -1:
                cells = cells[:, ::-1]
            ids, faces = np.unique(cells.ravel(), return_inverse=True)
            v = np.column_stack([x.ravel()[ids], y.ravel()[ids], level + h.ravel()[ids]])
            if k==0:
                v,faces=relief(grid,x,y,h,level,side)
            name = "学林 · " + label + ("北" if side == 1 else "南")
            mat = "snowPrint" if k == 3 else "snowSoft"
            add(
                kit,
                name,
                v,
                faces.reshape(-1, 4),
                mat,
                weather_effect="bank",
                grade=level,
                basis="w515737240 · inferred winter melt pockets",
                smooth_sprays=True,
            )
            info.append(
                dict(
                    name=name,
                    vertices=len(v),
                    quads=faces.size//4,
                    peak_m=float(v[:,2].max()-level),
                    fraction=round(float(visible.sum() / max(1, active.sum())), 4),
                    level=level,
                )
            )
    return info


def flurries(kit, rng, line, *, courtyard=False):
    """Rounded, randomly oriented clumps in open air grouped by drift and fall rate.

    The cross section includes both sidewalks. The entire 552 m strip is
    populated, not a camera-following snow shell or an image overlay.
    """
    if not courtyard:
        axis = np.asarray(line.coords)
    count = 0
    for j in range(6):
        if courtyard:
            # A light shower in the open space between the teaching blocks
            # and the registered library facade. Limits are artistic weather
            # extents. They do not redefine any path or planting boundary.
            n = 3540
            x = rng.uniform(-28.0, 33.0, n)
            y = rng.uniform(216.0, 514.0, n)
            z = rng.uniform(0.38, 36.9, n)
        else:
            n = 9410
            x = rng.uniform(axis[0, 0], axis[-1, 0], n)
            y = np.interp(x, *axis.T) + rng.uniform(-13.87, 13.87, n)
            z = rng.uniform(0.283, 12.841, n)
        pos = np.stack([x, y, z], axis=1)
        radius = rng.uniform(.0048,.0128,(n,1,1))*(1.291 if j==4 else 1.)
        # Near flakes are irregular particles with smooth normals. Do not
        # stretch distant ones in screen space. Blur comes from the shutter.
        arc=np.arange(6)*pi/3
        pattern=np.vstack([np.array([np.cos(arc),np.sin(arc),np.zeros_like(arc)]).T,
                           [0,0,.77],[0,0,-.77]])
        rot=Rotation.from_rotvec(rng.normal(size=(n,3))*1.46).as_matrix()
        deformation=rng.normal(size=(n,len(pattern),3))*.082
        spread=rng.uniform(.841,1.137,(n,1,3))
        v=pos[:,None]+((pattern+deformation)*spread@rot)*radius
        caps=[tri for k in range(6) for tri in [(k,(k+1)%6,6),((k+1)%6,k,7)]]
        f=np.array(caps)+np.arange(n)[:,None,None]*len(pattern)
        add(
            kit,
            ("中轴" if courtyard else "学林") + " · 飘雪 " + str(j + 1),
            v.reshape(-1, 3),
            f.reshape(-1, 3),
            "snowAir",
            weather_effect="flurry",
            snow_vertices=len(pattern),
            smooth_sprays=True,
            speed=[0.142 + 0.06 * j, 0.429 + 0.105 * np.cos(1.76 * j), -0.842 - 0.096 * j],
            phase=float(2 * pi * j / 6),
            basis="Staged precipitation · fixed seed",
        )
        count += n
    return count


def build(kit):
    import crown_snow

    rng = np.random.default_rng(1793781)
    stats = banks(kit, rng, kit.winter_site)
    flakes = flurries(kit, rng, kit.winter_site[0])
    if kit.info["edition"] == 76:
        flakes += flurries(kit, np.random.default_rng(760431), None, courtyard=True)
    crowns = crown_snow.build(kit, LAYER)
    kit.info["snow"] = dict(banks=stats, flakes=flakes, crowns=crowns)
    print(
        "DRIFTS",
        len(stats),
        sum(r["quads"] for r in stats),
        "FLAKES",
        flakes,
        "BRANCH SNOW",
        len(crowns),
        sum(r["instances"] for r in crowns),
        flush=True,
    )
