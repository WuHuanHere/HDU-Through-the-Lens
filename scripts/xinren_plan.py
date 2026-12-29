"""Local axes follow the two long OSM wings. Constants are inferred design
coordinates. The cuts at the west passage and under the raised deck are real.
"""

from contextlib import contextmanager
from dataclasses import replace

from faculty_basis import ANGLE, O, world
from shapely import LineString, box, union_all
from shapely.affinity import rotate

OWNER = "w502268385"
GROUP = "30e · 信仁楼 | Xinren"
TAGS = dict(
    host=OWNER,
    basis="OSM w502268385, local 0140 and 0056. Inferred dimensions, ground passage, services and roof details.",
)
# Lower wings. The two exposed east corners match the original polygon.
SOUTH = box(44.35, 142.33, 102.27, 162.20)
S_EXT = box(102.27, 151.52, 108.68, 162.20)
S_STAIR = box(102.27, 147.55, 107.92, 151.52)
S_DROP = box(100.59, 142.33, 102.27, 147.55)
NORTH = box(49.813, 189.644, 135.02, 209.409)
N_SLOT = box(128.01, 189.644, 135.02, 198.226)
N_EXT = box(102.43, 183.05, 128.01, 189.644)
N_FILL = box(128.01, 195.52, 131.07, 198.226)
N_STAIR = box(128.01, 191.54, 134.04, 195.52)
CENTRE = box(50.22, 161.73, 65.055, 190.088)
OPEN = box(49.5, 165.511, 66.16, 187.167)
ANNEX = box(33.83, 135.45, 65.21, 147.90)
A_RETURN = box(28.57, 137.68, 33.83, 146.21)
WEST_N = box(40.74, 187.77, 51.01, 197.10)
WEST_S = box(40.34, 156.42, 44.35, 160.20)
SLOT = box(53.53, 209.4, 59.63, 216.26)
LOCAL = union_all(
    [
        SOUTH,
        S_EXT,
        S_STAIR,
        NORTH.difference(N_SLOT),
        N_EXT,
        N_FILL,
        N_STAIR,
        CENTRE,
        ANNEX,
        A_RETURN,
        WEST_N,
        WEST_S,
        SLOT,
    ]
)
# Nearer reads at 0 / 3 / 7 / 11 / 15 / 19 / 23 m. Not archival storey names.
LEVELS = (0.094, 2.924, 6.835, 10.853, 14.891, 18.909, 23.028)
UPPER = 27.259
CROWN = 33.146


def site(g):
    return rotate(g, ANGLE, origin=O, use_radians=True)


@contextmanager
def piece(kit, title, **attrs):
    with kit.mesh(GROUP, title, **(TAGS | attrs)) as b:
        yield b
        b.v = [(*world(u, v), z) for u, v, z in b.v]


def tag(f, t):
    p = list(f.g.exterior.coords)
    assert len(p) == 34 and abs(p[10][0] - 108.829) < 0.003
    g = site(LOCAL)
    assert g.geom_type == "Polygon" and g.is_valid
    t.update(
        label="信仁楼（1 教）",
        storeys=7,
        height_m=27.436,
        height_basis="East end and main parapet. Lower wing and attic from 0140; exposed stair blades rise higher.",
        reference="0140, 0056 / HDU news 2017-12-15",
        status="七道楼层轮廓含低层与退台，层数并非房号。东面和连桥据 0140，西侧另用 0056 估算。门扇开度、设备和背面推断。",
        area_removed_m2=round(f.g.area - g.area, 3),
        correction="Recess east stairs, follow north return in 0140 and widen west end of the centre wing. West passage and raised bridge kept separate from ground.",
    )
    return replace(f, g=g)


def cut(ground):
    return ground.difference(site(union_all([OPEN, S_DROP.buffer(0.042)])))


def reserve():
    return site(
        union_all(
            [
                box(33, 164.5, 127.32, 181.3),
                box(100.83, 158.99, 112.4, 187.58),
                box(30.57, 110.19, 92.9, 143.66),
                box(87.63, 123.25, 121.4, 147.77),
                box(64.26, 211, 122, 225.68),
            ]
        )
    )


def circulation(vehicle, plazas, network):
    # Extend w649184360 at its actual endpoint and lead through the portal.
    # The last stretch in the inner court reads as a narrow paved walk.
    line = next(g for k, g, _ in network if k == "w649184360")
    q = line.coords[-1]
    assert abs(q[0] - 74.021) < 0.02
    new = LineString([q, world(69.5, 176.43), world(51, 176.43), (32.0, 175.532)])
    plazas.extend(
        [
            new.buffer(2.35),
            site(box(38.31, 164.914, 69.31, 187.66)),
            site(
                LineString([(115, 173.04), (115, 178.25), (112.4, 182.41), (111.52, 184.76)]).buffer(
                    0.936
                )
            ),
            site(
                LineString(
                    [(66.02, 173.84), (67.53, 181.17), (76, 187.56), (102, 187.56), (104, 183.4)]
                ).buffer(0.996)
            ),
            site(box(66.0, 138.47, 100.9, 143.95)),
            site(box(42.5, 123.75, 62.28, 135.65)),
            site(box(42.12, 136.35, 66.72, 149.21)),
        ]
    )
    # Two photographed service spurs at the stair glazing.
    vehicle.append(
        site(LineString([(127.732, 188.88), (136.0, 188.88), (154.37, 186.97)]).buffer(2.037))
    )
    plazas.append(site(box(133.2, 190.833, 138.218, 202.37)))
    plazas.append(site(box(99.512, 144.568, 111.755, 153.126)))
    plazas.append(
        site(
            LineString([(57.51, 206.58), (57.51, 217.29), (116.61, 217.29), (123.51, 209.44)]).buffer(
                1.093
            )
        )
    )


def no_kerb():
    return union_all(
        [
            box(67.108, 169.78, 80.11, 175.434),
            box(33.92, 171.052, 37.9, 178.716),
            site(box(97.83, 141.3, 113.32, 148.01)),
            site(box(125.14, 186.69, 138.69, 191.44)),
        ]
    )
