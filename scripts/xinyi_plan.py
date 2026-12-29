"""No. 2 / Xinyi. Inferred footprint pieces in the existing metric frame.
Keep both OSM link identifiers. All cut-outs are made before road generation.
"""

from dataclasses import replace

from shapely import LineString, box, union_all

OWNER = "w502268386"
GALLERIES = ("w512993535", "w512993536")
GROUP = "30f · 信义楼 | Xinyi"
BASIS = "South and west from 0070. East blade, disk and annex in 0053 and 0059. Interiors, concealed wings, openings, planting and service layout inferred."
FLOORS = (0.099, 2.904, 6.817, 10.892, 14.971, 19.08, 23.186, 27.437)
A = box(-123.424, 142.816, -67.477, 163.019)
A_STAIR = box(-127.225, 154.303, -115.749, 158.547)
B_WEST = box(-153.384, 179.979, -122.047, 201.378)
B_STEP = box(-149.482, 186.923, -114.932, 210.947)
B_STAIR = box(-157.674, 190.921, -146.418, 195.118)
B = box(-114.932, 190.589, -68.094, 210.947)
B_STAIR2 = box(-115.147, 189.639, -110.997, 198.48)
C_WEST = box(-162.133, 237.782, -123.698, 255.936)
C_TOWER = box(-166.322, 247.63, -157.08, 255.819)
C = box(-124.666, 244.816, -68.094, 259.447)
C_STEP = box(-114.236, 237.782, -67.902, 244.816)
C_STAIR = box(-124.655, 241.148, -120.44, 249.585)
ANNEX = box(-68.622, 134.891, -35.495, 146.844)
DISK = box(-35.88, 135.222, -29.538, 143.711)
LINKS = (
    box(-111.148, 210.947, -102.56, 237.782),
    box(-109.01, 163.019, -104.188, 190.589),
)
EAST = box(-68.094, 143.651, -57.696, 255.878)
TOWERS = (
    (-60.995, 158.375, -50.994, 162.564, 30.184),
    (-60.981, 200.684, -50.752, 204.925, 32.973),
    (-61.049, 235.59, -50.951, 239.814, 31.126),
)
E_BAY = box(-57.696, 187.18, -50.553, 200.682)
E_NORTH = box(-69.481, 239.559, -51.513, 259.575)
OVERHEAD = box(-72.438, 172.894, -56.023, 184.416)
NARCH = box(-69.016, 213.939, -55.442, 224.731)
# West entrance of the upper classrooms. Cut all the way through at grade.
SLOT = box(-124.238, 149.129, -115.088, 154.039)
CROSS = union_all((OVERHEAD, NARCH, SLOT, *LINKS))
SHAPE = union_all(
    [
        A,
        A_STAIR,
        B_WEST,
        B_STEP,
        B_STAIR,
        B,
        B_STAIR2,
        C_WEST,
        C_TOWER,
        C,
        C_STEP,
        C_STAIR,
        box(-123.713, 237.791, -114.19, 244.857),
        ANNEX,
        DISK,
        EAST,
        E_BAY,
        E_NORTH,
        *[box(*v[:4]) for v in TOWERS],
    ]
)
AXIS = (-62.813, 178.377)
FOOT = "w512993537"


def revise(f, t):
    if f.uid == OWNER:
        p = list(f.g.exterior.coords)
        assert len(p) == 47 and abs(p[24][0] + 127) < 0.033
        g = SHAPE
        assert g.geom_type == "Polygon" and g.is_valid
        t.update(
            label="信义楼（2 教）",
            storeys=7,
            height_m=27.526,
            height_basis="Parapet based on 0070. Mid wing lower roof 15.04 m, stair blades higher.",
            reference="2024-10-29 / 0070, 0053, 0059",
            status="东侧附楼和圆牌梯间超出原轮廓。阶梯教室、门洞和背面属近似。层数含底部带，不代表房号。两院连廊另列。",
            correction="Recess three classroom wings at steps in the rooflines. Extend southeast annex east to the blade facing the canal. Open east hall and road underneath.",
        )
    elif f.uid in GALLERIES:
        g = LINKS[GALLERIES.index(f.uid)]
        t.update(
            building_type="link",
            height_m=7.24,
            storeys=2,
            reference="0070",
            height_basis="Elevated gallery, soffit and terrace estimated",
            status="上盖与承重列柱分开构建。北廊后侧推断。",
            correction="Adjust span between measured faces and preserve clearance beneath.",
        )
    else:
        return f
    t["area_removed_m2"] = round(f.g.area - g.area, 3)
    return replace(f, g=g)


DRIVE = "w512993534"


def driveway(g):
    pts = list(g.coords)
    assert abs(pts[1][0] + 166) < 0.17
    return LineString(
        [
            pts[0],
            (-170.53, 245.85),
            (-167.596, 244.063),
            (-165.873, 240.097),
            (-164.636, 236.603),
            (-161.871, 233.897),
            *pts[2:],
        ]
    )


def line(g):
    # w512993537 cuts the west stair as drawn on the map. The 0070 walk
    # passes west of the stair and turns back at the junction in the courtyard.
    p = list(g.coords)
    if p[0][0] > p[-1][0]:
        p = p[::-1]
    assert abs(p[2][0] + 117.7) < 0.13
    return LineString(
        [
            p[0],
            (-134.742, 151.023),
            (-134.451, 156.963),
            (-133.347, 161.582),
            (-130.869, 164.757),
            (-124.23, 169.151),
            *p[2:],
        ]
    )


def reserve():
    return union_all(
        [
            CROSS.buffer(2.027),
            box(-130, 147.863, -114.581, 166.517),
            box(-140.33, 149, -115.141, 174.638),
            box(-105, 131.4, -71, 144),
            box(-52, 172, -34, 184),
            box(-162.38, 171.883, -148.53, 196.067),
        ]
    )


def cut(solids):
    return solids.difference(CROSS)


def courtyards(vehicle, plazas, network):
    service = next(g for k, g, w in network if k == "w512993534")
    assert service.distance(LineString([(-68, 218.8), (-58, 219.31)])) < 0.08
    plazas.extend(
        [
            box(-72.918, 173.198, -45.97, 183.684),
            box(-124.292, 149.215, -115.201, 153.99),
            box(-133.281, 149.408, -123.618, 153.953),
            box(-110.21, 163.001, -102.58, 188.14),
            box(-111.319, 211.084, -102.33, 238.018),
            box(-80.176, 144.295, -60.271, 157.948),
            box(-47.94, 145.975, -28.316, 154.52),
            box(-69.147, 129.966, -58.141, 135.486),
            box(-55.589, 211.576, -45.443, 224.331),
            box(-170.0, 238.37, -151.152, 246.568),
        ]
    )
    vehicle.extend(
        [
            LineString(
                [(-170.561, 184.9), (-164.054, 185.183), (-156.315, 185.214), (-155.487, 190.824)]
            ).buffer(2.267),
            LineString([(-151.89, 151.44), (-133.513, 151.36), (-115.935, 151.378)]).buffer(
                2.084, cap_style="flat"
            ),
        ]
    )


# Lower the kerb on BOTH sides of the change to stone at the water garden.
CARPET = LineString([(-48.002, 220.874), (-32.021, 223.621)]).buffer(2.732)


def no_kerb():
    return union_all(
        [
            box(-162, 147, -114, 155),
            box(-162, 174, -149, 196),
            box(-113, 213.47, -46, 224.491),
            box(-80, 171.631, -44, 184.672),
        ]
    )
