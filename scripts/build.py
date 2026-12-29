import argparse

from architecture import build
from landmarks import gate, monument
from mesh import Kit
from site_data import fitted, read

p = argparse.ArgumentParser()
p.add_argument("name")
p.add_argument("--study", action="store_true")
p.add_argument("--facilities", action="store_true")
p.add_argument("--daylight", action="store_true")
p.add_argument("--forecourt", action="store_true")
p.add_argument("--edition", type=int, choices=(*range(8, 66), *range(67, 75), 76), default=8)
args = p.parse_args()
name = args.name
early = args.study
kit = Kit()
elements = list(read(early))
buildings = fitted(elements, early)
if early:
    with kit.mesh("01 · Datum", "Ground") as b:
        b.box(0, 320, -4, 5000, 5000, 4, "grass")
        b.box(3, 37, 0, 84, 123, 0.04, "path")
        b.box(3, 320, 0, 72, 72, 0.04, "path")
        b.box(3, 446, 0, 54, 183, 0.035, "path")
    gate(kit)
else:
    from landscape import grounds

    if args.edition >= 12:
        from revisions import apply

        kit.info["edition"] = args.edition
        apply(buildings, args.edition)
    if args.forecourt or args.edition >= 11:
        kit.info["forecourt"] = True
    if args.daylight or args.edition >= 10 or kit.info.get("forecourt"):
        kit.info["daylight"] = True
    if args.facilities or args.edition >= 9 or kit.info.get("daylight"):
        kit.info["facilities"] = True
    grounds(kit, elements, buildings)
    if kit.info.get("facilities"):
        from facilities import revise

        revise(kit, elements, buildings)
if not early and args.edition >= 21:
    from plaza import build as plaza

    plaza(kit, elements)
else:
    monument(kit)
for f, t in buildings:
    if not early and args.edition >= 28 and t["building_type"] == "context":
        continue
    build(kit, f, t)
if not early:
    from site_data import far_field

    if args.edition >= 28:
        from skyline import build as skyline

        skyline(kit, buildings, list(far_field(buildings)))
    else:
        with kit.mesh(
            "11 · 天际线 | Horizon",
            "外围建筑 · 简化轮廓",
            basis="OSM distant context, inferred heights",
        ) as b:
            for f, t in far_field(buildings):
                b.solid(f.g.simplify(1.2), -0.21, t["height_m"], "city", "roof")
    import walk

    if args.edition >= 18:
        from canopy import leaves
        from commute import paths, people
        from orchid import stations

        kit.info["hill_stations"] = stations(kit.hill, elements)
        leaves(kit)
        if args.edition >= 40:
            from leafwork import restock

            restock(kit)
        if args.edition>=70:
            import cambium
            cambium.fit(kit)
        people(kit)
        paths(kit, elements)
        from cycleshed import racks

        racks(kit)
        if args.edition >= 74:
            from library_visitors import visitors

            visitors(kit)
        if args.edition >= 29:
            kit.district.build(kit, kit.outwater)
    walk.save(elements, kit, name)
if not early and args.edition >= 43:
    from rain_marks import paint

    paint(kit)
    if args.edition >= 63:
        import aggregate

        aggregate.bake(kit)
        if args.edition >= 67:
            import granulate

            granulate.bake(kit)
    if args.edition >= 44:
        from kiln import bake

        bake(kit)
    if args.edition >= 47:
        from inlets import replace
        from venation import install

        replace(kit)

        install(kit)
    if args.edition>=70:
        import windrows

        windrows.build(kit)
    if args.edition >= 72:
        from jinsha import crown_clearance

        crown_clearance(kit)
kit.write("scratch/" + name + ".npz")
