"""Special architectural surfaces. World-scale stone bed joints, glazing and stair wear."""

import bpy
from coachwork import enamel, finishes, paints

TILES = {
    "galleryStone": ("ebe2c9", 1.316, 0.709),
    "oxideScreen": ("c7795d", 1.452, 0.734),
    "oxideEdge": ("a15e4e", 1.374, 0.608),
    "gardenCap": ("b7b4ac", 0.853, 0.33),
    "fanPaver": ("9c9691", 1.078, 0.633),
    "fanBase": ("a6a096", 0.921, 0.429),
    "fanGranite": ("beb5a4", 0.9, 0.434),
    "redBlocks": ("9e5140", 0.228, 0.074),
    "fanWall": ("ddcdb5", 0.99, 0.478),
    "galleryRoof": ("91a6a1", 1.826, 0.913),
    "xindaPave": ("7c998d", 0.213, 0.137),
    "redSlip": ("b36350", 0.191, 0.061),
    "honeywash": ("f0c385", 0.298, 0.148),
    "rosewash": ("efc19e", 0.298, 0.148),
    "cloudcoat": ("edece8", 0.298, 0.148),
    "peachstone": ("c79682", 1.199, 0.582),
    "rooftile": ("d0c9be", 1.202, 1.202),
    "greycourse": ("a9a7a2", 0.828, 0.512),
    "ash": ("797671", 0.69, 0.248),
    "plazaslab": ("bda696", 0.722, 0.722),
    "border": ("d3bca4", 2.2, 0.426),
    "riverbed": ("675445", 0.151, 0.078),
    "rosegranite": ("ce9c81", 1.975, 1.397),
    "limewash": ("efece1", 0.316, 0.154),
    "buffcoat": ("eac48c", 0.308, 0.152),
    "tea_tile": ("90765e", 0.228, 0.319),
    "chalk": ("f7f5ec", 0.62, 0.37),
    "hallstone": ("e6daca", 1.49, 0.757),
    "forestone": ("a2a19c", 0.84, 0.42),
    "oxide": ("827462", 1.27, 0.39),
    "aluminium": ("a6aaa9", 1.45, 1.05),
    "sandstone": ("d6a988", 1.08, 0.57),
    "reveal": ("ba9274", 1.08, 0.57),
    "riser": ("877568", 1.46, 0.24),
    "steps": ("c6b2a1", 1.46, 0.415),
    "plinth": ("aaa29a", 1.27, 0.64),
    "alloy": ("c3c4c0", 1.78, 1.17),
    "soffit": ("908d84", 1.6, 1.2),
}
PANE = {
    "smokedTransom": "777872",
    "mailGlass": "243532",
    "bayglass": "63747c",
    "slatesash": "47525b",
    "draped": "938878",
    "blinds": "6f7068",
    "ivoryglass": "9b9c91",
    "clearview": "47606c",
    "greyglass": "56606a",
    "shutter": "303b45",
}


def finish(key, edition=12):
    if edition >= 69 and key.startswith("roundel"):
        from engraving import finish as inscribed

        return inscribed(key)
    if key == "loggiaGlass" or (edition >= 71 and key == "classGlass"):
        from balcony_glass import casement

        return casement(key)
    if edition >= 31 and key == "roofFelt":
        from boulevard_surface import finish as ground

        m = ground("blackfelt")
        m.name = key
        return m
    if edition >= 28:
        from skyline_surface import OPAQUE
        from skyline_surface import PANE as SKYLINE_PANES
        from skyline_surface import finish as streets

        if key in OPAQUE or key in SKYLINE_PANES:
            return streets(key)
    if edition >= 26:
        from boulevard_surface import COURSES
        from boulevard_surface import finish as surface
        from boulevard_trees import PALETTE
        from boulevard_trees import material as canopy

        if key in PALETTE:
            return canopy(key, edition)
        if key in COURSES:
            return surface(key)
    if edition >= 57:
        from ray_floret import COLOURS
        from ray_floret import finish as corolla

        if key in COLOURS:
            return corolla(key)
    if key == "veinrock":
        from mineral import rock

        return rock(key)
    if edition >= 38 and (key in finishes or key in paints):
        return enamel(coated(key, edition), key)
    if key in PATINA:
        return coated(key, edition)
    from shaders import Graph, rgb

    m = bpy.data.materials.new(key)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    g = Graph(t)
    mat = g.node("BsdfPrincipled", 700, 100)
    out = g.node("OutputMaterial", 1030, 100)
    g.feed(out.inputs[0], mat.outputs[0])
    world = g.node("NewGeometry", -2160, 670)
    p = world.outputs["Position"]

    def bump(height, amt, depth):
        b = g.node("Bump", 420, -490)
        g.feed(b.inputs["Height"], height)
        b.inputs["Strength"].default_value = amt
        b.inputs["Distance"].default_value = depth
        g.feed(mat.inputs["Normal"], b.outputs[0])

    if edition >= 74 and key == "oculusAshlar":
        # Each voussoir is modelled. A rectangular masonry texture here
        # would draw an unrelated grid through the radial joints.
        z = g.node("SeparateXYZ", -1630, -550)
        g.feed(z.inputs[0], p)
        lower = g.math(46.6, z.outputs[2], "SUBTRACT", -1350, -527)
        lower = g.math(lower, 0.65, "MULTIPLY", -1100, -530)
        lower.node.use_clamp = True
        grit = g.noise(p, 164, -1490, 890, "Sand grains")
        pores = g.noise(p, 24, -1150, 299, "Pores")
        mineral = g.noise(p, 1.6, -920, 781, "Mineral seams")
        runs = g.vec(p, (1.32, 1.32, 0.078), -1860, 38)
        stain = g.noise(runs, 4.9, -1560, 76, "Oculus runoff")
        streak = g.math(stain, 0.465, "SUBTRACT", -1270, -126)
        streak = g.math(streak, 4.63, "MULTIPLY", -930, -205)
        streak.node.use_clamp = True
        patina = g.math(lower, streak, "MULTIPLY", -648, -157)
        base = g.mix(rgb("a67c68"), rgb("c79c88"), mineral, -509, 747)
        base = g.mix(base, grit, 0.135, -246, 868, "MULTIPLY")
        base = g.mix(base, (0.51, 0.445, 0.39, 1), patina, 75, 615, "MULTIPLY")
        bump(g.mix(pores, grit, 0.43, -287, -533), 0.37, 0.0014)
        g.feed(mat.inputs["Roughness"], g.math(pores, 0.149, "ADD", -111, 367))
        mat.inputs["Specular IOR Level"].default_value = 0.244
        m.diffuse_color = rgb("b58a75")
    elif key == "rill":
        # Shallow green water with enough visibility to see the dormant line.
        drift = g.vec(p, (1, 0.485, 1), -1834, 624)
        long = g.noise(drift, 1.174, -1328, 513, "Ripples")
        short = g.noise(p, 18.236, -1023, 197, "Catspaw")
        brown = g.noise(p, 0.657, -1296, 864, "Minerals")
        bump(g.mix(long, short, 0.111, -486, 92), 0.314, 0.0094)
        base = g.mix(rgb("121f1b"), rgb("243731"), brown, -364, 662)
        mat.inputs["IOR"].default_value = 1.333
        mat.inputs["Transmission Weight"].default_value = 0.195
        mat.inputs["Roughness"].default_value = 0.038
        m.diffuse_color = rgb("19312b")
    elif key == "fanTurf":
        fresh = g.noise(p, 2.18, -1288, 33, "Fresh blades")
        dead = g.noise(p, 37.11, -1032, -221, "Straw")
        mat.inputs["Roughness"].default_value = 0.834
        mat.inputs["Specular IOR Level"].default_value = 0.191
        base = g.mix(rgb("29401a"), rgb("617937"), fresh, -733, 326)
        tip = g.math(g.math(dead, 0.556, "SUBTRACT", -804, -156), 3.83, "MULTIPLY", -483, -133)
        base = g.mix(base, rgb("8f8652"), tip, -238, 431)
        bump(dead, 0.67, 0.028)
        m.diffuse_color = rgb("3d5624")
    elif key == "eastOpal":
        base = rgb("f2f1e7")
        m.diffuse_color = base
        mat.inputs["Emission Color"].default_value = rgb("fff4e6")
        mat.inputs["Emission Strength"].default_value = 3.61
        mat.inputs["Roughness"].default_value = 0.324
        m.cycles.emission_sampling = "NONE"
    elif key == "porchBulb":
        base = rgb("faf4e2")
        m.diffuse_color = base
        mat.inputs["Emission Color"].default_value = rgb("fff6e6")
        mat.inputs["Emission Strength"].default_value = 4.8
        mat.inputs["Roughness"].default_value = 0.35
    elif key == "luminaire":
        base = rgb("d3b27e")
        m.diffuse_color = base
        mat.inputs["Emission Color"].default_value = rgb("ffbb52")
        g.feed(mat.inputs["Emission Strength"], g.value("Lantern", 305, -681))
        mat.inputs["Roughness"].default_value = 0.32
    elif key == "castiron":
        patina = g.noise(p, 2.76, -1261, 486, "Copper bloom")
        high = g.math(g.math(patina, 0.344, "SUBTRACT", -944, 432), 2.794, "MULTIPLY", -716, 419)
        base = g.mix(rgb("22242a"), rgb("5f716e"), high, -451, 479)
        grit = g.noise(p, 104, -1122, -113, "Casting texture")
        bead = g.mix(patina, grit, 0.397, -212, -176)
        bump(bead, 0.21, 0.0036)
        m.diffuse_color = rgb("485353")
        mat.inputs["Metallic"].default_value = 0.657
        rough = g.math(patina, 0.61, "MULTIPLY", -141, 306)
        g.feed(mat.inputs["Roughness"], g.math(rough, 0.128, "ADD", 95, 317))
    elif key in ("pond", "basinwater"):
        outer = key == "pond"
        # Shallow, silt-darkened water. Combine the submerged bed colour with
        # dielectric reflections at the surface. The bed itself is opaque.
        drift = g.vec(p, (1.38, 0.74, 1), -1730, 720)
        swell = g.noise(drift, 4.693, -1205, 422, "Reflected ripples")
        wave = g.noise(p, 21.66, -987, 11, "Wind")
        hm = g.mix(swell, wave, 0.096, -355, -129)
        bump(hm, 0.46 if outer else 0.68, 0.014 if outer else 0.019)
        silt = g.noise(p, 0.817, -1332, 821, "Silt")
        base = g.mix(rgb("171f1a"), rgb("344a3d"), silt, -193, 430)
        if outer:
            base = g.mix(rgb("0e170f"), rgb("293324"), silt, -143, 537)
        mat.inputs["IOR"].default_value = 1.333
        mat.inputs["Roughness"].default_value = 0.067
        m.diffuse_color = rgb("25332c")
    elif key in PANE:
        base = rgb(PANE[key])
        mat.inputs["IOR"].default_value = 1.51
        mat.inputs["Metallic"].default_value = (
            0.19 if key in ("ivoryglass", "blinds", "draped") else 0.47
        )
        mat.inputs["Roughness"].default_value = 0.12
        mat.inputs["Coat Weight"].default_value = 0.88
        mat.inputs["Coat Roughness"].default_value = 0.072
        bevel = g.noise(p, 0.52, -760, -430, "Uneven glazing")
        bump(bevel, 0.17, 0.017)
        if key in ("draped", "ivoryglass", "blinds"):
            weave = g.vec(p, (1, 1, 0.024) if key != "blinds" else (0.004, 0.004, 1.44), -1470, 400)
            folds = g.noise(weave, 5.7 if key != "blinds" else 13.7, -1130, 260, "Screen folds")
            amount = g.math(folds, 1.63, "MULTIPLY", -860, 30)
            base = g.mix(base, amount, 0.82, -335, 220, "MULTIPLY")
        if edition >= 35 and key in ("mailGlass", "smokedTransom"):
            base = rgb("465756" if key == "mailGlass" else PANE[key])
            mat.inputs["Metallic"].default_value = 0.21
            mat.inputs["Roughness"].default_value = 0.05 if key == "mailGlass" else 0.242
            mat.inputs["Coat Weight"].default_value = 0.948
            mat.inputs["Coat Roughness"].default_value = 0.041
            if edition >= 36 and key == "smokedTransom":
                mat.inputs["Coat Weight"].default_value = 0.207
                mat.inputs["Coat Roughness"].default_value = 0.263
                mat.inputs["Roughness"].default_value = 0.339
                base = rgb("959487")
        m.diffuse_color = base if type(base) == tuple else rgb(PANE[key])
    else:
        color, width, height = TILES[key]
        if edition >= 24:
            color = {
                "tea_tile": "69584e",
                "limewash": "edede7",
                "chalk": "fafaf6",
                "peachstone": "c39e8e",
            }.get(key, color)
        if edition >= 25:
            color = {"tea_tile": "4d443e", "honeywash": "e8b978", "rosewash": "efbf9f"}.get(key, color)
            if key == "tea_tile":
                mat.inputs["Specular IOR Level"].default_value = 0.262
        worn = edition >= 22 and key in (
            "ash",
            "plazaslab",
            "greycourse",
            "border",
            "forestone",
            "riverbed",
            "rosegranite",
        )
        if worn:
            color = {
                "plazaslab": "bfac9e",
                "ash": "736e68",
                "forestone": "adb0ae",
                "greycourse": "a8a8a5",
                "border": "ebd0ae",
                "riverbed": "807268",
                "rosegranite": "c89c88",
            }[key]
        if edition >= 37 and key in ("fanPaver", "fanBase", "fanGranite", "fanWall", "redBlocks"):
            color = {
                "fanPaver": "8e8984",
                "fanBase": "918986",
                "fanGranite": "a8a298",
                "fanWall": "ded2bc",
                "redBlocks": "a35745",
            }[key]
            worn = True
        face = rgb(color)
        m.diffuse_color = face
        # Select the major tangent component for wall faces, XY on floors.
        q = g.node("SeparateXYZ", -1840, 120)
        g.feed(q.inputs[0], p)
        normal = g.node("SeparateXYZ", -1820, -240)
        g.feed(normal.inputs[0], world.outputs["True Normal"])

        def absolute(node, y):
            return g.math(node, 0, "ABSOLUTE", -1600, y)

        side = g.math(
            absolute(normal.outputs[0], -180),
            absolute(normal.outputs[1], -380),
            "GREATER_THAN",
            -1320,
            -220,
        )
        horizontal = g.math(absolute(normal.outputs[2], -590), 0.72, "GREATER_THAN", -1340, -570)
        x = g.mix(q.outputs[0], q.outputs[1], side, -1150, 90)
        y = g.mix(q.outputs[2], q.outputs[1], horizontal, -1110, -330)
        grid = g.node("CombineXYZ", -855, 145, "Ashlar · metres")
        g.feed(grid.inputs[0], x)
        g.feed(grid.inputs[1], y)
        tile = g.node("TexBrick", -588, 220, "Panel joints")
        tile.offset = 0.5 if worn and key in ("greycourse", "forestone", "xindaPave") else 0.0
        tile.squash = 1.0
        g.feed(tile.inputs[0], grid.outputs[0])
        for nm, factor in [("Color1", 1.0), ("Color2", 0.82), ("Mortar", 0.28)]:
            if worn and nm == "Color2":
                factor = 0.633 if key != "plazaslab" else 0.488
            if worn and nm == "Color1":
                factor = 1.12
            if worn and nm == "Mortar":
                factor = 0.181
            g.feed(tile.inputs[nm], tuple(factor * v for v in face[:3]) + (1.0,))
        tile.inputs["Scale"].default_value = 1.0
        tile.inputs["Mortar Size"].default_value = 0.009 if key in ("steps", "riser") else 0.007
        if key == "redBlocks":
            tile.offset = 0.5
            tile.inputs["Mortar"].default_value = rgb("ad9588")
            tile.inputs["Mortar Size"].default_value = 0.003
            if edition >= 37:
                # Fired headers and stretchers vary even on the central blank wall.
                tile.inputs["Mortar"].default_value = rgb("c7aba1")
                tile.inputs["Color1"].default_value = rgb("b16551")
                tile.inputs["Color2"].default_value = rgb("8c4234")
                tile.inputs["Mortar Size"].default_value = 0.0044
        if key == "galleryStone":
            tile.offset = 0.5
            tile.offset_frequency = 2
            tile.inputs["Mortar Size"].default_value = 0.0094
            tile.inputs["Mortar"].default_value = rgb("938675")
            tile.inputs["Color1"].default_value = rgb("f1e8cf")
            tile.inputs["Color2"].default_value = rgb("dbd0bd")
        if key in ("oxideScreen", "oxideEdge"):
            tile.inputs["Mortar Size"].default_value = 0.0051
            tile.inputs["Mortar"].default_value = rgb("7e4131")
            mat.inputs["Specular IOR Level"].default_value = 0.341
        if key == "galleryRoof":
            tile.inputs["Mortar Size"].default_value = 0.011
        if key == "redSlip":
            tile.inputs["Mortar Size"].default_value = 0.0021
        if key in ("limewash", "buffcoat", "chalk", "tea_tile", "honeywash", "rosewash", "cloudcoat"):
            tile.inputs["Mortar Size"].default_value = 0.0036 if key == "tea_tile" else 0.0013
        if key == "peachstone":
            tile.inputs["Mortar Size"].default_value = 0.0096
            if edition >= 74:
                # 0203 front and library26: fine dark joints with eight
                # courses to a 4.25 m storey. Preserve the daylight response.
                width, height = 1.076, 4.25 / 8
                tile.inputs["Mortar Size"].default_value = 0.0132
                tile.inputs["Mortar"].default_value = rgb("644739")
        tile.inputs["Mortar Smooth"].default_value = 0.55
        tile.inputs["Brick Width"].default_value = width
        tile.inputs["Row Height"].default_value = height
        grit = g.noise(p, 34, -1310, 1130, "Granular structure")
        flow = g.vec(p, (1.2, 1.2, 0.035), -1700, 670)
        streak = g.noise(flow, 2.42, -1270, 668, "Rain streaks")
        grime = g.noise(p, 0.36, -781, 1110, "Surface erosion")
        stain = g.mix(grime, streak, 0.42, -376, 920)
        tone = g.math(stain, 1.9, "MULTIPLY", -150, 810)
        base = g.mix(
            tile.outputs[0],
            tone,
            0.257
            if edition >= 38 and key == "redBlocks"
            else 0.60
            if key in ("steps", "riser")
            else 0.39,
            146,
            485,
            "MULTIPLY",
        )
        base = g.mix(base, grit, 0.22, 408, 340, "MULTIPLY")
        if edition >= 13 and key in ("steps", "riser", "oxide", "forestone"):
            blotch = g.noise(p, 0.81 if edition >= 14 else 1.78, -552, 1225, "Weathered edges")
            rim = g.math(blotch, 0.53, "SUBTRACT", -281, 1188)
            stain = g.math(rim, 1.53 if edition >= 14 else 3.5, "MULTIPLY", -78, 1207)
            base = g.mix(base, (0.21, 0.18, 0.14, 1.0), stain, 409, 1136, "MULTIPLY")
        if edition >= 38 and key == "redBlocks":
            # Fine efflorescence is confined to joints. Keep most bricks intact.
            fleck = g.noise(p, 1.82, -848, 1559, "Fine staining")
            chalk = g.math(g.math(fleck, 0.616, "SUBTRACT", -585, 1499), 2.12, "MULTIPLY", -313, 1546)
            base = g.mix(base, rgb("c19381"), chalk, 531, 1498)
        elif worn:
            # Looser, less regular darkening independent of stone courses. Variation at
            # both physical scales remains continuous around corners.
            patch = g.noise(p, 0.568, -1239, 1528, "Moisture")
            pores = g.noise(p, 6.518, -788, 1480, "Lichen")
            aggregate = g.mix(patch, pores, 0.248, -488, 1483)
            mask = g.math(g.math(aggregate, 0.447, "SUBTRACT", -251, 1420), 5.86, "MULTIPLY", -20, 1452)
            base = g.mix(
                base,
                (0.396, 0.373, 0.329, 1)
                if key in ("greycourse", "plazaslab", "riverbed")
                else (0.64, 0.63, 0.599, 1),
                mask,
                561,
                1146,
                "MULTIPLY",
            )
            speckle = g.noise(p, 232, -1166, 1878, "Aggregate")
            fleck = g.math(
                g.math(speckle, 0.592, "SUBTRACT", -834, 1883), 2.961, "MULTIPLY", -552, 1822
            )
            base = g.mix(base, (0.17, 0.14, 0.13, 1), fleck, 645, 1544, "MULTIPLY")
            if key in ("greycourse", "plazaslab", "riverbed"):
                edge = g.node("AmbientOcclusion", -464, 2224, "Damp joints")
                edge.samples = 3
                edge.inputs["Distance"].default_value = 0.282
                edge.only_local = True
                base = g.mix(base, edge.outputs[0], 0.41, 912, 1709, "MULTIPLY")
        if edition >= 37 and key in ("fanPaver", "fanBase", "fanGranite", "fanWall"):
            edge = g.node("AmbientOcclusion", -166, 2381, "Dirt at the foot of the wall")
            edge.samples = 4
            edge.only_local = True
            edge.inputs["Distance"].default_value = 0.437
            base = g.mix(base, edge.outputs[0], 0.62, 720, 1888, "MULTIPLY")
        metal = key in ("alloy", "soffit", "aluminium")
        mat.inputs["Metallic"].default_value = 0.31 if metal else 0
        mat.inputs["Roughness"].default_value = 0.37 if metal else 0.64
        neg = g.math(0, tile.outputs[1], "SUBTRACT", -221, -380)
        h = g.math(g.math(grit, 0.49, "MULTIPLY", -134, -636), neg, "ADD", 115, -405)
        bump(h, 0.44, 0.0038)
        if key in (
            "steps",
            "riser",
            "plinth",
            "forestone",
            "oxide",
            "greycourse",
            "plazaslab",
            "border",
            "ash",
            "riverbed",
            "fanPaver",
            "fanBase",
            "fanGranite",
            "xindaPave" if edition >= 36 else "",
        ):
            wet = g.value("Wetness", 77, 860)
            if edition >= 37 and key in ("fanPaver", "fanBase", "fanGranite"):
                # Puddle boundaries follow slowly varying rough depressions.
                ridge = g.noise(p, 0.471, -627, 2564, "Pooling")
                grain = g.noise(p, 6.38, -369, 2691, "Wet edges")
                moisture = g.mix(ridge, grain, 0.116, -91, 2667)
                water = g.math(
                    g.math(moisture, 0.416, "SUBTRACT", 97, 2659), 7.8, "MULTIPLY", 278, 2611
                )
                weight = g.mix((0.175, 0.175, 0.175, 1.0), (1.0, 1.0, 1.0, 1.0), water, 486, 2593)
                g.feed(mat.inputs["Coat Weight"], g.math(wet, weight, "MULTIPLY", 702, 2513))
                level = g.math(weight, wet, "MULTIPLY", 722, 2231)
                base = g.mix(base, (0.33, 0.35, 0.34, 1), level, 901, 1935, "MULTIPLY")
            else:
                g.feed(mat.inputs["Coat Weight"], wet)
            mat.inputs["Coat Roughness"].default_value = (
                0.071 if edition >= 37 and key == "fanPaver" else 0.23
            )
            base = g.mix(base, (0.56, 0.54, 0.53, 1), wet, 430, 700, "MULTIPLY")
    g.feed(mat.inputs[0], base)
    return m


# Small facade objects have independent finishes, unrelated to the public material kit.
PATINA = {
    "helloSky": ("59b5d7", 0.09, 0.413),
    "helloOchre": ("f8cb66", 0.09, 0.439),
    "helloRose": ("ef8a96", 0.12, 0.327),
    "helloGreen": ("5cd7a7", 0.12, 0.403),
    "flagCrimson": ("e30b27", 0.02, 0.562),
    "flagYellow": ("ffd60d", 0.02, 0.542),
    "awnAzure": ("77afbf", 0.153, 0.464),
    "parapet": ("9e4f42", 0, 0.71),
    "rampTin": ("c7cdc7", 0.562, 0.281),
    "lampLouvre": ("909592", 0.436, 0.421),
    "oldWhite": ("b2b4af", 0.127, 0.489),
    "cobaltTab": ("3d4881", 0.17, 0.354),
    "emeraldTab": ("36676b", 0.14, 0.411),
    "postalGreen": ("184f41", 0.21, 0.337),
    "frosted": ("99b5ac", 0.09, 0.481),
    "roofRepair": ("64635b", 0.03, 0.807),
    "solarBlue": ("416489", 0.37, 0.169),
    "roofChalk": ("daddda", 0.048, 0.716),
    "plumEnamel": ("a5465c", 0.17, 0.332),
    "coachBlue": ("143581", 0.36, 0.263),
    "coachInk": ("1a1b22", 0.458, 0.207),
    "coachWine": ("68232c", 0.39, 0.196),
    "cabBlue": ("4c6583", 0.458, 0.224),
    "tinPaint": ("93979a", 0.536, 0.268),
    "coachSilver": ("d4d5d0", 0.447, 0.268),
    "plateHoney": ("dab15c", 0.251, 0.358),
    "stopLens": ("b00e19", 0.24, 0.17),
    "headlamp": ("d6dbd5", 0.456, 0.132),
    "busNavy": ("181b26", 0.176, 0.285),
    "busIvory": ("eeeee9", 0.24, 0.262),
    "busGlass": ("13202a", 0.339, 0.095),
    "dryRose": ("ad666a", 0.118, 0.568),
    "oldRose": ("87434a", 0.22, 0.442),
    "brownCoat": ("984f42", 0.07, 0.583),
    "porcelainBlue": ("e2e4de", 0.05, 0.554),
    "dirtyWhite": ("c8c6c2", 0.064, 0.653),
    "roofFelt": ("3c3f42", 0.044, 0.764),
    "tar": ("37363b", 0.02, 0.818),
    "greenroof": ("236338", 0, 0.901),
    "searail": ("2c9fbf", 0.297, 0.342),
    "acslat": ("7b8a95", 0.41, 0.488),
    "roofweb": ("696565", 0.172, 0.645),
    "booksheen": ("8e7b61", 0.831, 0.296),
    "bookmetal": ("aa946c", 0.883, 0.314),
    "plantblue": ("3e96b1", 0.442, 0.43),
    "lemon": ("deb238", 0.281, 0.36),
    "inkbike": ("2b343b", 0.494, 0.305),
    "grapefruit": ("bf5938", 0.322, 0.31),
    "denim": ("344560", 0, 0.84),
    "stoneink": ("ef2b17", 0.137, 0.392),
    "inkedge": ("bf2117", 0.086, 0.495),
    "peony": ("efa4c5", 0, 0.681),
    "violet": ("b273be", 0, 0.714),
    "brushed": ("ae9e83", 0.674, 0.316),
    "trimedge": ("74654f", 0.562, 0.327),
    "metalback": ("bcad90", 0.502, 0.361),
    "ear": ("af6756", 0, 0.716),
    "eyewhite": ("ccc4ac", 0, 0.7),
    "lip": ("894e41", 0, 0.683),
    "lash": ("342221", 0, 0.749),
    "bookcloth": ("36545a", 0, 0.77),
    "seablue": ("315882", 0, 0.78),
    "chino": ("9b8569", 0, 0.82),
    "graphite": ("353137", 0, 0.817),
    "spruce": ("426759", 0, 0.769),
    "canvas": ("d0baa3", 0, 0.77),
    "greyshoe": ("434755", 0, 0.798),
    "maroon": ("8e4043", 0, 0.862),
    "slatewear": ("4b5060", 0, 0.792),
    "flax": ("d1ad59", 0, 0.735),
    "mistcoat": ("a6b7cf", 0, 0.85),
    "umber": ("b77654", 0, 0.589),
    "sandtone": ("d69a77", 0, 0.58),
    "oat": ("e0ae8d", 0, 0.595),
    "hair": ("231c1d", 0, 0.493),
    "oxideink": ("493a31", 0.36, 0.49),
    "bronzed": ("594c3c", 0.642, 0.419),
    "lacquer": ("69352b", 0.07, 0.41),
    "slate": ("353842", 0.151, 0.477),
    "glazedtile": ("4f535e", 0.217, 0.287),
    "enamel": ("e7e5d9", 0.136, 0.388),
    "ridge": ("796856", 0.051, 0.59),
    "railgrey": ("585e61", 0.456, 0.298),
    "solar": ("273e54", 0.58, 0.11),
    "cotton": ("cfb6aa", 0, 0.852),
    "linen": ("dfdccb", 0, 0.829),
    "indigo": ("34516b", 0, 0.883),
    "pewter": ("ae9b78", 0.641, 0.398),
    "shield": ("5491ad", 0.45, 0.293),
    "gilt": ("e6b04e", 0.84, 0.25),
    "letteredge": ("a16a2e", 0.75, 0.34),
    "oldgold": ("ae8c4d", 0.74, 0.38),
    "hdublue": ("16428d", 0.12, 0.28),
    "porcelain": ("efeee8", 0.039, 0.27),
    "vermilion": ("ce1b20", 0.17, 0.35),
    "gatepier": ("dcc7a2", 0.06, 0.51),
    "grilleIron": ("41403c", 0.507, 0.576),
}


def coated(name, edition=12):
    from shaders import Graph, rgb

    tint, metal, rough = finishes[name] if name in finishes else PATINA[name]
    if edition >= 71 and name == "vermilion":
        # Lacquer over steel. Keep the renewed red seen in 02/06 but allow
        # sunlight to reveal the curvature instead of clipping the red channel.
        tint, metal, rough = "b8241f", 0.061, 0.426
    if edition >= 24:
        if name == "ridge":
            tint = "403a38" if edition >= 25 else "5c514b"
        if name == "bookmetal":
            tint, rough = "887b66", 0.35
    if edition >= 46 and name == "roofweb":
        tint, metal, rough = "98989b", 0.131, 0.613
    if edition >= 31 and name == "busGlass":
        tint = "273345"
        metal = 0.454
        rough = 0.086
    if edition >= 31 and name == "dryRose":
        tint = "b5717b"
        rough = 0.519
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = rgb(tint)
    graph = Graph(mat.node_tree)
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = rgb(tint)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Coat Weight"].default_value = 0.167
    if edition >= 71 and name == "vermilion":
        bs.inputs["Coat Weight"].default_value = 0.092
        bs.inputs["Coat Roughness"].default_value = 0.236
        p = graph.node("NewGeometry", -1273, 690).outputs["Position"]
        worn = graph.noise(p, 0.94, -966, 604, "Enamel · age")
        tone = graph.mix(rgb("9e211b"), rgb("c02c22"), worn, -568, 620)
        graph.feed(bs.inputs["Base Color"], tone)
    textile = name in (
        "bookcloth",
        "denim",
        "graphite",
        "seablue",
        "chino",
        "spruce",
        "canvas",
        "greyshoe",
        "maroon",
        "slatewear",
        "flax",
        "mistcoat",
        "linen",
        "indigo",
    )
    if edition >= 37 and name in ("flagCrimson", "flagYellow"):
        textile = True
        if name == "flagCrimson":
            bs.inputs["Base Color"].default_value = rgb("d01237")
    skin = name in ("ear", "lip", "lash", "eyewhite", "hair", "umber", "sandtone", "oat")
    if edition >= 25 and name in ("ridge", "roofweb"):
        bs.inputs["Coat Weight"].default_value = 0.034
    if edition >= 19 and (textile or skin):
        bs.inputs["Coat Weight"].default_value = 0
        bs.inputs["Sheen Weight"].default_value = 0.118 if textile else 0.037
        bs.inputs["Specular IOR Level"].default_value = 0.286 if textile else 0.339
        pos = graph.node("TexCoord", -1080, 210).outputs["Generated"]
        if textile:
            pile = graph.noise(pos, 194, -612, -264, "Slub")
            bump = graph.node("Bump", -284, -226)
            graph.feed(bump.inputs["Height"], pile)
            bump.inputs["Distance"].default_value = 0.0013
            bump.inputs["Strength"].default_value = 0.22
            graph.feed(bs.inputs["Normal"], bump.outputs[0])
    else:
        pos = graph.node("NewGeometry", -1080, 210).outputs["Position"]
    n = graph.noise(pos, 23.1, -800, 140, "Finish wear")
    v = graph.math(n, 0.103 if edition >= 24 and name == "bookmetal" else 0.197, "MULTIPLY", -578, 105)
    graph.feed(bs.inputs["Roughness"], graph.math(v, rough - 0.081, "ADD", -340, 105))
    return mat
