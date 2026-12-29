"""Eastern strip between the courts. The south lane goes right through
the return. Its soffit, jambs, doors and service walls are real geometry.
The street-end towers follow the narrow white blade in 0025 and 0059.
"""

import xincheng_plan as P
from academic_bays import RED, gallery, guard, vestibule
from academic_parts import FRAME, WHITE, chiller, gutter, window
from mesh import segments
from shapely import box
from xincheng_hall import part
from xincheng_plan import HEAD, MN, MS, NS, SN, SPINE, H
from xincheng_plan import LEVELS as L


def frame_block(b, r, x, y, a, c):
    """A deep return with paired lights in each course and blank flanks."""
    s = b.frame((x, y), (a, y))
    half = s.length / 2
    for i, (z, h) in enumerate(segments(L[:-1])):
        s.box(half, 0.048, z - 0.127, s.length, 0.171, 0.234, WHITE)
        for k in range(2):
            pitch = s.length / 2
            t = pitch * (k + 0.5)
            if k:
                s.box(k * pitch, 0.137, z, 0.266, 0.462, h - z - 0.036, WHITE)
            if k == 1 and not i:
                window(s, t, z, 3.118, 3.16, 4, r, door=True)
            else:
                window(s, t, z + 0.985, pitch * 0.658, h - z - 1.892, 4, r, head=0.426)
                if i and k < 1 and r.random() < 0.8:
                    chiller(s, t + pitch * 0.372, h - 1.838, i + k)
    s = b.frame((a, y), (a, c))
    for z, h in segments(L[:-1]):
        s.box(s.length * 0.5, 0.06, z - 0.081, s.length, 0.171, 0.167, WHITE)
        if z == L[-3]:
            for k in range(3):
                s.box(1.627 + k * 1.614, 0.114, z + 1.783, 1.214, 0.286, 1.131, WHITE)
    for u in (0.37, s.length - 0.37):
        gutter(s, u, L[-2])


def fin(b, r, x, y, z, levels=L):
    # The wet wall and the lit stair glazing read separately in the
    # southern view. Leave the dark joints between landing panels.
    s = b.frame((x, y), (x + 5.955, y))
    b.box(x + 2.968, y + 0.141, -0.113, 5.903, 0.278, levels[-1] + 0.381, "slatesash")
    for i, (lo, hi) in enumerate(segments(levels)):
        vestibule(s, 2.962, 5.761, lo, hi, r, out=0.3, n=4, rails=bool(i))
    for d in (x - 0.128, x + 6.128):
        b.box(d, y + 4.611, -0.113, 0.297, 10.042, z, WHITE)
        b.box(d, y + 4.611, z - 0.123, 0.331, 10.116, 0.119, "alloy")
        b.box(d, y + 4.611, z - 0.014, 0.326, 10.117, 0.031, FRAME)
    b.box(x + 2.986, y + 0.146, levels[-1] - 0.109, 6.151, 0.481, 0.445, WHITE)
    b.box(x + 2.986, y + 1.805, z - 0.683, 6.268, 0.34, 0.569, WHITE)
    for k in range(6):
        b.box(x + 2.986, y + 2.839 + k * 0.943, z - 0.427, 6.224, 0.213, 0.264, WHITE)


def court(b, r, x, y, c, opening):
    # The staircase on the western face of the spine appears in frame 597.
    wall = b.frame((x, c), (x, y))
    h0 = HEAD if opening else L[0]
    top = L[1:] if not opening else (HEAD, *L[2:])
    raised = not opening and b.kit.info.get("edition", 0) >= 59
    if raised:
        # Recess the long run and put its rain conductor in the bay
        # beyond the flight. The level landing now has a full-height door.
        gallery(wall, top[1:], r, 5, plant=False)
        for k in range(5):
            u = wall.length * (k + 0.5) / 5
            if k == 4:
                window(wall, wall.length - 1.283, L[1], 1.848, 2.981, 2, r, door=True, out=0.119)
            else:
                window(wall, u, L[1] + 0.91, 4.113, 2.661, 5, r, depth=0.241)
    else:
        gallery(wall, top, r, 4 if opening else 5, plant=False)
    for z in top[1:]:
        wall.box(wall.length / 2, 0.262, z - 0.117, wall.length, 0.389, 0.213, WHITE)
    if opening:
        s = b.frame((x, c), (x, 424.395))
        window(s, 5.173, L[0], 4.769, 3.181, 5, r, door=True)
        s.box(5.173, 0.79, 3.666, 6.413, 2.11, 0.317, WHITE)
        window(s, 10.032, 1.064, 2.163, 2.484, 3, r)
        return
    if raised:
        s = b.frame((x, c - 0.193), (x, c - 7.008))
    else:
        s = b.frame((x, y + 6.931), (x, y + 0.116))
    window(s, 3.508, L[0], 4.972, 3.133, 5, r, door=True)
    for k in range(2 if raised else 3):
        u = wall.length - (12.317 if raised else 9.442) - k * 6.361
        window(wall, u, h0 + 0.928, 4.817, 2.302, 6, r)
    # A straight, offset upper approach hugs the classroom wall.
    start = y + 2.312
    end = start + 7.829
    left = x - 1.921
    b.box(x - 0.982, y + 1.181, L[1] - 0.311, 1.958, 2.366, 0.307, "steps")
    for d in (x - 0.189, left):
        b.box(d, start - 0.24, -0.143, 0.247, 0.393, L[1] + 0.18, WHITE)
    for j in range(26):
        pitch = (end - start) / 26
        height = L[0] + (26 - j) * (L[1] - L[0]) / 26
        b.box(
            x - 1.071, start + (j + 0.5) * pitch, height - 0.267, 1.687, pitch + 0.029, 0.265, "steps"
        )
    for d in (x - 0.292, left):
        start0 = (d, start, L[1])
        end0 = (d, end, L[0])
        b.rod(start0, end0, 0.213, WHITE, 8)
        for z in (0.397, 0.679, 0.963):
            b.rod((d, start, L[1] + z), (d, end, L[0] + z), 0.022, "alloy", 8)
        for j in range(14):
            t = j / 13
            b.cyl(d, start + (end - start) * t, L[1] * (1 - t) + L[0] * t, 0.982, 0.032, FRAME, 8)
    guard(b, [(left, y + 0.14), (left, start)], L[1], 0.979)


def arcade(kit, r):
    with part(kit, "东侧 · 南院车行门洞与台阶") as b:
        g = P.FINGER
        base = g.difference(P.THROUGH)
        b.solid(base, -0.173, HEAD + 0.029, RED)
        b.solid(g, HEAD, HEAD + 0.379, "soffit")
        b.solid(P.HIGH_EAST, HEAD + 0.374, H, RED, "roofFelt")
        b.solid(P.LOW_EAST, HEAD + 0.367, L[-2], RED, "roofFelt")
        b.solid(P.SPUR, -0.127, H, "soffit", "roofFelt")
        fin(b, r, -72.751, 396.658, 29.751)
        # Left and right internal walls. Never close the carriageway with
        # a window panel or a structural pier.
        a, c = P.THROUGH.bounds[1::2]
        for y, p, q in ((a, P.FOYER, SPINE), (c, SPINE, P.EAST)):
            s = b.frame((p, y), (q, y))
            w = s.length
            s.box(w / 2, 0.081, -0.112, w, 0.211, 1.257, "plinth")
            s.box(w / 2, 0.105, 4.861, w, 0.303, 0.506, WHITE)
            for k in range(3 if w < 12 else 5):
                u = 1.743 + k * 3.868
                if k == 1:
                    window(s, u, L[0], 3.154, 3.043, 4, r, door=True)
                else:
                    window(s, u, 1.433, 2.117, 2.222, 3, r, out=0.166, depth=0.312)
            s.box(w / 2, 0.222, HEAD - 0.596, w, 0.456, 0.634, "soffit")
        for x in (-71.837, -67.076, -63.547, -58.71, -53.826):
            for y in (416.94, 419.723, 422.912):
                if x > P.EAST and y > 421.133:
                    continue
                b.box(x, y, HEAD - 0.122, 0.921, 0.253, 0.137, "luminaire")
        court(b, r, SPINE, SN, MS, True)
        court(b, r, SPINE, MN, NS, False)
        # South branch rises above the side of the portal.
        s = b.frame((P.SE, P.FOOT), (P.FOYER, P.FOOT))
        gallery(s, L[1:], r, 3, plant=True)
        for k in range(3):
            window(s, 2.271 + 4.143 * k, 0.966, 3.413, 2.291, 4, r)
        s = b.frame((P.FOYER, P.FOOT), (P.FOYER, P.END))
        gallery(s, (HEAD, *L[2:]), r, 2, plant=True)
        # Glazed access along the centre and north offsets of the return.
        for x, y, a, c in [(P.EAST, 450.372, P.EYE, 460.856), (P.EN, 475.568, P.RECESS, 487.606)]:
            frame_block(b, r, x, y, a, c)
            s = b.frame((a, c), (x, c))
            gallery(s, L[:-1], r, 2, plant=True)
        for x, y, c in [(P.EAST, P.END, 450.372), (P.EN, 460.856, 475.568)]:
            s = b.frame((x, y), (x, c))
            gallery(s, L if y > 450 else (HEAD, *L[2:]), r, round((c - y) / 5.612))
            if y < 450:
                s = b.frame((x, 424.395), (x, c))
                for j in range(5):
                    door = j == 1
                    window(
                        s,
                        2.66 + j * 5.102,
                        L[0] if door else 1.002,
                        3.883,
                        3.236 if door else 2.28,
                        5,
                        r,
                        door=door,
                    )
        fin(b, r, -62.114, 446.931, 25.39, L[:-1])
        fin(b, r, -61.365, 473.354, 25.33, L[:-1])
        for x, y in ((-62.301, 446.913), (-61.601, 473.335)):
            b.solid(box(x, y, x + 6.358, y + 3.692), -0.156, L[-2] - 0.031, RED, "roofFelt")
