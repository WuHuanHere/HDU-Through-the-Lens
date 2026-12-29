"""Cast iron covers on the upper surface of the asphalt.

These are inferred road details, not an inventory of campus infrastructure.
Only generate where all four corners can be supported on the same road deck.
The separate kit keeps its generic tall inspection model.
"""

from collections import Counter
from math import cos, sin

from mesh import Kit
from shapely import Point, Polygon, set_precision
from shapely.prepared import prep


def casting():
    proxy = Kit()
    with proxy.mesh("MASTER", "Drain") as b:
        b.box(0, 0, -0.015, 0.699, 0.328, 0.0161, "black")
        for s in (-1, 1):
            b.box(0, s * 0.152, -0.012, 0.701, 0.028, 0.016, "grilleIron")
            b.box(s * 0.333, 0, -0.012, 0.035, 0.289, 0.016, "grilleIron")
            for t in (-1, 1):
                b.cyl(s * 0.333, t * 0.115, 0.0028, 0.00235, 0.008, "steel", 8)
        for i in range(15):
            x = (i - 7) * 0.0427
            b.box(x, 0, -0.002, 0.0196, 0.278, 0.0066, "grilleIron")
            b.box(x + 0.009, 0, 0.0038, 0.0021, 0.274, 0.00093, "railgrey")
        b.box(0, 0, -0.006, 0.64, 0.017, 0.009, "grilleIron")
    return proxy


def replace(kit):
    src = casting()
    index = next(i for i, t in enumerate(kit.info["objects"]) if t[:2] == ["MASTER", "Drain"])
    kit.info["objects"][index] = src.info["objects"][0]
    for c in "viof":
        kit.data[c + str(index)] = src.data[c + "0"]
    asphalt, kerb = kit.drain_deck
    ground = prep(set_precision(asphalt, 0))
    edge = prep(kerb)
    limit = prep(asphalt.boundary.buffer(0.842))
    found = []
    instances = []
    summary = Counter()
    for row in kit.info["instances"]:
        layer, key, loc, size, theta, tags = row
        if key != "Drain":
            instances.append(row)
            continue
        x, y, z = loc
        a, b = cos(theta), sin(theta)
        interior = tags.get("xinren") == "inlet"
        if interior:
            y += 0.092 if y < 172.861 else -0.092
        if not interior and not limit.intersects(Point(x, y)):
            summary["junction"] += 1
            continue
        if any((x - u) ** 2 + (y - v) ** 2 < 2.21**2 for u, v in found):
            summary["pair"] += 1
            continue
        # Resolve proximity to a curb or slight non-parallelism along a bend.
        for d in (0, 0.07, -0.07, 0.14, -0.14, 0.23, -0.23):
            cx, cy = x - b * d, y + a * d
            area = Polygon(
                [
                    (cx + a * u - b * v, cy + b * u + a * v)
                    for u, v in ((-0.361, -0.175), (0.361, -0.175), (0.361, 0.175), (-0.361, 0.175))
                ]
            )
            if ground.covers(area) and not edge.intersects(area):
                tags = dict(tags, casting="Inset", height_mm=4.73)
                instances.append([layer, key, (cx, cy, 0.074), size, theta, tags])
                found.append((cx, cy))
                summary["shifted" if d else "on_axis"] += 1
                break
        else:
            summary["no_support"] += 1
    kit.info["instances"] = instances
    kit.info["inlets"] = dict(summary)
    print("INLETS", len(found), summary, flush=True)
