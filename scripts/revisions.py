"""Cumulative, versioned attributes. The baseline ledger stays reproducible."""

from facilities import tower_labels


def apply(buildings, edition):
    if edition >= 9:
        tower_labels(buildings)
    if edition >= 12:
        from reading_room import parameters

        for f, t in buildings:
            if f.uid == "w502268388":
                t.update(
                    storeys=12,
                    height_m=parameters(edition)["roof"],
                    height_basis="12th floor identified by HDU. Estimate at front parapet from perspective fits.",
                    reference="library25 + library26 + 15",
                    status="层数参照校方，曲率和高度为照片推断",
                )

                if edition >= 23:
                    t.update(
                        height_basis="Front parapet estimated by 42-view model constrained by the OSM wing span.",
                        reference="0203 + library25 + library26 + 15",
                        status="校方确认有十二楼，相对尺度取自多视图影像，西侧细部推断",
                    )
    if edition >= 13:
        from arena import parameters as arena

        for f, t in buildings:
            if f.uid == "r7465404":
                t.update(
                    height_m=round(arena()["params"]["apex"], 2),
                    height_basis="Photo priors, roof estimated at pyramidal skylight. Masts higher.",
                    reference="arena26 + 07",
                    status="东区门双视角，索塔和北侧台阶推断",
                )

    if edition >= 15:
        from lodging import annotate

        for f, t in buildings:
            if t["building_type"] == "dorm":
                annotate(f, t)
                if edition >= 24:
                    from wenyi import label

                    label(f, t, edition)
                    if edition >= 25:
                        from lodging import housing
                        from wenyi_upper import HEIGHT, LEVELS

                        if housing(f) == "tower":
                            t.update(
                                height_m=HEIGHT,
                                storeys=LEVELS,
                                height_basis="18 provisional levels, 4.536 m base, ~3.14 m typical. Machine rooms and parapet modelled separately.",
                                status="18 层暂定。上层分格与层间距取自 0203，底层高度推断。OSM 21 层、公开报道与多源预测仍有分歧。",
                                reference="0203 / 0025 / library25 / wenyi-levels / GloBFP 2434 / Sohu n502317300",
                            )
                        elif housing(f) == "graduate":
                            from graduate import annotate as graduate

                            graduate(f, t)

    if edition >= 17:
        from orchid import RISE

        for f, t in buildings:
            if f.uid == "w649459022":
                t.update(
                    height_m=5.958,
                    height_basis="Height from inferred terrace to decorative finial. Terrain modelled separately.",
                    reference="HDU 十景, HDU 16, OSM shelter",
                    status=f"相对台地 +{RISE} 米，攒尖形制与尺寸为估计",
                )

    if edition >= 32:
        from dining import annotate as meals

        for f, t in buildings:
            if t["building_type"] == "canteen":
                meals(f, t)
    if edition >= 28:
        from skyline_height import apply as context

        context(buildings)
    if edition >= 30:
        from xinyuan import annotate as eighth

        for i, (f, t) in enumerate(buildings):
            if f.uid == "w502268389":
                eighth(t)
                if edition >= 31:
                    from xinyuan import repair

                    buildings[i] = (repair(f, t), t)

    if edition >= 34:
        from xinda import OWNER, tag

        for i, (f, t) in enumerate(buildings):
            if f.uid == OWNER:
                buildings[i] = (tag(f, t), t)

    if edition >= 36:
        from student import OWNER as hall_id
        from student import tag as hall_tag

        for i, (f, t) in enumerate(buildings):
            if f.uid == hall_id:
                buildings[i] = (hall_tag(f, t), t)
    if edition >= 62:
        from grandstand import revise as stadium

        for f, t in buildings:
            stadium(f, t)
    if edition >= 61:
        from east_plan import revise as east

        for f, t in buildings:
            east(f, t)
    if edition >= 58:
        from xincheng_plan import revise as sixth

        for i, (f, t) in enumerate(buildings):
            buildings[i] = (sixth(f, t), t)
    if edition >= 55:
        from xinzhi_plan import revise as fourth

        for i, (f, t) in enumerate(buildings):
            buildings[i] = (fourth(f, t), t)
    if edition >= 52:
        from xinli_plan import revise as third

        for i, (f, t) in enumerate(buildings):
            buildings[i] = (third(f, t), t)
    if edition >= 50:
        from xinyi_plan import revise as second

        for i, (f, t) in enumerate(buildings):
            buildings[i] = (second(f, t), t)
    if edition >= 44:
        from xinren_plan import OWNER as xinren_id
        from xinren_plan import tag as first

        for i, (f, t) in enumerate(buildings):
            if f.uid == xinren_id:
                buildings[i] = (first(f, t), t)
    if edition >= 39:
        from xinbo import OWNER as xinbo_id
        from xinbo import tag as xinbo_tag

        for i, (f, t) in enumerate(buildings):
            if f.uid == xinbo_id:
                buildings[i] = (xinbo_tag(f, t), t)
    if edition >= 40:
        from xinbo_link import LINK
        from xinbo_link import tag as link_tag

        for f, t in buildings:
            if f.uid == LINK:
                link_tag(t)
