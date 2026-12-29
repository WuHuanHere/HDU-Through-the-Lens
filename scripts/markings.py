"""Reconstruct the centre crossings on the graded asphalt. Stripe widths,
count and orientation are approximate. Map geometry sets street axes."""

import shapely as sg
from shapely import Point, box

CROSS = "致远广场 · 南北路口标线"


def paint(kit, network, asphalt):
    streets = {uid: g for uid, g, w in network}
    pins = (("南", "w512993509", Point(2.65, 74.55)), ("北", "w512993510", Point(2.01, 122.69)))
    with kit.mesh(
        "04 · 铺装 | Circulation",
        CROSS,
        basis="金沙东路、致远广场 / estimated markings on OSM axes",
    ) as b:
        samples = []
        for name, uid, probe in pins:
            road = streets[uid]
            p = road.interpolate(road.project(probe))
            assert p.distance(probe) < 0.04
            ground = sg.set_precision(asphalt, 0).intersection(box(p.x - 6, p.y - 6, p.x + 6, p.y + 6))
            for i in range(8):
                x = p.x + (i - 3.5) * 1.08
                z = 0.074
                stripe = box(x - 0.27, p.y - 2.665, x + 0.27, p.y + 2.665)
                laid = stripe.intersection(ground.buffer(-0.012, quad_segs=3))
                assert laid.area > 2.597
                b.solid(laid, z - 0.0008, z + 0.0031, "stripe", bottom=False)
                samples.append([name, round(x, 4), round(p.y, 4)])
        kit.info["axis_stripes"] = samples
