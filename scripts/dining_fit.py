"""Compare both south dining halls in original 3840 pixel space. The tentative
local pose offset is used only for fitting the perspective. The map stays fixed."""

import numpy as np
from detail_fit import crop
from dining import BROW, CENTRE, EAST, EAVE, FACE, HEM, MAIN, SIGN, WEST, XP


def observations(origin, angle, offset):
    rows = []

    def add(label, x, y, z, u, v, use=0):
        c, s = np.cos(angle), np.sin(angle)
        rows.append(
            (
                label,
                [origin[0] + c * x - s * y, origin[1] + s * x + c * y, z],
                (offset[0] + u, offset[1] + v),
                use,
            )
        )

    return rows, add


def red():
    rows, mark = observations((96.74424, 651.49444), 0.006914923, (2880, 760))
    a, b, c, d = XP
    mark("rear stair east face", 13.222, 44.263, 19.287, 261, 70, 1)
    mark("rear stair west face", 1.249, 44.263, 19.287, 126, 68)
    mark("western fascia", 0.121, 4.732, 14.489, 294, 210, 1)
    mark("extraction base", -0.68, 9.553, 7.189, 260, 284)
    mark("extraction outer", -0.75, 22.841, 16.29, 200, 158)
    mark("left parapet west", a, -0.316, BROW, 457, 201, 1)
    mark("left parapet east", b, -0.316, BROW, 579, 201)
    mark("grid start", a + 4.559, -0.487, 14.521, 517, 222)
    mark("grid end", a + 6.992, -0.487, 13.729, 550, 232)
    mark("right parapet west", c, -0.316, BROW, 912, 203, 1)
    mark("left stair head", a - 0.753, -2.956, HEM, 455, 263)
    mark("right stair head", b - 2.329, -2.956, HEM, 559, 263)
    mark("portal foot", 0.618, 0.244, 0.13, 310, 404, 1)
    mark("portal beam", 0.33, 0.217, 4.177, 310, 352)
    mark("portal top", 0.33, 0.217, 10.192, 317, 279)
    mark("eaves east", c, FACE - 0.19, MAIN, 904, 221, 1)
    mark("third floor pier", b + (c - b) / 3, FACE - 0.21, 12.267, 678, 247)
    mark("third floor pier 2", b + (c - b) * 2 / 3, FACE - 0.21, 9.16, 790, 289)
    for j, (x, u) in enumerate(zip(SIGN, [696, 732, 759, 785, 825])):
        mark("plum " + str(j + 1), x, FACE - 0.54, CENTRE, u, 234)
    return rows


def yellow():
    rows, mark = observations((-201.11521, 652.06342), -0.001337838, (0, 678))
    w = 55.77295
    mark("cornice west", -0.31, -0.67, EAVE, 8, 221, 1)
    mark("cornice east", w + 0.41, -0.67, EAVE, 544, 241, 1)
    mark("eaves corner", w - 0.15, 0.061, 14.96, 549, 254)
    mark("near stair", 0.383, 0.521, 19.92, 18, 181, 1)
    mark("far stair", 9.594, 43.024, 20.216, 441, 118, 1)
    mark("first duct", 16.327, -0.474, 16.916, 166, 221)
    mark("second duct", 30.841, -0.474, 16.916, 297, 216)
    mark("last duct", 47.124, -0.355, 16.472, 449, 223)
    mark("end bay", 52.421, -0.157, 12.386, 512, 278)
    mark("side top", w + 0.617, 10.015, 11.621, 611, 265, 1)
    mark("side first", w + 0.773, 10.365, 0.145, 642, 385, 1)
    mark("side second", w + 0.773, 17.487, 0.145, 705, 360)
    mark("side girder", w + 0.778, 10.365, 4.542, 644, 334)
    mark("main sill", w - 0.14, 11.72, 12.429, 636, 244)
    return rows


def solve():
    return dict(
        dining=dict(
            since=32,
            source_id=EAST + " / " + WEST,
            units="m",
            warning="OSM placement retained. Local poses use independent translations. Sign and roof observations are not independent of shape estimates.",
            cameras={
                "PlumStudy": crop(
                    "0203_0014-east",
                    (2880, 688, 960, 540),
                    [4.44, 431.6, 58.093, -0.032, -0.228],
                    red(),
                ),
                "DiningStudy": crop(
                    "0203_0376-west",
                    (0, 580, 1024, 576),
                    [33.35, 434.9, 58.13, -0.235, -0.226],
                    yellow(),
                ),
            },
        )
    )


if __name__ == "__main__":
    for k, p in solve()["dining"]["cameras"].items():
        print(k, p["camera"][0])
        for r in p["observations"]:
            print(r["point"], r["error_px"], np.subtract(r["prediction"], r["uv"]).round(2).tolist())
