import math
from math import cos, pi, sin, tau

import numpy as np
import shapely
from botany import Garden, masters
from landmarks import gate
from mesh import polygons, rings, segments
from shapely.geometry import LineString, Point, Polygon, box
from sport import SPORT, pitch, track
from street import props

BASE = "01 · 基面 | Ground"
WATER = "03 · 水系 | Water"
ROAD = "04 · 铺装 | Circulation"


def clean(g):
    if not g.is_valid:
        g = shapely.make_valid(g)
    return shapely.set_precision(g, 0.01)


def merge(seq):
    return clean(shapely.union_all([clean(p) for p in seq], grid_size=0.01))


def core():
    # Photo 6 and 14: round bed, two fans, central grass parterre.
    garden = Point(2.5, 48).buffer(15.5, quad_segs=40)
    fans = []
    for s in [-1, 1]:
        fans.append(
            Polygon([(2.6 + s * x, y) for x, y in [(8, 82), (54, 91), (42, 103), (23, 113), (8, 116)]])
        )
    return [garden, *fans]


def infrastructure(kit, items, buildings):
    bounds = box(-1010, -514, 2400, 1500)
    solids = merge([f.g for f, t in buildings if kit.info.get("edition", 0) < 29 or t["storeys"] > 0])
    if kit.info.get("edition", 0) >= 44:
        from xinren_plan import cut as lobby

        solids = clean(lobby(solids))
    if kit.info.get("edition", 0) >= 50:
        import xinyi_plan as second

        solids = clean(second.cut(solids))
        kit.xinyi = {}
    if kit.info.get("edition", 0) >= 52:
        import xinli_plan as third

        kit.xinli = {}
        solids = clean(solids.difference(third.LOW_PASS))
    if kit.info.get("edition", 0) >= 55:
        import xinzhi_plan as fourth

        kit.xinzhi = {}
        solids = clean(fourth.ground(solids))
    if kit.info.get("edition", 0) >= 58:
        import xincheng_plan as sixth

        kit.xincheng = {}
        solids = clean(sixth.ground(solids))
    if kit.info.get("edition", 0) >= 61:
        import east_plan as eastern

        kit.eastern = True
        solids = clean(eastern.ground(solids))
    water = merge(
        [
            f.g.intersection(bounds)
            for f in items
            if f.g.area > 5
            and (f["natural"] == "water" or f["water"] in ["pond", "lake", "basin", "river", "canal"])
        ]
    ).difference(solids)
    if kit.info.get("edition", 0) >= 29:
        from district import District

        kit.district = District(items)
        kit.outwater = water.union(kit.district.wet)
    land = box(-4700, -4300, 5700, 5550).difference(getattr(kit, "outwater", water))
    hill = None
    if kit.info.get("edition", 0) >= 17:
        from orchid import Hill

        hill = kit.hill = Hill(items)
        land = land.difference(hill.region)
    sector = kit.info.get("edition", 0) >= 36
    if sector:
        from student_lawn import cut as bowl
        from student_lawn import plaza as may

        land = shapely.set_precision(land, 0).difference(bowl())
    first = kit.info.get("edition", 0) >= 45
    if first:
        from xinren_drive import opening, trench

        land = land.difference(trench())
        solids = solids.difference(opening())
    with kit.mesh(BASE, "地表 · Relative datum 0", basis="planar, no local DTM") as b:
        b.plane(land, 0, "grass")
        b.box(0, 450, -3.8, 9700, 9480, 2.1, "soil")
    if kit.info.get("edition", 0) >= 48:
        from reflecting_garden import Garden as Basins

        kit.rill = Basins(items)
    studies = kit.info.get("edition", 0) >= 22
    with kit.mesh(WATER, "月雅湖 · 水池及河渠", basis="OSM banks / illustrative relative depth") as b:
        for q in polygons(getattr(kit, "outwater", water)):
            # The central teaching courts are shallow ornamental pools. The lake remains independent.
            pool = studies and box(-26, 160, 29, 283).union(box(-29, 287, 34, 351)).covers(q)
            if (
                hasattr(kit, "rill")
                and q.contains(Point(26, 200))
                and kit.rill.water.symmetric_difference(q).area < 1.2
            ):
                continue
            b.solid(q, -1.68, -0.326, "pond" if pool else "lake")
            bank = q.boundary.buffer(0.22, quad_segs=2).simplify(0.054)
            b.solid(bank, -0.74, 0.096, "stone2", "granite")
    with kit.mesh(WATER, "临水链栏 · 局部推断", reference="4") as b:
        lake = next(f.g for f in items if f.name == "月雅湖" and f.g.area > 10)
        rim = max(polygons(lake), key=lambda p: p.area).exterior
        last = None
        for d in np.arange(0.41, rim.length, 2.82):
            p = rim.interpolate(d)
            if p.y < 18 or p.y > 60:
                last = None
                continue
            b.cyl(p.x, p.y, 0.087, 0.745, 0.071, "bronze", 8)
            b.cyl(p.x, p.y, 0.828, 0.04, 0.081, "silver", 10)
            if last != None:
                b.wire(
                    [
                        (
                            last.x + (p.x - last.x) * t,
                            last.y + (p.y - last.y) * t,
                            0.706 - 0.235 * sin(pi * t),
                        )
                        for t in np.linspace(0, 1, 11)
                    ],
                    0.011,
                    "steel",
                    4,
                )
            last = p
    widths = {
        "primary": 11.5,
        "secondary": 9,
        "tertiary": 8,
        "footway": 2.18,
        "path": 1.92,
        "cycleway": 3,
        "pedestrian": 4.1,
        "service": 4.9,
        "steps": 3.6,
        "residential": 6.1,
        "track": 3.6,
        "unclassified": 7.2,
    }
    network = []
    vehicle = []
    walk = []
    plazas = []
    bridges = []
    paint = []
    for f in items:
        cls = f["highway"]
        g = f.g.intersection(bounds)
        if not cls or g.is_empty or f["tunnel"] == "yes" or cls in ("proposed", "construction"):
            continue
        if g.geom_type in ("Polygon", "MultiPolygon") and f["area"] == "yes":
            plazas.append(g)
            continue
        if g.geom_type != "LineString" or g.length < 0.8 or f["area"] == "yes":
            continue
        if hasattr(kit, "xinyi") and f.uid in (second.FOOT, second.DRIVE):
            previous = g
            g = second.line(g) if f.uid == second.FOOT else second.driveway(g)
            assert all(previous.distance(g.interpolate(t, normalized=True)) < 0.001 for t in (0.0, 1.0))
            kit.xinyi[f.uid] = dict(
                source=list(previous.coords),
                model=list(g.coords),
                difference_m=round(g.hausdorff_distance(previous), 3),
            )
        if hasattr(kit, "xinli") and f.uid in (third.WALK, third.LANE, third.AXIS):
            previous = g
            if f.uid == third.WALK:
                g = third.path(g)
            if f.uid == third.AXIS:
                g = third.axis(g)
            assert all(previous.distance(g.interpolate(t, normalized=True)) < 0.001 for t in (0.0, 1.0))
            kit.xinli[f.uid] = dict(
                source=list(previous.coords),
                model=list(g.coords),
                difference_m=round(g.hausdorff_distance(previous), 3),
            )
        if hasattr(kit, "xinzhi") and f.uid in fourth.TRACES:
            old = g
            g = fourth.trace(f.uid, g)
            assert all(old.distance(g.interpolate(t, normalized=True)) < 0.001 for t in (0.0, 1.0))
            kit.xinzhi[f.uid] = dict(
                source=list(old.coords),
                model=list(g.coords),
                difference_m=round(g.hausdorff_distance(old), 3),
            )
        if hasattr(kit, "xincheng") and f.uid in sixth.ROADS:
            old = g
            g = sixth.line(f.uid, g)
            assert all(old.distance(g.interpolate(t, normalized=True)) < 0.001 for t in (0.0, 1.0))
            kit.xincheng[f.uid] = dict(
                source=list(old.coords),
                model=list(g.coords),
                difference_m=round(g.hausdorff_distance(old), 3),
            )
        width = widths.get(cls, 5.5)
        if f.uid == "w331502341":
            band = Polygon([(-12, -57), (17, -55), (18, -31), (-12, -31)])
            vehicle.append(band)
        try:
            width = min(18, max(1.2, float(f["width"])))
        except ValueError:
            pass
        if kit.info.get("edition", 0) >= 73 and f.uid == "w855691224":
            # A pedestrian pergola, not the default 5.5 m motor road.
            # Keep the mapped axis available but build the slab, stairs and
            # planks only once. Join the apron to its mapped eastern plaza.
            from vine_bays import EDGE
            from vine_paving import plan

            assert cls == "corridor"
            kit.wenyi = plan(items, g, width)
            network.append((f.uid, g, 2 * EDGE))
            # Detached planning envelope. Removed before all physical work.
            vehicle.append(kit.wenyi.aisle)
            continue
        network.append((f.uid, g, width))
        band = g.buffer(width / 2, quad_segs=4)
        if cls in ("footway", "path", "steps", "cycleway", "pedestrian"):
            walk.append(band)
        else:
            vehicle.append(band)
        if width >= 7 and (cls in ("secondary", "primary", "tertiary") or "金沙" in f.name):
            paint.append((g, width))
        if f["bridge"] in ["yes", "viaduct"] or (
            g.intersects(water) and band.intersection(water).area > 1.2
        ):
            bridges.append(band.intersection(water.buffer(0.47)))
    if kit.info.get("edition", 0) >= 40:
        from jinsha import Avenue

        kit.jinsha = Avenue(network)
        plazas.append(kit.jinsha.paths)
        vehicle.append(kit.jinsha.road)
    if kit.info.get("edition", 0) >= 30:
        from xinyuan import apron

        plazas.append(apron(kit.info["edition"] >= 32))
    if kit.info.get("edition", 0) >= 32:
        from dining import aprons

        plazas.extend(aprons(buildings))
        if kit.info["edition"] >= 33:
            # Open up the break from the east hall to the service lane, including
            # the recessed doors. Keep two planted verge segments between entries.
            plazas.extend(
                [
                    box(121.46, 637.571, 134.61, 648.316),
                    box(98.131, 637.584, 104.639, 648.535),
                    box(149.05, 637.855, 153.784, 648.348),
                ]
            )
    if kit.info.get("edition", 0) >= 34:
        from xinda import court

        plazas.append(court())
    if sector:
        plazas.append(may())
    beds = core()
    plazas.extend(
        [
            box(-22, -36, 28, 42),
            Point(2, 57).buffer(40),
            box(-21, 18, 18, 82),
            box(-25, 113, 29, 158),
            box(-31, 284, 36, 356),
            box(-20, 486, 26, 531),
            box(-272, 487, -218, 575),
        ]
    )
    plazas.extend(
        [f.g.buffer(2.8, quad_segs=2) for f, t in buildings if t["building_type"] != "context"]
    )
    for s in [-1, 1]:
        plazas.append(
            Polygon([(2, 62), (2 + s * 35, 50), (2 + s * 66, 91), (2 + s * 29, 126), (2, 133)])
        )
    if hasattr(kit, "rill"):
        # The rill decks span the full water width, including the bearing at
        # either end. Do not run a generic road through their soffits.
        kit.rill.pavement(plazas)
        bridges = [
            g.difference(kit.rill.water.buffer(0.51)) if g.intersects(kit.rill.water) else g
            for g in bridges
        ]
    if hasattr(kit, "xinyi"):
        second.courtyards(vehicle, plazas, network)
        if kit.info["edition"] >= 51:
            from xinyi_court import PAVERS

            plazas.append(PAVERS)
            if kit.info["edition"] >= 52:
                from xinyi_court import EXTEND

                plazas.append(EXTEND)
        kit.info["xinyi"] = kit.xinyi
    if hasattr(kit, "xinli"):
        third.courtyards(plazas)
        kit.info["xinli"] = kit.xinli
    if hasattr(kit, "xinzhi"):
        fourth.plazas(plazas)
        kit.info["xinzhi"] = dict(
            paths=kit.xinzhi,
            stairs=[
                [[fourth.section(j, t) for t in (u, v)] + [h] for u, v, h in fourth.flights()]
                for j in range(2)
            ],
            top=fourth.DECK,
        )
    if hasattr(kit, "eastern"):
        eastern.plaza(plazas)
        kit.info["eastern"] = eastern.generate_paths(network)
    if hasattr(kit, "xincheng"):
        sixth.plazas(plazas)
        kit.info["xincheng"] = dict(
            paths=kit.xincheng,
            steps=[
                [
                    [list(sixth.contour(d, (a + c) / 2, t)) for t in (0.093, 0.52, 0.836)] + [z]
                    for a, c, z in sixth.step_rows(d)
                ]
                for d in (-1, 1)
            ],
            deck=sixth.LEVELS[1],
            portal=[sixth.WALL, sixth.RIM, sixth.CY],
        )
    streams = water.difference(merge(bridges))
    if kit.info.get("edition", 0) >= 44:
        from xinren_plan import circulation as approach

        approach(vehicle, plazas, network)
    if first:
        from xinren_garden import approach

        approach(plazas, vehicle)
    asphalt = merge(vehicle).difference(solids).difference(streams).difference(box(-22, -36, 28, 24))
    if kit.info.get("edition", 0) >= 31:
        # Joined carriageways may leave small triangular holes narrower
        # than the two curbs. Seal just those residuals at grade if clear.
        gaps = []
        for area in polygons(asphalt):
            for ring in area.interiors:
                island = Polygon(ring)
                if island.area >= 1 or island.length == 0 or 2 * island.area / island.length >= 0.104:
                    continue
                if island.intersects(water) or island.intersects(solids):
                    continue
                gaps.append(island)
        if gaps:
            print("INFILL", len(gaps), sum(g.area for g in gaps), flush=True)
            asphalt = merge([asphalt, *gaps])
    plazas = merge(plazas).difference(merge(beds)).difference(solids)
    # The library and arena photographs show continuous stone beneath both service approaches.
    # Keep the full vehicle corridor reserved even where its wearing course changes.
    if first:
        asphalt = shapely.set_precision(asphalt, 0).difference(trench())
    traffic = asphalt
    courts = None
    if kit.info.get("edition", 0) >= 13:
        courts = merge([box(-26, 494, 32, 520), box(-272, 507, -200, 547)])
        if kit.info.get("edition", 0) >= 24:
            courts = courts.union(box(-19.4, 512.0, 25.4, 530.29))
            # In the original OSM outline part of the steps was included.
            # Keep circulation below the actual free-standing steps.
            solids = solids.difference(box(-19.4, 512.0, 25.4, 524.4))
        if studies:
            # Local 0025 & 0197 show slabs continuously around the water. Preserve route lines.
            courts = courts.union(box(-39.7, 280.235, 41.824, 359.266))
        if sector:
            # A shared paved street at the entrance. The centreline stays
            # in network and in traffic even where the top material changes.
            sector_area = may()
            if hasattr(kit, "jinsha"):
                sector_area = sector_area.difference(kit.jinsha.axis.buffer(3.6))
            courts = courts.union(sector_area)
        if hasattr(kit, "rill"):
            courts = courts.union(kit.rill.edge)
        asphalt = asphalt.difference(courts)
        plazas = plazas.union(courts)
    if kit.info.get("edition", 0) >= 67:
        from reading_grove import fan

        # Keep the fan on the existing paved route, south of the library apron.
        plaza_fan = fan(items)
        plazas = plazas.union(plaza_fan)
        courts = courts.union(plaza_fan)
    paths = merge(walk + [plazas])
    footprints = solids
    if kit.info.get("edition", 0) >= 74:
        from library_porch import stair_approach

        footprints = solids.difference(stair_approach())
    paving = paths.difference(footprints).difference(asphalt).difference(streams)
    if sector:
        paving = shapely.set_precision(paving, 0).difference(bowl())
    if first:
        paving = shapely.set_precision(paving, 0).difference(trench())
    if kit.info.get("edition", 0) >= 64:
        from athletics import aprons

        paving = shapely.set_precision(paving, 0).difference(aprons(items))
    islands, paths_plan = asphalt, paving
    if hasattr(kit, "wenyi"):
        from vine_paving import connect

        traffic, asphalt, paving = connect(
            kit.wenyi, traffic, asphalt, paving, network, paths, solids, streams
        )
    if hill:
        hill.ground(kit, water, asphalt, paving, solids)
    if kit.info.get("edition", 0) >= 43:
        from wearing_course import bake

        bake(kit, network, asphalt, paving)
    with kit.mesh(ROAD, "道路 · 中心线扩宽", basis="OSM lines / inferred section") as b:
        if hasattr(kit, "wenyi"):
            from vine_alley import ROAD as CONCRETE

            # Keep a single physical deck and its registered drain elevations.
            cast = asphalt.intersection(kit.wenyi.cement)
            lane = asphalt.difference(kit.wenyi.cement)
            assert 325 < cast.area < 350
            assert abs(lane.area + cast.area - asphalt.area) < 0.005
            b.solid(lane, -0.035, 0.074, "road", bottom=False)
            b.solid(cast, -0.035, 0.074, CONCRETE, bottom=False)
        else:
            b.solid(asphalt, -0.035, 0.074, "road", bottom=False)
        source_paving = paving
        if kit.info.get("edition", 0) >= 31:
            from xinyuan import forecourt

            paving = forecourt(kit, paving)
        if kit.info.get("edition", 0) >= 34:
            from xinda import paving as xinda_paving

            paving = xinda_paving(kit, paving)
        if sector:
            from student_lawn import paving as apron54

            paving = apron54(kit, paving)
        if courts is not None:
            b.solid(paving.intersection(courts), -0.03, 0.099, "forestone", bottom=False)
            b.solid(
                paving.difference(courts).difference(hill.region)
                if hill
                else paving.difference(courts),
                -0.03,
                0.099,
                "path",
                bottom=False,
            )
        else:
            b.solid(paving, -0.03, 0.099, "path", bottom=False)
        paving = source_paving
        fine = kit.info.get("edition", 0) >= 31
        if fine:
            # The legacy grid on the polygon causes narrow-buffer holes to fill
            # during roundoff near the outer diamond ramps. Set the precision
            # model to floating BEFORE offsetting the line, on a local copy.
            edge = shapely.set_precision(islands, 0).boundary
            curb = edge.buffer(0.104, quad_segs=2)
            assert curb.area < edge.length * 0.209
            curb = curb.difference(shapely.set_precision(paths_plan, 0).buffer(0.08))
        else:
            curb = asphalt.boundary.buffer(0.104, quad_segs=2).difference(paving.buffer(0.08))
        if kit.info.get("edition", 0) >= 26:
            from xuelin import STREET, source

            ribbon = source(next(g for uid, g, _ in network if uid == STREET))
            curb = curb.difference(ribbon.buffer(14.13, cap_style="flat"))
        if hasattr(kit, "jinsha"):
            curb = curb.difference(kit.jinsha.island.buffer(0.406))
            if kit.info.get("edition", 0) >= 41:
                # No kerb between two road wearing courses at the same junction.
                from jinsha import OUTER

                approach = kit.jinsha.refs[OUTER]
                curb = curb.difference(
                    approach.buffer(3.483).intersection(kit.jinsha.axis.buffer(6.22))
                )
        if kit.info.get("edition", 0) >= 44:
            from xinren_plan import no_kerb

            curb = curb.difference(no_kerb())
            if kit.info.get("edition", 0) >= 45:
                from xinren_garden import blocked_edges

                curb = curb.difference(blocked_edges())
        if kit.info.get("edition", 0) >= 49:
            # Extend dropped kerbs along the footpath through the junction.
            curb = curb.difference(kit.rill.paths.buffer(1.558, quad_segs=3))
        if hasattr(kit, "xinyi"):
            curb = curb.difference(second.no_kerb())
            if kit.info["edition"] >= 51:
                curb = curb.difference(second.CARPET)
        if hasattr(kit, "xinli"):
            # Flush joints at the three approaches.
            curb = curb.difference(box(31, 244, 47, 301)).difference(box(53, 267, 77, 276))
        if kit.info.get("edition", 0) >= 54:
            crossing = next(g for key, g, w in network if key == "w485914049")
            curb = curb.difference(crossing.buffer(1.596, quad_segs=4))
        if hasattr(kit, "xinzhi"):
            crossing = next(g for key, g, w in network if key == fourth.WEST_PATH)
            curb = curb.difference(crossing.buffer(1.596, quad_segs=4))
        if hasattr(kit, "xincheng"):
            curb = curb.difference(sixth.NOSE.buffer(4.624)).difference(sixth.STEPS.buffer(1.581))
            if kit.info.get("edition", 0) >= 59:
                curb = curb.difference(sixth.THROUGH.buffer(2.127))
                for span in sixth.BRIDGES:
                    curb = curb.difference(span.buffer(0.734))
                curb = curb.difference(box(-207.19, 441.112, -196.712, 445.27))
        if hasattr(kit, "eastern"):
            curb = curb.difference(eastern.exclusion()).difference(eastern.STEPS.buffer(2.174))
            if kit.info["edition"] >= 62:
                for code, line, width in network:
                    if code in ("w331501389", "w331501390"):
                        curb = curb.difference(line.buffer(1.168))
        if fine:
            small = shapely.set_precision(curb, 0.001).simplify(0.019)
            assert abs(small.area / curb.area - 1) < 0.016
            planned = small
            if hasattr(kit, "wenyi"):
                from vine_paving import copings

                small = copings(kit.wenyi, planned)
            if kit.info.get("edition", 0) >= 47:
                kit.drain_deck = asphalt, small
            b.solid(small, -0.08, 0.186, "kerb" if kit.info["edition"] >= 64 else "cap")
            if kit.info.get("edition", 0) >= 64:
                from soft_edge import joints

                joints(b, islands, planned, next(f.g for f in items if f.uid == "r9347156"), small)
        else:
            b.solid(clean(curb).simplify(0.065), -0.08, 0.186, "cap")
        if bridges:
            b.solid(merge(bridges), -0.13, 0.049, "stone2")
    with kit.mesh(ROAD, "校门车道与中央铺装", reference="2,6") as b:
        b.box(3, -7, 0.08, 15, 57, 0.055, "pale")
        for j in range(31):
            b.box(3, -34.5 + 1.8 * j, 0.135, 15, 0.014, 0.002, "grout")
        for j in range(9):
            b.box(-3.8 + 1.7 * j, -7, 0.135, 0.013, 57, 0.002, "grout")
        for s in (-1, 1):
            b.box(3 + s * 11.43, -7, 0.11, 7.1, 57, 0.029, "road")
            for x in [7.99, 14.81]:
                b.box(3 + s * x, -7, 0.138, 0.115, 56.7, 0.008, "stripe")
            for j in range(7):
                b.box(3 + s * 11.4, -19 + j * 5, 0.138, 0.091, 2.45, 0.007, "stripe")
            for x in [7.76, 15.05]:
                b.box(3 + s * x, -7, 0.02, 0.237, 56.71, 0.187, "cap")
        for g, w in paint:
            for d in np.arange(1.1, g.length - 2.5, 6.14):
                a = g.interpolate(d)
                c = g.interpolate(d + 2.74)
                if kit.info.get("edition", 0) >= 26 and -260 < a.x < 292 and 604 < a.y < 634:
                    continue
                if hasattr(kit, "jinsha") and 161 < a.x < 198 and 375 < a.y < 526:
                    continue
                b.beam(a.coords[0], c.coords[0], 0.075, 0.119, 0.006, "stripe")
        if kit.info.get("edition", 0) >= 33:
            from markings import paint as crossing_paint

            crossing_paint(kit, network, asphalt)
        for k in range(0 if kit.info.get("edition", 0) >= 33 else 8):
            for y in (76, 124, 284.5, 355.8) if courts is not None else (76, 124, 284.5, 355.8, 510):
                if not studies or y < 278:
                    b.box(-1.5 + k * 1.08, y, 0.101, 0.54, 5.33, 0.006, "stripe")
    return solids, water, traffic, paving, network, beds


def landscape_axis(kit, beds, garden):
    if kit.info.get("edition", 0) >= 20:
        from parterre import landscape

        return landscape(kit, beds, garden)
    r = garden.r
    with kit.mesh("48 · 花坛 | Beds", "南门花坛 · 分色灌木带", reference="2,3,6,14") as b:
        for p in beds:
            b.solid(p, 0.002, 0.286, "granite", "turf")
        for sign in [-1, 1]:
            for k in range(4):
                a = Point(2.6 + sign * (10 + 9 * k), 114 - 6 * k)
                c = Point(2.6 + sign * (11 + 12 * k), 85 + 2.26 * k)
                strip = (
                    LineString([a, c])
                    .buffer(1.35)
                    .intersection(beds[1 if sign < 0 else 2].buffer(-0.31))
                )
                b.solid(strip, 0.29, 0.81, "wine" if k % 2 == 0 else "spring")
                for j in range(22):
                    pos = LineString([a, c]).interpolate(j / 21, normalized=True)
                    if strip.contains(pos):
                        garden.bush(pos.x, pos.y, 0.79, "Photinia" if k % 2 == 0 else "Laurel", 0.32)
            for y in [167, 192, 227, 254]:
                for j in range(18):
                    garden.bush(
                        3 + sign * (3.2 + 9.7 * j / 18),
                        y + 0.42 * j,
                        1.06,
                        "Photinia" if j % 5 else "Laurel",
                    )
            for y in range(165, 270, 7):
                garden.bush(3 + 15 * sign, y, 1.59)
            for y in range(78, 119, 4):
                garden.bush(3 + 5 * sign, y, 1.21)
        for k in range(31):
            a = k * tau / 31
            dist = r.uniform(7, 12.4)
            garden.bush(
                2 + dist * cos(a),
                48 + dist * sin(a),
                r.uniform(0.98, 2.44),
                "Photinia" if k % 5 == 0 else "Laurel",
                0.28,
            )
        b.box(2.4, 48, 0.29, 10, 3.4, 1.28, "stone2")
        b.box(2.4, 48, 1.57, 10.42, 3.62, 0.19, "cap")
        b.box(2.4, 48, 1.76, 8, 2.17, 0.25, "wine")


def games(kit, items):
    if kit.info.get("edition", 0) >= 62:
        from athletics import games as sport_grounds

        return sport_grounds(kit, items)
    from site_data import Feature

    areas = []
    with kit.mesh(SPORT, "田径 · 跑道与照明") as b:
        for f in items:
            if f.uid not in ["r7814516", "r7814546"]:
                continue
            a, c, d, e = f.g.bounds
            areas.append(track(b, (a + d) * 0.5, (c + e) * 0.5, d - a, e - c))
    with kit.mesh(
        SPORT, "球场 · 场线与篮架", basis="OSM facility footprint, estimated subdivisions"
    ) as b:
        for f in items:
            if f["leisure"] != "pitch" or f.g.area < 20:
                continue
            x, y = f.xy
            if not (-415 < x < 465 and 0 < y < 904):
                continue
            g = f.g
            areas.append(g)
            if f["sport"] == "soccer":
                pitch(b, f)
                continue
            a, c, d, e = g.bounds
            cols = max(1, round((d - a) / 18))
            rows = max(1, round((e - c) / 32))
            for i in range(cols):
                for j in range(rows):
                    cell = box(
                        a + (d - a) * i / cols + 0.35,
                        c + (e - c) * j / rows + 0.35,
                        a + (d - a) * (i + 1) / cols - 0.35,
                        c + (e - c) * (j + 1) / rows - 0.35,
                    )
                    if g.contains(cell.centroid):
                        pitch(b, Feature(f.uid, cell, f.tags))
            if f.name == "风雨球场":
                for i in range(11):
                    yy = c + (e - c) * i / 10
                    for xx in (a + 1, d - 1):
                        b.cyl(xx, yy, 0, 9, 0.226, "silver")
                    for k in range(16):

                        def pt(j, y0):
                            return (a + (d - a) * j / 16, y0, 9.1 + 6.54 * sin(pi * j / 16))

                        b.rod(pt(k, yy), pt(k + 1, yy), 0.145, "silver")
                        if i:
                            b.poly(
                                [
                                    pt(k, yy - ((e - c) / 10)),
                                    pt(k + 1, yy - ((e - c) / 10)),
                                    pt(k + 1, yy),
                                    pt(k, yy),
                                ],
                                "white",
                            )
            for ring in rings(g):
                for p, q in segments(ring.coords):
                    b.beam(p, q, 2.87, 0.043, 0.052, "jade")
                    for k in range(max(1, round(math.dist(p, q) / 3))):
                        u = k / max(1, round(math.dist(p, q) / 3))
                        b.cyl(
                            p[0] * (1 - u) + q[0] * u,
                            p[1] * (1 - u) + q[1] * u,
                            0.07,
                            2.86,
                            0.045,
                            "jade",
                            6,
                        )
        for f in items:
            if f["leisure"] == "swimming_pool":
                areas.append(f.g)
                if kit.info.get("facilities") and f.uid == "w512992156":
                    continue
                b.solid(f.g, 0, 0.19, "white", "lake")
    return merge(areas)


def grounds(kit, items, buildings):
    solids, water, roads, paving, network, beds = infrastructure(kit, items, buildings)
    sports = games(kit, items)
    if kit.info.get("edition", 0) >= 30:
        kit.district_exclusion = [
            roads,
            paving,
            solids,
            sports,
            *kit.district.water,
            box(-39, -52, 48, 31),
            *([box(-290, 595, 313, 650)] if kit.info["edition"] >= 31 else []),
        ]
    south = next(f.xy for f in items if f.uid == "n1971944001")
    gate(kit, 4.2, south[1] + 0.81)
    with kit.mesh(ROAD, "网格 · 石板分缝") as b:
        for i in range(-20, 21):
            line = LineString([(2.5 + i * 2.6, -35), (2.5 + i * 2.6, 125)])
            for q in shapely.get_parts(line.intersection(paving)):
                if q.length > 0.05:
                    b.beam(q.coords[0], q.coords[-1], 0.099, 0.019, 0.004, "grout")
        for j in range(80):
            line = LineString([(-52, -35 + j * 2.1), (58, -35 + j * 2.1)])
            for q in shapely.get_parts(line.intersection(paving)):
                if q.length > 0.05:
                    b.beam(q.coords[0], q.coords[-1], 0.099, 0.019, 0.004, "grout")

    print("NETWORK", len(network), "WATER", round(water.area), flush=True)
    masters(kit)
    extra = []
    if hasattr(kit, "eastern"):
        from east_plan import exclusion

        extra.append(exclusion())
        if kit.info["edition"] >= 62:
            extra.append(box(240.267, 381.811, 249.186, 390.587))
    if hasattr(kit, "xincheng"):
        from xincheng_plan import reserve as xincheng_reserve

        extra.append(xincheng_reserve())
        if kit.info.get("edition", 0) >= 59:
            from xincheng_garden import setback

            extra.append(setback())
    if hasattr(kit, "xinzhi"):
        from xinzhi_plan import reserve as xinzhi_reserve

        extra.append(xinzhi_reserve())
    if hasattr(kit, "xinli"):
        from xinli_plan import reserve as xinli_reserve

        extra.append(xinli_reserve())
    if hasattr(kit, "xinyi"):
        from xinyi_plan import reserve as xinyi_reserve

        extra.append(xinyi_reserve())
        if kit.info["edition"] >= 51:
            from xinyi_court import PAD

            extra.append(PAD.buffer(1.285))
    if hasattr(kit, "rill"):
        extra.append(kit.rill.manual)
        extra.extend(kit.rill.aprons)
    if kit.info.get("edition", 0) >= 44:
        from xinren_plan import reserve

        extra.append(reserve())
    if hasattr(kit, "jinsha"):
        extra.extend(
            [kit.jinsha.old, box(70, 454.1, 119.642, 488.7), box(124.69, 455.178, 150.018, 475.963)]
        )
    if kit.info.get("edition", 0) >= 39:
        from xinbo import exclusion as seven

        extra.append(seven())
    if kit.info.get("edition", 0) >= 36:
        from student_lawn import exclusion

        extra.append(exclusion())
    planting_roads, planting_paths, planting_lines = (
        kit.wenyi.candidates if hasattr(kit, "wenyi") else (roads, paving, network)
    )
    reserved = merge(
        [
            planting_roads.buffer(1.19),
            planting_paths.buffer(0.52),
            solids.buffer(3.78),
            water.buffer(1.24),
            sports.buffer(2.05),
            box(-25, -58, 30, 25),
            *(
                [box(27, -2.9, 44, 11.6), box(-34, -1, 29, 9.9)]
                if kit.info.get("edition", 0) >= 14
                else []
            ),
            box(-73, 773, 6, 785),
            box(-36, 504, 40, 522),
            box(-50, 275, 50, 365),
            box(-19, 0, 22, 545),
            box(-35, 467, 37, 531),
            *beds,
            *extra,
        ]
    )
    stable = kit.info.get("edition", 0) >= 33
    if stable:
        from random import Random

        from nursery import Nursery

        garden = Nursery(kit, reserved)
    else:
        garden = Garden(kit, reserved)
    r = garden.r
    for f in items:
        if f["natural"] == "tree" and f.g.geom_type == "Point":
            garden.put(*f.xy, 1.17, source=f.uid)
        if f["natural"] == "wood" and f.g.intersects(box(-560, -240, 510, 960)):
            if stable:
                r = Random("grove/" + f.uid)
            a, c, d, e = f.g.bounds
            for k in range(min(1000, int(f.g.area / 25))):
                x, y = r.uniform(a, d), r.uniform(c, e)
                if f.g.contains(Point(x, y)):
                    garden.put(x, y, r.uniform(0.74, 1.54))
    for x, y in [
        (53, 47),
        (58, 52),
        (79, 66),
        (103, 74),
        (132, 61),
        (145, 24),
        (34, 14),
        (-33, 9),
        (-38, 4),
        (-27, 17),
    ]:
        garden.put(x, y, 1.22, True)
    for x, y in [(-27, 10), (-25, -7), (-29, -32), (29, -16), (33, -26), (42, 32)]:
        garden.put(x, y, 1.08, True)
    if stable:
        r = Random("parterre rows")
    for x in [-34, 39]:
        for y in np.arange(130, 510, 8.5):
            garden.put(x + r.uniform(-1.4, 1.4), y, r.uniform(0.85, 1.24))
    for uid, g, width in planting_lines:
        if width < 4.5:
            continue
        if stable:
            r = Random("street/" + uid)
        for i in np.arange(3, g.length, 9.6):
            p = g.interpolate(i)
            q = g.interpolate(i + 0.12)
            angle = math.atan2(q.y - p.y, q.x - p.x)
            if not (-476 < p.x < 504 and -51 < p.y < 982):
                continue
            for s in [-1, 1]:
                if r.random() < 0.26:
                    continue
                delta = s * (width * 0.5 + r.uniform(2.14, 3.18))
                garden.put(p.x + delta * sin(angle), p.y - delta * cos(angle), r.uniform(0.79, 1.47))
    if stable:
        r = Random("lower canopy")
    for _ in range(4600):
        x = r.uniform(-455, 482)
        y = r.uniform(-29, 928)
        if (0 < y < 600 or 630 < y < 910) and r.random() < (0.89 if 87 < x < 371 and y < 258 else 0.42):
            garden.put(x, y, r.uniform(0.69, 1.62))
    if stable:
        r = Random("park branches")
    for j in range(1400):
        x = r.uniform(500, 2260)
        y = r.uniform(333, 968)
        garden.put(x, y, r.uniform(0.69, 1.44))
    for x, y in [
        (-47, 24),
        (-60, 64),
        (42, 64),
        (60, 86),
        (90, 91),
        (-60, 119),
        (-40, 175),
        (50, 423),
        (-193, 411),
        (113, 369),
        (175, 214),
        (-193, 94),
    ]:
        if stable:
            r = Random(f"clump/{x}/{y}")
        for j in range(74):
            u = x + r.gauss(0, 13)
            v = y + r.gauss(0, 13)
            if not shapely.intersects_xy(reserved, u, v):
                garden.bush(
                    u, v, r.uniform(0.61, 1.97), r.choice(["Laurel", "Laurel", "Azalea", "Photinia"])
                )
    landscape_axis(kit, beds, garden)
    if stable:
        r = Random("lawn axis")
    for i in range(0 if kit.info.get("edition", 0) >= 49 else 450):
        x = r.uniform(-24, 24)
        y = r.uniform(162, 271)
        if not any(shapely.intersects_xy(q, x, y) for q in [water, paving, roads]):
            kit.instance("54 · 草丛", "Verge", (x, y, 0.012), r.uniform(0.53, 1.26), r.random() * tau)
    from landmarks import gallery

    gallery(kit, items)
    props(kit, planting_lines, planting_roads, solids, water)
    # Photo 2: verge planting down the two sides of the tower approach.
    with kit.mesh("48 · 花坛 | Beds", "入校车道 · 绿篱和路桩", reference="2,6") as b:
        for sign in (-1, 1):
            for x in (18.95, 21.25):
                b.box(3 + sign * x, -18, 0.011, 2.19, 27, 0.17, "cap")
                b.box(3 + sign * x, -18, 0.181, 2.01, 26.7, 0.07, "soil")
                for j in range(25):
                    garden.bush(
                        3 + x * sign + r.uniform(-0.12, 0.12),
                        -30.84 + j * 1.072,
                        r.uniform(0.79, 1.27),
                        "Laurel" if x > 19 else "Photinia",
                        0.235,
                    )
            for x in (25, 31):
                for y in (-26, -15, -5):
                    X = 3 + x * sign
                    if not shapely.intersects_xy(water, X, y):
                        garden.put(X, y, 1.25) if sign < 0 else garden.bush(X, y, 1.41)
        for i in range(8):
            for j in range(6):
                x, y = -4.95 + i * 2.08, 368 + 6.11 * j
                if min(paving.distance(Point(x, y)), roads.distance(Point(x, y))) > 1.05:
                    garden.bush(x, y, 1.15, "Laurel")
    if hasattr(kit, "rill"):
        from boxwood import grove

        kit.rill.add(kit)
        grove(kit.rill, kit, roads, water, solids)
    if hasattr(kit, "hill"):
        kit.hill.scatter(kit, reserved)
    if kit.info.get("edition", 0) >= 45:
        from xinren_garden import compose

        compose(kit, roads, paving, water, solids)
    if kit.info.get("edition", 0) >= 49:
        from rill_planting import promenade

        promenade(kit, solids, water, roads, paving, network)
    if kit.info.get("edition", 0) >= 51:
        from xinyi_court import plant as second_garden

        second_garden(kit, roads, paving, water, solids, network)
    if kit.info.get("edition", 0) >= 53:
        from xinli_green import plant as third_garden

        third_garden(kit, roads, paving, water, solids, network)
    if kit.info.get("edition", 0) >= 59:
        from xincheng_garden import courtyard

        courtyard(kit, roads, paving, water, solids, network)
    if kit.info.get("edition", 0) >= 26:
        from xuelin import build as boulevard

        boulevard(kit, items, network, roads, paving, water, solids)
    if hasattr(kit, "jinsha"):
        kit.jinsha.street(kit)
    if kit.info.get("edition", 0) >= 63:
        import green_edge

        green_edge.plant(kit, planting_roads, planting_paths, water, solids, sports, reserved)
    if kit.info.get("edition", 0) >= 67:
        from reading_grove import grow

        grow(kit, items, planting_roads, planting_paths, water, solids)
    if kit.info.get("edition", 0) >= 74:
        from library_porch import squares

        squares(kit, roads, paving, water, solids)
    print("TREES", len(garden.points), flush=True)
