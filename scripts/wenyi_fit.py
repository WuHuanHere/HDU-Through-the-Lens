"""Room-by-room checks in partial views of 0203. Rectangles at original 4K
resolution. Compensate for the asymmetric crop in the Blender camera itself.
A pinhole leaves some radial distortion at the edge of this wide-angle frame.
"""

import numpy as np
from lodging import STAIR_RISE
from registration import describe, solve_camera
from residence_fit import solve as skylines
from site_data import fitted, read
from wenyi import CROWN, EAVES_BAND, label

CROPS = {"0203_0014": (160, 708, 992, 558), "0203_0449": (2768, 756, 1024, 576)}


def check(name, f, t):
    side = name == "宿舍4南"
    key = "0203_0014" if side else "0203_0449"
    ox, oy, w, h = CROPS[key]
    pts = []
    frame = list(f.g.simplify(0.5).exterior.coords)
    p, q = min(zip(frame, frame[1:]), key=lambda s: s[0][1] + s[1][1])
    if p[0] > q[0]:
        p, q = q, p
    start = np.array(p)
    u = np.subtract(q, p)
    length = np.linalg.norm(u)
    u = u / length
    outside = np.array([u[1], -u[0]])
    margin = 3.912
    gutter = 1.627
    bays = 14 if side else 12
    height = t["height_m"]
    pitch = (height - EAVES_BAND) / 7 if side else (height - EAVES_BAND - 4.461) / 5
    dx = (length - 0.643 - margin) / bays

    def mark(k, x, y, z, uv, use=True):
        pts.append((k, [*(start + u * x + outside * y), z], uv, use))

    mark("eave west", margin, gutter, height, (129, 187) if side else (148, 198))
    mark("eave east", length + 0.174, gutter, height, (820, 186) if side else (907, 233))
    mark("stair cap", margin / 2, 1.89, height + STAIR_RISE + CROWN, (81, 119) if side else (120, 120))
    # The ridge actually lies halfway along the short facade. The east
    # boundary of No. 2 is not quite perpendicular to the front elevation.
    east = max(zip(frame, frame[1:]), key=lambda pair: pair[0][0] + pair[1][0])
    ridge = np.array(east).mean(axis=0) + u * 0.131
    pts.append(("tile return", [*ridge, height + 3.11], (866, 123) if side else (888, 151), False))
    # Drawn centre of the circular fan. Use a few end points to estimate
    # scale and roll; keep intermediate strips, the next levels and the
    # three-dimensional setback of the roof as checks.
    if side:
        rows = [
            [
                (163, 237),
                (191, 237),
                (262, 236),
                (290, 236),
                (362, 236),
                (390, 236),
                (461, 236),
                (487, 236),
                (558, 236),
                (586, 236),
                (659, 236),
                (685, 236),
                (756, 236),
                (782, 236),
            ],
            [
                (167, 278),
                (197, 278),
                (267, 278),
                (296, 278),
                (365, 278),
                (394, 278),
                (464, 278),
                (493, 278),
                (562, 278),
                (590, 278),
                (661, 278),
                (689, 278),
                (759, 278),
                (789, 278),
            ],
            [
                (171, 323),
                (202, 323),
                (272, 323),
                (301, 323),
                (368, 324),
                (398, 324),
                (468, 324),
                (497, 324),
                (565, 324),
                (594, 324),
                (664, 324),
                (693, 324),
                (763, 324),
                (792, 324),
            ],
        ]
    else:
        rows = [
            [
                (176, 249),
                (217, 250),
                (291, 253),
                (334, 254),
                (411, 259),
                (456, 260),
                (534, 266),
                (579, 268),
                (661, 272),
                (708, 274),
                (793, 280),
                (842, 282),
            ],
            [
                (178, 302),
                (212, 300),
                (288, 304),
                (330, 306),
                (406, 310),
                (451, 314),
                (529, 320),
                (575, 322),
                (657, 326),
                (702, 328),
                (786, 332),
                (833, 336),
            ],
            [
                (168, 344),
                (208, 347),
                (285, 351),
                (325, 354),
                (403, 360),
                (445, 362),
                (524, 368),
                (569, 371),
                (651, 376),
                (694, 380),
                (781, 386),
                (826, 388),
            ],
        ]
    for j, line in enumerate(rows):
        for i, pixel in enumerate(line):
            position = (
                margin
                + (i + 0.5 + (1 if i % 2 == 0 else -1) * ((0.871 if side else 0.663) - 0.087) / 3.6)
                * dx
            )
            z = height - EAVES_BAND - (j + 1) * pitch + (0.132 if side else 0) + 0.703 * pitch / 3.3
            mark(
                f"fan {j + 1} / {i + 1}", position, 1.701, z, pixel, i in (0, bays - 1) and j in (0, 2)
            )
    # The starting point is approximate. Refit solely to visible features of
    # this building. Restore original principal-point offsets after cropping.
    yshift = (1080 - oy - h * 0.5) / w
    xshift = (ox + w * 0.5 - 1920) / w
    guess = (
        [6.27, 431.73, 56.887, -0.031, -0.228, 26.58 * 3840 / w, 0]
        if side
        else [34.9, 435.69, 57.1, -0.337, -0.226, 26.58 * 3840 / w, 0]
    )
    delta = [16, 15, 10, 0.21, 0.18, 7.4, 0.067]
    ph = (yshift, xshift)
    # Keep the optical centre fixed. There is no need to estimate two more
    # degrees of freedom in a nearly frontal photograph of a single wall.
    working = [(a, b, [c[0] + xshift * w, c[1] - yshift * w], d) for a, b, c, d in pts]
    pose = solve_camera(
        working,
        guess,
        ([x - d for x, d in zip(guess, delta)], [x + d for x, d in zip(guess, delta)]),
        (w, h),
        lambda p: [(p[5] - guess[5]) / 1.35, p[6] * 105] + [(p[i] - guess[i]) / 3.4 for i in range(3)],
    )
    result = describe(pts, np.r_[pose, ph], (w, h), "Local " + key)
    result["crop_4k"] = [ox, oy, w, h]
    return result


def make(library):
    ranks = {f.name: (f, t) for f, t in fitted(list(read(False))) if t["building_type"] == "dorm"}
    for f, t in ranks.values():
        label(f, t)
    row = skylines(library, targets=ranks)
    row["since"] = 24
    row["warning"] = (
        "Combined library25 photo and two off-axis 4K crops from 0203. Windows and AC positions approximate. Occlusion, ground, axial datum and storey counts uncertain."
    )
    for cam, name in [("Wenyi4S", "宿舍4南"), ("Wenyi2", "宿舍2")]:
        obs = check(name, *ranks[name])
        row["cameras"][cam] = obs
        print(
            cam,
            "FIT",
            round(obs["fit_median"], 2),
            "REVIEW",
            round(obs["review_median"], 2),
            "MAX",
            round(obs["review_max"], 2),
        )
    return {"residence": row}
