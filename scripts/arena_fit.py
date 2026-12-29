"""Two east entrance views, normalized focal lengths. The local axes come from two OSM features."""

from math import atan2, cos, pi, sin

import numpy as np
from scipy.optimize import least_squares
from site_data import read


def frame():
    features = {f.uid: f for f in read() if f.uid in ("r7465404", "w578346160", "w578346159")}
    gym = features["r7465404"]
    x, y = gym.xy
    endpoints = features["w578346160"].g.coords
    a = max(endpoints, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
    bearing = atan2(a[1] - y, a[0] - x)
    return x, y, bearing


def place(local, datum):
    cx, cy, a = datum
    x, y, z = local
    return (cx + x * cos(a) - y * sin(a), cy + x * sin(a) + y * cos(a), z)


def polar(r, a, z):
    return r * cos(a), r * sin(a), z


# R is the roof, the interior line of the external colonnade is at rc.
# The two views share the same complete entrance, including guardrail widths.
fields = "R rc canopy fascia soffit deck run base wbottom wtop c1 c2 radius_spire zspire a1 a2 a3 apex head belt".split()
prior = np.array(
    [
        53.0,
        45.7,
        18.75,
        2.05,
        13.1,
        4.2,
        10.8,
        66.5,
        19.2,
        14.0,
        0.294,
        0.499,
        48.9,
        30.8,
        0.308,
        0.507,
        1.02,
        23.7,
        7.53,
        8.54,
    ]
)
sigma = np.array(
    [
        1.9,
        3.0,
        2.2,
        0.41,
        1.65,
        0.61,
        2.3,
        4.2,
        3.4,
        2.3,
        0.044,
        0.055,
        2.4,
        3.0,
        0.043,
        0.053,
        0.17,
        3.0,
        1.0,
        1.05,
    ]
)


def controls(dims, pose, datum, old):
    (
        R,
        rc,
        canopy,
        fascia,
        soffit,
        deck,
        run,
        base,
        wbottom,
        wtop,
        c1,
        c2,
        rsp,
        sp,
        a1,
        a2,
        a3,
        apex,
        head,
        belt,
    ) = dims
    top = base - run
    pts = []

    def add(name, xyz, new, historical, fit=True):
        uv = historical if old else new
        if uv is not None:
            pts.append((name, place(xyz, datum), uv, fit))

    # silhouette of a horizontal circular rim. Omit the tree-obscured left side in 2026.
    cx, cy, angle = datum
    tangent = np.arccos(R / np.hypot(pose[0] - cx, pose[1] - cy))
    azimuth = atan2(pose[1] - cy, pose[0] - cx) - angle
    for s in [-1, 1]:
        sign = "north" if s > 0 else "south"

        def pair(name, xyz, new, historical, fit=True):
            add(sign + " " + name, xyz, new[(s + 1) // 2], historical[(s + 1) // 2], fit)

        pair(
            "rim",
            polar(R, azimuth + s * tangent, canopy - fascia * 0.4),
            [None, (917, 348)],
            [(154, 376), (630, 376)],
        )
        pair("stair foot", (base, s * wbottom, 0.1), [(101, 536), (881, 538)], [(148, 489), (640, 490)])
        pair("stair landing", (top, s * wtop, deck), [(310, 446), (664, 446)], [(268, 433), (517, 433)])
        pair(
            "guardrail foot",
            (base, s * wbottom * 0.581, 0.12),
            [(264, 535), (717, 537)],
            [(246, 491), (539, 491)],
            False,
        )
        pair(
            "inner upper",
            polar(rc + 1.44, s * c1, soffit),
            [(322, 345), (653, 346)],
            [(296, 372), (487, 372)],
        )
        pair(
            "inner base",
            polar(rc + 1.44, s * c1, deck),
            [(328, 446), (646, 446)],
            [(298, 433), (485, 433)],
            False,
        )
        pair(
            "outer upper",
            polar(rc + 1.44, s * c2, soffit),
            [(230, 354), (742, 354)],
            [(245, 378), (538, 378)],
        )
        pair("spire 1", polar(rsp, s * a1, sp), [(297, 133), (679, 133)], [(291, 257), (493, 257)])
        pair("spire 2", polar(rsp, s * a2, sp), [(195, 154), (782, 154)], [(238, 269), (545, 269)])
        pair("spire 3", polar(rsp, s * a3, sp), [(76, 244), (901, 244)], [(172, 317), (611, 317)])
        pair(
            "spire 1 root",
            polar(rsp - 4.3, s * a1, canopy + 0.71),
            [(319, 274), (656, 274)],
            [(296, 333), (486, 333)],
            False,
        )
        pair(
            "round pier",
            (rc - 0.35, 4.44 * s, deck + 0.11),
            [(435, 446), (540, 446)],
            [(361, 432), (423, 432)],
            False,
        )
    add("rim top", (R, 0, canopy), (488, 266), (392, 326))
    add("rim lower", (R, 0, canopy - fascia), (488, 297), (392, 344))
    add("lower roof", (rc, 0, soffit), (488, 347), (392, 373), False)
    add("pyramid", (40.3, 0, apex), (488, 233), (392, 296))
    add("header", (rc, 0, head), (487, 410), (392, 411))
    add("belt", (rc, 0, belt), (487, 400), (392, 405))
    add("landing centre", (top, 0, deck), (487, 446), (392, 433), False)
    add("name", (rc, 0, soffit * 0.66 + belt * 0.34), (488, 369), (392, 386), False)
    return pts


def solve():
    from registration import describe, project

    datum = frame()
    scales = ((960, 720), (800, 540))
    init = []
    bounds = []
    for old in [False, True]:
        x, y, z = place((101 if old else 108, 0, 1.55), datum)
        yaw = -pi / 2 - datum[2]
        init.extend([x, y, z, yaw, 0.431 if old else 0.190, 16.1 if old else 28.0, 0])
        bounds.append(
            (
                [x - 30, y - 10, 0.61, yaw - 0.18, 0, 11.2 if old else 20, -0.1],
                [x + 28, y + 10, 2.6, yaw + 0.18, 0.89, 25.2 if old else 35, 0.1],
            )
        )

    def residual(all):
        dims = all[14:]
        (
            R,
            rc,
            canopy,
            fascia,
            soffit,
            deck,
            run,
            base,
            wbottom,
            wtop,
            c1,
            c2,
            rsp,
            sp,
            a1,
            a2,
            a3,
            apex,
            head,
            belt,
        ) = dims
        rows = [
            *((dims - prior) / sigma * 2.1),
            (base - run - 51.5) * 1.56,
            (rc + 7 - R) * 1.33,
            (deck - 0.1 - 36 * 0.13) * 6.2,
            (belt - head - 1) * 6,
            (head - deck - 3.25) * 4.1,
            (canopy - fascia - soffit - 3.3) * 2.9,
        ]
        for ix, size in enumerate(scales):
            pose = all[ix * 7 : ix * 7 + 7]
            _, xyz, uv, _ = zip(*(x for x in controls(dims, pose, datum, ix) if x[-1]))
            rows.extend(((project(xyz, pose, size) - uv) * (0.94 if ix else 1.0)).flatten())
            rows.extend(
                [
                    (pose[2] - 1.55) * 6,
                    (pose[5] - (16.16 if ix else 28.085)) * (5.7 if ix else 2.2),
                    pose[6] * 78,
                ]
            )
        return np.array(rows)

    fit = least_squares(
        residual,
        np.r_[init, prior],
        bounds=[np.r_[bounds[0][i], bounds[1][i], prior + (2 * i - 1) * 2.7 * sigma] for i in [0, 1]],
        loss="soft_l1",
        f_scale=3,
        x_scale="jac",
        max_nfev=120,
    )
    shape = np.round(fit.x[14:], 5)
    params = dict(zip(fields, map(float, shape)))
    print("ARENA", dict(zip(fields, np.round(shape, 3).tolist())))
    cams = {}
    for ix, size in enumerate(scales):
        pose = fit.x[ix * 7 : ix * 7 + 7]
        report = describe(controls(shape, pose, datum, ix), pose, size, "HDU 07" if ix else "arena26")
        print(
            "old" if ix else "new",
            np.round(pose, 4),
            "fit",
            round(report["fit_median"], 2),
            "review",
            round(report["review_median"], 2),
            round(report["review_max"], 2),
        )
        cams["Arena07" if ix else "Arena26"] = report
    return dict(
        source_id="r7465404 + w578346160",
        since=13,
        units="m, radians",
        datum=datum,
        params=params,
        cameras=cams,
        warning="Two frontal views. Shared shape fit with architectural priors, EXIF used as approximate focal length and scale constrained by mapped rim. No recovery of hidden or interior details.",
    )


if __name__ == "__main__":
    for name, view in solve()["cameras"].items():
        print(
            name,
            [
                (r["point"], r["uv"], r["prediction"])
                for r in view["observations"]
                if r["error_px"] > 4.5
            ],
        )
