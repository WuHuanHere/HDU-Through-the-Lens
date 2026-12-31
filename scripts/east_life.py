"""Common wing and approach, geometry in the surveyed plan's local metres.

Trees and furniture take cues from HDU's public album. The campus guide
documents beverage vending in teaching buildings. No photo has located a
particular machine, lamp, seating bay or tree here. Retain all mapped exits,
stairs, door clearances and the axial roadway. No camera-dependent detail.
"""

from math import cos, pi, sin, tau
from random import Random
from east_plan import GROUP, GATE, SKY

BASIS = (
    "Campus guide 2021, HDU photo album 022/049; private winter photo record "
    "nine12-library-reference-20261231. Layout, planting and fixtures inferred."
)
ROWS = (366.864, 370.52, 374.231, 377.839)
COLS = (295.911, 299.58, 303.245)
SHADE = "东组团 · 门庭"


def overhead(b):
    lights = []
    # Existing structural ribs. House the diffusers inside a steel rim.
    for y in ROWS:
        b.box(299.58, y, SKY - 0.281, 11.696, 0.42, 0.291, "greycourse")
        for x in COLS:
            b.box(x, y, SKY - 0.306, 1.294, 0.269, 0.038, "alloy")
            b.box(x, y, SKY - 0.326, 1.214, 0.211, 0.026, "eastOpal")
            lights.append((x, y, SKY - 0.331))
    b.kit.info["east_lights"] = lights


def cooler(s, u):
    """Recessed buttons, pick-up tray, vented kick and several rows of stock."""
    r = Random(948)
    z = 0.099
    for dx in (-0.463, 0.465):
        for d in (0.364, 0.917):
            s.box(u + dx, d, z, 0.062, 0.063, 0.099, "rubber")
    s.box(u, 0.644, z + 0.079, 1.153, 0.829, 1.785, "railgrey")
    s.box(u, 1.062, z + 0.099, 1.143, 0.028, 1.742, "hdublue")
    s.box(u - 0.131, 1.081, z + 0.611, 0.834, 0.019, 1.136, "rubber")
    for v in (-0.549, 0.287):
        s.box(u + v, 1.116, z + 0.592, 0.016, 0.082, 1.165, "alloy")
    for k in range(5):
        h = z + 0.632 + 0.215 * k
        s.box(u - 0.13, 1.121, h, 0.828, 0.102, 0.022, "porcelain")
        for j in range(8):
            center = u - 0.492 + 0.103 * j
            depth = 1.127 + r.uniform(-0.013, 0.003)
            x, y = s.point(center, depth)
            m = ("silver", "red", "orange", "porcelainBlue", "hdublue", "aluminium")[
                (2 * k + j // 2) % 6
            ]
            if k < 2:
                s.b.cyl(x, y, h + 0.023, 0.135, 0.032, m, 10)
                s.b.cyl(x, y, h + 0.157, 0.005, 0.031, "steel", 10)
            else:
                s.b.cyl(x, y, h + 0.023, 0.136, 0.033, m, 10)
                s.b.cyl(x, y, h + 0.159, 0.026, 0.032, m, 10, 0.014)
                s.b.cyl(x, y, h + 0.185, 0.014, 0.015, "porcelain", 10)
            s.box(center, 1.167, h + 0.053, 0.049, 0.006, 0.019, "porcelain")
        s.box(u - 0.131, 1.175, h + 0.039, 0.831, 0.007, 0.013, "alloy")
    s.box(u - 0.131, 1.109, z + 1.718, 0.838, 0.055, 0.03, "eastOpal")
    s.box(u + 0.423, 1.084, z + 0.842, 0.228, 0.039, 0.478, "castiron")
    s.box(u + 0.423, 1.11, z + 1.134, 0.193, 0.021, 0.161, "blueWindow")
    s.box(u + 0.423, 1.119, z + 0.921, 0.093, 0.012, 0.095, "porcelain")
    s.box(u + 0.423, 1.127, z + 0.933, 0.068, 0.007, 0.071, "railgrey")
    s.box(u - 0.132, 1.093, z + 0.296, 0.682, 0.061, 0.199, "rubber")
    s.box(u - 0.131, 1.14, z + 0.458, 0.687, 0.11, 0.031, "alloy")
    for k in range(6):
        s.box(u + 0.409, 1.081, z + 0.171 + k * 0.022, 0.219, 0.014, 0.009, "rubber")


def rail(s, mid):
    length = 3.492
    for dx in (-1.626, -0.549, 0.542, 1.624):
        x, y = s.point(mid + dx, 0.337)
        s.b.cyl(x, y, 0.088, 1.065, 0.025, "steel", 10)
        s.b.cyl(x, y, 0.099, 0.035, 0.062, "alloy", 12)
        for dz in (0.187, 0.884):
            s.b.beam((x, y), s.point(mid + dx, 0.081), dz, 0.025, 0.022, "railgrey")
    for z in (0.238, 0.551, 0.879, 1.159):
        s.b.rod(
            (*s.point(mid - length / 2, 0.337), z),
            (*s.point(mid + length / 2, 0.337), z),
            0.033 if z > 1.12 else 0.014,
            "alloy",
            10,
        )


def edge(b):
    # Faced returns and practical handrails on both through views.
    for x, sign in ((GATE.bounds[0], 1), (GATE.bounds[2], -1)):
        p, q = (x, 365.713), (x, 379.196)
        s = b.frame(p, q) if sign == 1 else b.frame(q, p)
        for j in (0, 2):
            mid = 2.225 + j * 4.492
            s.box(mid, 0.159, 0.106, 3.942, 0.096, 1.144, "plinth")
            s.box(mid, 0.201, 1.223, 3.959, 0.154, 0.051, "greycourse")
            s.box(mid, 0.196, 0.113, 3.947, 0.138, 0.168, "castiron")
            if sign == 1 and not j:
                cooler(s, mid - 0.288)
            else:
                rail(s, mid)
        for v in (0.37, 4.647, 9.235, 13.026):
            t = v if sign == 1 else s.length - v
            s.box(t, 0.278, 0.108, 0.577, 0.554, 0.666, "plinth")
            s.box(t, 0.278, 0.774, 0.592, 0.579, 0.041, "alloy")
            s.box(t, 0.278, 0.101, 0.597, 0.592, 0.125, "castiron")
        # Laminated strips at eye level on the double glazed doors.
        u = 6.717
        for k in range(4):
            centre = u + (k - 1.5) * 0.8675
            s.box(centre, 0.093, 1.371, 0.794, 0.004, 0.077, "porcelain")
            s.box(centre, 0.093, 1.468, 0.794, 0.004, 0.013, "alloy")
            s.box(centre, 0.095, 2.644, 0.794, 0.051, 0.048, "railgrey")
        s.box(u, 0.154, 3.927, 3.268, 0.151, 0.251, "soffit")
        s.box(u, 0.197, 3.913, 3.317, 0.155, 0.04, "alloy")
        s.box(u, 0.167, 3.863, 2.022, 0.083, 0.071, "eastOpal")
        # Drainage slot and stretcher course. Leave the road itself unchanged.
        for j in range(15):
            t = 0.47 + j * 0.907
            s.box(t, 2.212, 0.097, 0.903, 0.142, 0.0065, "railgrey")
            s.box(t, 2.198, 0.1031, 0.892, 0.022, 0.003, "alloy")
            for k in range(11):
                s.box(t + (k - 5) * 0.081, 2.212, 0.1035, 0.016, 0.097, 0.002, "steel")
        for y in (366.083, 370.36, 374.949, 378.739):
            # Two protective reflectors on each of the four square piers.
            for z in (0.844, 0.926):
                b.box(x + sign * 0.253, y, z, 0.523, 0.554, 0.04, "oldgold")
        for y in (366.14, 378.65):
            for j in range(2):
                u = x + sign * (1.118 + j * 0.803)
                b.cyl(u, y, 0.097, 0.055, 0.114, "railgrey", 18)
                b.cyl(u, y, 0.134, 0.647, 0.062, "alloy", 16)
                b.cyl(u, y, 0.756, 0.059, 0.065, "alloy", 16, 0.048)
                b.cyl(u, y, 0.609, 0.053, 0.063, "red", 16)
                b.cyl(u, y, 0.693, 0.026, 0.063, "porcelain", 16)


def seat(b, x, y):
    # Short louvred timber bench with a stone core, inspired by the HDU
    # axial seating. One seat edge against the planted strip.
    z = 0.099
    for a in (-0.698, 0.698):
        b.box(x, y + a, z - 0.02, 0.58, 0.164, 0.358, "fanGranite")
        b.box(x, y + a, z + 0.307, 0.612, 0.141, 0.065, "castiron")
    b.box(x, y, z + 0.076, 0.392, 1.385, 0.251, "plinth")
    for k in range(7):
        v = x + (k - 3) * 0.094
        b.box(v, y, z + 0.364, 0.086, 1.856, 0.064, "timber")
        for dy in (-0.698, 0.698):
            b.cyl(v, y + dy, z + 0.427, 0.003, 0.0069, "steel", 8)
    for sign in (-1, 1):
        for k in range(6):
            b.box(x, y + sign * 0.783, z + 0.08 + k * 0.045, 0.466, 0.032, 0.018, "alloy")
        b.box(x, y + sign * 0.879, z + 0.042, 0.641, 0.084, 0.356, "timber")


def garden(kit):
    rng = Random(38866)
    with kit.mesh(GROUP, SHADE + " · 坐凳与绿化", basis=BASIS) as b:
        seat(b, 293.237, 354.196)
        seat(b, 305.462, 354.415)
        # Set roots in the actual uncovered soil (Z=0) rather than footways.
        rows = [
            (293.211, 338.061, "Camphor 1", 0.794, 0.891),
            (305.938, 337.889, "Camphor 0", 0.926, 0.923),
            (293.183, 346.747, "Tree 2", 0.782, 0.937),
            (305.954, 346.124, "Camphor 1", 0.858, 0.931),
            (294.763, 355.284, "Maple 1", 0.673, 0.811),
            (304.264, 355.993, "Maple 0", 0.768, 0.776),
        ]
        for x, y, name, scale, height in rows:
            kit.instance(
                GROUP,
                name,
                (x, y, 0),
                [scale, scale * 0.926, height],
                rng.uniform(0, tau),
                basis=BASIS,
                grove="East court",
            )
            for j in range(29):
                a = j * tau / 29 + rng.uniform(-0.143, 0.143)
                d = rng.uniform(0.244, 0.776)
                offset = d * cos(a)
                if y > 352 and abs(offset) > 0.372:
                    continue
                kit.instance(
                    GROUP,
                    "Grass · 麦冬" + str(j % 3),
                    (x + offset, y + d * sin(a), -0.006),
                    rng.uniform(0.77, 1.461),
                    a + 0.181,
                    basis=BASIS,
                )
        for x in (292.41, 306.166):
            for y in (338.178, 343.07, 347.861):
                for j in range(5):
                    p = [x + rng.uniform(-0.67, 0.67), y + rng.uniform(-1.37, 1.37), -0.011]
                    scale = rng.uniform(0.449, 0.766)
                    kit.instance(
                        GROUP,
                        rng.choice(("Laurel", "Pittosporum", "Photinia")),
                        p,
                        [scale, scale, scale * 1.259],
                        rng.uniform(0, tau),
                        basis=BASIS,
                    )
    # Parking against the side courts, between the broad stair and the door.
    # Use existing six bicycle prototypes. Independent seed preserves all
    # other road traffic and bike colours.
    for x, angle in ((292.521, pi), (306.463, 0)):
        for j in range(8):
            if j == (3 if angle else 6):
                continue
            y = 356.481 + j * 0.796
            kit.instance(
                GROUP,
                "City cycle " + str(rng.randrange(6)),
                (x + rng.uniform(-0.19, 0.182), y + rng.uniform(-0.043, 0.048), 0.099),
                rng.uniform(0.918, 1.044),
                angle + rng.uniform(-0.156, 0.195),
                basis=BASIS,
                east_parking=True,
            )


def build(kit):
    with kit.mesh(GROUP, SHADE + " · 架空层与售货机", basis=BASIS, host="w512993538") as b:
        edge(b)
    garden(kit)
