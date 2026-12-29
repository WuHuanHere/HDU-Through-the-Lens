"""Details of the residential courts (local study 0203). Heights and identifications
are estimates. Buildings without an independent view borrow a neighbouring type.
The original footprints, including the stepped courtyards, are retained.
"""

from math import ceil
from random import Random

from lodging import EAVE_RISE, housing
from mesh import polygons, segments
from residence import BAY, DECK, GROUP, METAL, WALL, WHITE, bay, entry, gable, stair
from room_front import PEACH, SAND, install
from shapely import LineString, Point

EAVES_BAND = 0.847
CROWN = 1.032
# Inferred from 0203_0014. The back edge of the pitched tiles is
# visibly lower than the transverse frame, leaving its bracing exposed.
TILE_RISE = 1.151


def panels(f):
    return (
        PEACH
        if f.name
        in (
            "宿舍3",
            "宿舍4北",
            "宿舍6南",
            "宿舍6北",
            "宿舍12南",
            "宿舍12北",
            "宿舍16",
            "宿舍18",
            "宿舍21",
            "宿舍22",
        )
        else SAND
    )


def label(f, t, edition=24):
    kind = housing(f)
    if kind not in ("tower", "east", "court"):
        return
    if edition >= 73 and f.uid == "w512991394":
        assert f.name == "宿舍6北" and kind == "court"
        t.update(
            reference="0203 / library25 / Wenyi B (probable short north return)",
            status="藤廊东侧照片可见窗带东端的坡顶楼梯间，推断对应本楼北向短段。保留轮廓与高度，具体开间、层高和楼梯尺寸未测量。",
        )
        return
    if f.name in ("宿舍3", "宿舍4南"):
        t.update(
            storeys=7,
            height_m=23.12,
            height_basis="Eaves approx. 2 m higher than no.2. Seven estimated tiers including obscured base, inferred from 0203.",
            reference="0203 / library25",
            status="浅黄色、顶层白、深色坡瓦与露天排架。楼层为画面推断，树下底层及背面待证。",
        )
    elif f.name == "宿舍2":
        t.update(
            storeys=6,
            height_m=20.96,
            height_basis="Visible shopfront below five glazed tiers. Relative eave to paving from 0203 frame 449.",
            reference="0203 / library25",
            status="下层店面，白色窗框、浅黄窗间墙。店名和后侧待证。",
        )
    elif kind == "tower":
        t.update(
            status="上部三层白色，中下部浅黄，18 层暂用二手资料。21 层标签冲突未定。",
            reference="0203 / library25 / Sohu n502317300 + 192645082",
        )
    elif kind == "east":
        t.update(
            reference="0203 / library25, partly occluded",
            status="东排组团平顶，端部浅杏色小阳台，开敞外廊及楼层分色推断",
        )
    else:
        t.update(
            reference="analogy to visible ranks of 0203 + library25",
            status="参照文一苑近排推断，开间、外墙、楼梯、层数与屋面待逐栋核实",
        )


def terrace(s, shape, lo, hi, h):
    """Transverse beams at roof level. Each support lands on the same footprint.
    A separate clear strip at each end allows for the stair and solid return."""
    if hi - lo < 9:
        return
    x1, x2 = lo + 3.538, hi - 5.104
    n = max(2, round((x2 - x1) / 3.626))
    inset = shape.buffer(-0.468)
    detailed = s.b.kit.info.get("edition", 0) >= 46
    web_height = 2.216 if detailed else EAVE_RISE
    previous = None
    for i in range(n + 1):
        x = x1 + (x2 - x1) * i / n
        # Keep a gap for the paired water tanks above the retail row.
        if (
            s.b.kit.info.get("edition", 0) >= 25
            and s.b.item[1].startswith("宿舍2 ·")
            and x > s.length - 10.95
        ):
            continue
        cut = LineString([s.point(x, 1.0), s.point(x, -32.3)]).intersection(inset)
        runs = [cut] if cut.geom_type == "LineString" else list(cut.geoms)
        if not runs:
            continue
        nearest = min(runs, key=lambda c: c.distance(Point(s.point(x, 0))))
        if nearest.is_empty or nearest.distance(Point(s.point(x, 0))) > 2.18:
            continue
        a = 3.53 if detailed else 3.12
        b = min(23.0, nearest.length + 0.79) - 3.132
        if detailed:
            b -= 0.36
        if b - a < 4.6:
            continue
        mid = (a + b) / 2
        span = b - a
        # The dark upper surface, light flank and diagonal seen between the eaves
        # are modelled separately. Internal bracing detail is a type inference.
        s.box(x, -mid, h + web_height - 0.342, 0.231, span + 0.51, 0.381, "roofweb")
        s.box(x, -mid, h + web_height + 0.026, 0.244, span + 0.543, 0.064, "ridge")
        s.box(x, -mid, h + 0.045, 0.186, span, 0.141, "oxide")
        for end in (a, b):
            s.box(x, -end, h, 0.217, 0.28, web_height - 0.148, "roofweb")
            if detailed and previous is not None:
                xa, ba, bb = previous
                edge = ba if end == a else bb
                for dz, rad, mat in [
                    (web_height - 0.054, 0.088, "roofweb"),
                    (web_height - 0.317, 0.043, "ridge"),
                ]:
                    s.b.rod((*s.point(x, -end), h + dz), (*s.point(xa, -edge), h + dz), rad, mat, 8)
                s.b.rod(
                    (*s.point(x, -end), h + 0.133),
                    (*s.point(xa, -edge), h + web_height - 0.143),
                    0.129,
                    "roofweb",
                    8,
                )
                s.box(x, -end, h + 0.147, 0.341, 0.352, 0.211, "greycourse")
            elif not detailed and i > 0:
                s.b.rod(
                    (*s.point(x, -end), h + 0.065),
                    (*s.point(x - 2.912, -end), h + web_height - 0.141),
                    0.087,
                    "roofweb",
                    6,
                )
            direction = 1 if end == a else -1
            s.b.rod(
                (*s.point(x, -end), h + web_height - 0.203),
                (*s.point(x, -end - 2 * direction), h + 0.143),
                0.087,
                "roofweb",
                6,
            )
        s.box(x, -mid, h, 0.156, 0.238, web_height - 0.154, "roofweb")
        previous = (x, a, b)
        # A few short vent pipes, with separate caps.
        if i % 3 == 1:
            for n0 in (-0.19, 0.19):
                xy = s.point(x + 0.598 + n0, -a - 1.074)
                s.b.cyl(*xy, h, 1.566, 0.079, "enamel", 10)
                s.b.cyl(*xy, h + 1.534, 0.123, 0.117, WALL, 10)


def side(s, n, h, kind, coat):
    length = s.length
    if length < 2:
        return
    s.box(length / 2, -0.024, 0.075, length, 0.174, 0.35, "plinth")
    if length < 8.16:
        s.box(length / 2, -0.104, h - 0.187, length, 0.407, 0.406, WHITE)
        return
    depth = (h - EAVES_BAND if kind == "court" else h) / n
    pitched = kind == "court"
    if not pitched:
        s.box(length / 2, 0.036, h - 0.285, length, 0.518, 0.877, WALL)
        s.box(length / 2, 0.099, h + 0.592, length + 0.12, 0.587, 0.112, WHITE)
    else:
        # The two sloping end panels join the far parapet and the near
        # balcony. Model this as a continuous roof over a closed gable, even
        # at the opposite end where a transverse staircase interrupts it.
        depth_in = 5.81 if s.v > 0 else 7.075
        rise = TILE_RISE if s.b.kit.info.get("edition", 0) >= 46 else EAVE_RISE
        curve = [(3.206, rise), (0.5 * length, EAVE_RISE + 1.14), (length - 3.206, rise)]

        def profile(dist):
            return [(*s.point(u, dist), h + z) for u, z in [(3.206, 0), *curve, (length - 3.206, 0)]]

        front = profile(0.131)
        inner = profile(-depth_in)
        s.b.poly(front[::-1], WHITE)
        s.b.poly(inner, "roofweb")
        for j in range(len(front)):
            q = (j + 1) % len(front)
            s.b.poly([front[j], front[q], inner[q], inner[j]], "tea_tile" if j in (1, 2) else "roofweb")
        for (a, base), (b, top) in segments(curve):
            count = max(3, round((b - a) / 0.308))
            for i in range(count + 1):
                t = i / count
                s.box(
                    a + t * (b - a),
                    0.057 - depth_in / 2,
                    h + base + (top - base) * t - 0.022,
                    0.051,
                    depth_in + 0.15,
                    0.041,
                    "ridge",
                )
        for a, b in segments(front[1:4]):
            s.b.rod(a, b, 0.092, WHITE, 6)
            s.b.rod((*a[:2], a[2] + 0.091), (*b[:2], b[2] + 0.091), 0.067, "ridge", 6)
        s.box(length / 2, 0.05, h - 0.324, length + 0.035, 0.438, 0.403, WHITE)
        s.box(length / 2, 0.044, h - 0.401, length, 0.18, 0.082, "ridge")
    mid = length * 0.501
    width = min(2.285, 0.176 * length)
    tower = kind == "tower" and s.b.kit.info.get("edition", 0) >= 25
    for sign in (-1, 1):
        u = mid + sign * (length * 0.252 + width * 0.235)
        w = length * 0.434 - width * 0.563
        for j in range(n - (1 if kind != "tower" else 3)):
            if tower:
                from wenyi_upper import rise

                base, pitch = rise(j, h, n, kind)
                s.box(u, 0.055, 0.363 + base, w, 0.145, pitch - 0.351, coat)
            else:
                s.box(
                    u, 0.055, 0.363 + j * depth, w, 0.145, depth - 0.351, PEACH if not pitched else coat
                )
        s.box(u + sign * (w * 0.5 + 0.112), 0.081, 0.281, 0.241, 0.209, h - 0.352, WHITE)
    for j in range(n):
        z = (rise(j, h, n, kind)[0] if tower else j * depth) + 0.105
        s.box(length / 2, 0.068, z, length - 0.062, 0.156, 0.281, WHITE)
        s.box(mid - 0.092, 0.101, z + 0.135, 1.137, 0.13, 2.446, "greyglass")
        for v in (-0.587, 0, 0.587):
            s.box(mid - 0.092 + v, 0.211, z + 0.127, 0.056, 0.096, 2.466, WHITE)
        s.box(mid - 0.092, 0.198, z + 2.311, 1.212, 0.098, 0.068, "enamel")
        s.box(mid - 0.092, 0.208, z + 2.588, 1.239, 0.17, 0.096, WHITE)
        if j == 0:
            s.box(mid, 0.28, z, width, 0.682, 0.153, "steps")
            continue
        s.box(mid, 0.526, z - 0.121, width, 1.173, 0.199, WALL)
        s.box(mid, 1.077, z - 0.174, width + 0.03, 0.135, 0.264, WHITE)
        for dh in (0.173, 0.882, 1.096):
            s.box(mid, 1.073, z + dh, width - 0.043, 0.041, 0.039, METAL)
            for sign in (-1, 1):
                s.box(mid + sign * (width / 2 - 0.044), 0.561, z + dh, 0.046, 1.044, 0.041, METAL)
        for j0 in range(15):
            s.box(mid + (j0 / 14 - 0.5) * (width - 0.083), 1.07, z + 0.037, 0.027, 0.034, 1.099, METAL)
        for k in range(6):
            for sign in (-1, 1):
                s.box(
                    mid + sign * (width / 2 - 0.044),
                    0.113 + 0.153 * k,
                    z + 0.036,
                    0.027,
                    0.026,
                    1.083,
                    METAL,
                )
    for sign in (-1, 1):
        u = mid + sign * (width * 0.5 + 0.116)
        s.box(u, 0.072, 0.252, 0.301, 0.162, h - 0.255, WHITE)
        s.b.cyl(*s.point(u, 0.194), 0.243, h - 0.143, 0.061, "enamel", 10)


def cabin(s, x, width, h):
    """Louvred daylight gap just under the pitched roof over the stair."""
    low = h + 1.168 + CROWN
    s.box(x, 1.613, low, width - 0.072, 0.039, 0.864, "shutter")
    s.box(x, 0.06, low, width + 0.07, 3.167, 0.049, "enamel")
    for i in range(6):
        s.box(x + width * (i / 5 - 0.5) * 0.932, 1.646, low, 0.103, 0.108, 0.863, WHITE)
    for sign in (-1, 1):
        u = x + sign * width * 0.492
        s.box(u, -0.751, low, 0.057, 4.628, 0.894, "zinc")
        for i in range(6):
            s.box(u + sign * 0.057, 1.389 - i * 0.829, low, 0.098, 0.122, 0.871, WHITE)
    for j in range(5):
        s.box(x + (j - 2) * 0.151 * width, 1.685, h - 0.112, 0.103, 0.136, 1.393 + CROWN, WHITE)
    s.box(x, 1.67, low - 0.075, width + 0.145, 0.279, 0.149, WHITE)


def shops(s, a, end, count, h):
    """Only the awning and colour rhythm are resolved. No guessed business names."""
    n = max(3, count // 2)
    w = (end - a) / n
    for i in range(n):
        x = a + w * (i + 0.5)
        s.box(x, 0.168, 0.166, w - 0.093, 0.361, h - 0.136, "plinth")
        s.box(x, 0.364, 0.22, w - 0.311, 0.089, 2.758, "glass2")
        for j in range(7):
            s.box(x + (j / 6 - 0.5) * (w - 0.321), 0.42, 0.228, 0.067, 0.07, 2.745, "silver")
        s.box(x, 0.416, 2.457, w - 0.289, 0.076, 0.086, "silver")
        for j in (-1, 1):
            s.box(x + 0.117 * j, 0.528, 0.922, 0.033, 0.059, 0.819, "silver")
        s.box(x, 0.744, 2.925, w - 0.047, 1.491, 0.136, "zinc")
        s.box(
            x,
            0.648,
            3.049,
            w - 0.056,
            0.288,
            0.959,
            ("trimedge", "metalback", "brushed", "searail", "metalback", "brick2")[i % 6],
        )
        s.box(x, 0.415, 4.015, w - 0.106, 0.889, h - 4.019, WALL)
        s.box(x, 0.703, 0.081, w - 0.034, 1.436, 0.136, "forestone")
        s.box(x - w * 0.5, 0.58, 0.18, 0.29, 1.202, h - 0.197, WALL)


def build(kit, f, t):
    kind = housing(f)
    n, h = t["storeys"], t["height_m"]
    name = f.name or f.uid
    rng = Random(int(f.uid[1:]))
    coat = panels(f)
    if not hasattr(kit, "wenyi_rooms"):
        kit.wenyi_rooms = set()
    shape = f.g.simplify(0.5)
    pitched = kind == "court"
    high = kind == "tower"
    revised = kit.info.get("edition", 0) >= 25
    if revised:
        from wenyi_upper import LEFT, RIGHT, rise, tanks
    retail = name == "宿舍2"
    with kit.mesh(GROUP, name, **t) as b:
        b.solid(f.g, -0.18, h, WALL, "roof")
    with kit.mesh(GROUP, name + " · 楼梯与排架", osm=f.uid, basis=t["status"], design=kind) as b:
        for poly in polygons(shape):
            for p, q in segments(poly.exterior.coords):
                s = b.frame(p, q)
                length = s.length
                if abs(s.u) < 0.94 or length < 11.24:
                    side(s, n, h, kind, coat)
                    continue
                face = s.u > 0
                # In the oblique view from the stairs B a projecting
                # stair precedes the windows at the east end of the short
                # return. Keep the same footprint, room modules and eaves.
                # Both faces remain north-facing. Only the bay order changes.
                short_return = (
                    kit.info.get("edition", 0) >= 73
                    and f.uid == "w512991394" and not face
                    and 18 < length < 20
                )
                margin = 5.963 if high else 3.912 if pitched else 3.667
                a = margin if face or high else 1.06
                end = length - margin if high or not face else length - 0.643
                if short_return:
                    assert pitched and not high
                    a, end = margin, length - 1.06
                if revised and high:
                    a = LEFT if face else RIGHT
                    end = length - (RIGHT if face else LEFT)
                if face or high or short_return:
                    stair(s, a / 2, a - 0.073, h, n, kind)
                    if pitched:
                        cabin(s, margin / 2, margin - 0.073, h)
                if (not face or high) and not short_return:
                    stair(s, (length + end) / 2, length - end - 0.073, h, n, kind)
                    if pitched:
                        cabin(s, length - margin / 2, margin - 0.073, h)
                if pitched:
                    gable(
                        s,
                        a if face or short_return else -0.173,
                        length + 0.174 if face or short_return else end,
                        h,
                        TILE_RISE if kit.info.get("edition", 0) >= 46 else EAVE_RISE,
                        1.627,
                        3.206,
                    )
                    x0, x1 = (a, length + 0.14) if face or short_return else (-0.131, end)
                    s.box(
                        (x0 + x1) / 2, 0.531, h - EAVES_BAND, x1 - x0, 1.207, EAVES_BAND - 0.032, WHITE
                    )
                    s.box((x0 + x1) / 2, 1.113, h - EAVES_BAND + 0.045, x1 - x0, 0.303, 0.082, "enamel")
                    count = round((x1 - x0) / 0.673)
                    for j in range(count):
                        s.box(
                            x0 + (j + 0.5) * (x1 - x0) / count,
                            1.222,
                            h - 0.77,
                            0.082,
                            0.183,
                            0.539,
                            WHITE,
                        )
                    if face:
                        terrace(s, shape, a, end, h)
                else:
                    s.box(length / 2, 0.467, h - 0.362, length, 2.118, 0.78, WALL)
                    s.box(length / 2, 0.473, h + 0.419, length + 0.136, 2.254, 0.165, WHITE)
                    if high:
                        for i in range(3):
                            s.box(length / 2, 1.387, h - 0.46 - i * 0.154, length, 0.523, 0.065, WHITE)
                if revised and face and (not pitched or retail):
                    tanks(s, shape, h, high, pitched)
                s.box(length / 2, 0.39, 0.067, length, 0.796, 0.279, "plinth")
                num = max(2, 2 * round((end - a) / (2 * 3.55)))
                if face:
                    num = {"宿舍4南": 14, "宿舍3": 12, "宿舍2": 12, "宿舍32": 20}.get(name, num)
                dx = (end - a) / num
                for x in (a, end):
                    s.box(x, 0.612, 0.213, 0.171, 1.459, h - 0.215, WHITE)
                if retail and face:
                    shops(s, a, end, num, 4.461)
                for i in range(num):
                    x = a + (i + 0.5) * dx
                    for j in range(n):
                        height = (h - EAVES_BAND if pitched else h) / n
                        z = j * height + 0.132
                        if revised and high:
                            base, height = rise(j, h, n, kind)
                            z = base + 0.132
                        if retail and face:
                            if j == 0:
                                continue
                            height = (h - EAVES_BAND - 4.461) / (n - 1)
                            z = 4.461 + (j - 1) * height
                        elif j == 0 and i == num // 2:
                            entry(s, x, dx - 0.182)
                            continue
                        if face:
                            tone = WHITE if j >= n - (3 if high else 1) else coat
                            style = (
                                ("paired" if retail else "glazed")
                                if pitched
                                else ("high" if high else "flat")
                            )
                            k = rng.choices(range(6), weights=(28, 7, 17, 14, 7, 27))[0]
                            if revised and high:
                                k = rng.choices(range(6), weights=(13, 19, 12, 10, 33, 13))[0]
                            proto = install(kit, style, tone, k, bool(i % 2))
                        else:
                            k = rng.randrange(8)
                            proto = f"Rear of Wenyi {k}"
                            if proto not in kit.wenyi_rooms:
                                with kit.mesh("MASTER", proto) as inner:
                                    bay(inner, "return", k)
                                kit.wenyi_rooms.add(proto)
                        kit.instance(
                            DECK,
                            proto,
                            (*s.point(x, 0), z),
                            (dx / BAY, 1.0, height / 3.3),
                            s.a,
                            osm=f.uid,
                            floor=j + 1,
                            bay=i + 1,
                            southern=face,
                        )
        if not pitched:
            # Continuous guard and a small service enclosure. Tall double ends
            # carry two groups of lift machinery as suggested by 0203.
            inner = shape.buffer(-1.07)
            for poly in polygons(inner):
                for p, q in segments(poly.exterior.coords):
                    s = b.frame(p, q)
                    for z in (h + 0.221, h + 0.912, h + 1.091):
                        s.box(s.length * 0.5, 0, z, s.length, 0.041, 0.051, "silver")
                    count = ceil(s.length / 1.661)
                    for i in range(count):
                        s.box((i + 0.5) * s.length / count, 0, h, 0.059, 0.062, 1.116, "silver")
            inset = shape.buffer(-5.119)
            if not inset.is_empty:
                a, c, d, e = inset.bounds
                for x in [a + 1.88, d - 1.88] if high else [(a + d) * 0.5]:
                    y = (c + e) * 0.5
                    b.box(x, y, h, 5.293, 4.517, 2.739 if high else 1.659, WHITE)
                    b.box(x, y, h + (2.739 if high else 1.659), 5.527, 4.687, 0.173, "enamel")
                    for i in range(8):
                        b.box(x - 0.829, y - 2.312, h + 0.615 + 0.085 * i, 1.581, 0.132, 0.057, "zinc")
