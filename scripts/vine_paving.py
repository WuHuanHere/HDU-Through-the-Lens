"""Keep the Wenyi repair inside its own walk, concrete lane and deck.

The service road is separated from w855691224 by an unpaved bed. The
old centre-line envelope is a detached polygon in the street plan. Keep
that reserve until the initial stone and planting layouts have been sampled.
Removing the line *before* the union changes GEOS rounding and the order
of distant islands and joints. No part of the reserve becomes a road.
"""

import shapely as sh
from vine_alley import Verge
from vine_bays import EDGE
from vine_court import strip


def plan(items, centre, width):
    lane = Verge(items)
    site = lane.approach
    lane.aisle = centre.buffer(width / 2, quad_segs=4)
    lane.spacing = width
    lane.aprons = [
        site.transform(site.features.buffer(-0.051)),
        lane.walk.buffer(-0.046),
        site.transform(strip(site)),
        site.transform(
            sh.box(
                site.cx + 0.715,
                site.tip[1] - EDGE - 0.12,
                site.tip[0] + 2.77,
                site.cy + 4.64,
            )
        ),
    ]
    return lane


def remove_reserve(plan, aisle):
    parts = sh.get_parts(plan)
    selected = sh.intersects(parts, aisle)
    assert selected.sum() == 1, "corridor no longer a detached island"
    reserve = parts[selected][0]
    assert reserve.hausdorff_distance(aisle) < 0.014
    # Preserve ring order, precision and coordinates on every other road.
    return sh.MultiPolygon(parts[~selected])


def join_paths(paving, apron):
    """Apply the overlay only to connected islands. Keep remote rings intact."""
    parts = sh.get_parts(paving)
    hit = sh.intersects(parts, apron)
    changed = sh.MultiPolygon(parts[hit]).union(apron)
    result = sh.MultiPolygon([*parts[~hit], *sh.get_parts(changed)])
    assert result.is_valid
    return result


def connect(lane, traffic, asphalt, paving, network, paths, solids, streams):
    from landscape import merge

    lane.candidates = (
        traffic,
        paving,
        [(u, g, lane.spacing if u == "w855691224" else w) for u, g, w in network],
    )
    traffic = remove_reserve(traffic, lane.aisle)
    asphalt = remove_reserve(asphalt, lane.aisle)
    # Reconnect the west footway and original plaza where the reserve
    # previously interrupted them. Keep the rest of the grass bank open.
    restore = paths.intersection(sh.set_precision(lane.aisle, 0.01))
    apron = merge([*lane.aprons, restore])
    apron = apron.difference(solids).difference(asphalt).difference(streams)
    lane.actual = traffic, join_paths(paving, apron)
    return traffic, asphalt, lane.actual[1]


def copings(lane, stone):
    # The service walk has its own coping and ramps. The outer edge of
    # the former gallery reserve no longer needs a kerb of any kind.
    mask = lane.aisle.buffer(0.22).union(lane.walk.buffer(0.141))
    mask = sh.set_precision(mask, 0.001)
    parts = sh.get_parts(stone)
    hit = sh.intersects(parts, mask)
    kept = sh.difference(parts[hit], mask)
    # Keep the winding order of remote parts, including their holes.
    return sh.MultiPolygon(
        [*parts[~hit], *(p for p in sh.get_parts(kept) if p.area > 1e-5)]
    )
