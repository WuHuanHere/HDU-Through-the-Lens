"""Campus-only finish layers. All effects are native, editable Cycles nodes.

Use the construction coordinates to control real texel size. Film, studies
and free cameras share the same materials. No screen-space dirt or decals.
"""

from collections import defaultdict
from functools import cached_property

from shaders import Graph, rgb
from surface_classes import BRICK, GLASS, GROUND, PLASTER, RECEIVERS
from surfaces_install import RAIN, UV

ASPHALT = {"road", "patch", "mastic", "blackfelt", "roofFelt"}
GRANITE = {
    "granite",
    "pale",
    "path",
    "plazaslab",
    "yardstone",
    "kerb",
    "xindaPave",
    "fanPaver",
    "fanGranite",
    "foot",
}
TREES = {"bark"}
METAL = {
    "steel",
    "zinc",
    "grilleIron",
    "silver",
    "alloy",
    "aluminium",
    "railgrey",
    "porcelain",
    "truss",
    "dirtyWhite",
    "enamel",
}
# Normalisation of the original maps in scene-linear light. No texture editing.
MEAN = {
    "clean_asphalt": 0.062,
    "brushed_concrete_03": 0.121,
    "grey_plaster_02": 0.237,
    "granite_tile_03": 0.112,
    "grass_ground": 0.123,
    "park_dirt": 0.142,
    "concrete_floor_02": 0.176,
    "grey_roof_tiles_02": 0.199,
    "bark_platanus": 0.073,
    "japanese_camphor_bark": 0.271,
}


class Coat(Graph):
    def __init__(self, mat, cache, data):
        super().__init__(mat.node_tree)
        self.key = mat.name
        self.m = mat
        self.cache = cache
        self.data = data
        self.bs = next(n for n in self.tree.nodes if n.type == "BSDF_PRINCIPLED")
        self.inputs = self.bs.inputs
        self.detail = []
        self.toner = self.prev("Base Color")
        self.r = self.prev("Roughness")
        self.normal = self.prev("Normal") if self.inputs["Normal"].is_linked else None
        self.libraries = set()

    def prev(self, name):
        s = self.inputs[name]
        if s.is_linked:
            return s.links[0].from_socket
        value = s.default_value
        return tuple(value) if hasattr(value, "__len__") else value

    def set(self, name, v):
        if self.inputs[name].is_linked:
            self.tree.links.remove(self.inputs[name].links[0])
        self.feed(self.inputs[name], v)

    def node(self, key, x=0, y=0, label=""):
        n = super().node(key, x, y, label)
        self.detail.append(n)
        return n

    def scalar(self, op, a, b):
        return self.math(a, b, op, 0, 0)

    def mult(self, a, b):
        return self.scalar("MULTIPLY", a, b)

    def add(self, a, b):
        return self.scalar("ADD", a, b)

    def blend(self, a, b, t):
        a = (a, a, a, 1) if isinstance(a, (float, int)) else a
        b = (b, b, b, 1) if isinstance(b, (float, int)) else b
        return self.mix(a, b, t, 0, 0)

    def tint(self, a, b, t=1):
        return self.mix(a, b, t, 0, 0, "MULTIPLY")

    def mask(self, value, a, b, lo, hi, label):
        node = self.node("MapRange", label=label)
        node.clamp = True
        node.interpolation_type = "SMOOTHERSTEP"
        for s, x in zip(list(node.inputs)[:5], (value, a, b, lo, hi)):
            self.feed(s, x)
        return node.outputs[0]

    def luminance(self, input):
        n = self.node("RGBToBW")
        self.feed(n.inputs[0], input)
        return n.outputs[0]

    def channels(self, value):
        n = self.node("SeparateColor")
        self.feed(n.inputs[0], value)
        return list(n.outputs)[:3]

    def vector(self, value, scales):
        return self.vec(value, scales, 0, 0)

    def mottling(self, scale, label, at=None):
        return self.noise(self.p if at is None else at, scale, 0, 0, label)

    @cached_property
    def p(self):
        node = next((n for n in self.tree.nodes if n.type == "NEW_GEOMETRY"), None)
        return (node or self.node("NewGeometry")).outputs["Position"]

    @cached_property
    def course(self):
        n = self.node("UVMap", label="尺寸 · one UV unit = one metre")
        n.uv_map = UV
        return n.outputs[0]

    @cached_property
    def wet(self):
        n = self.tree.nodes.get("Wetness")
        return n.outputs[0] if n else self.value("Wetness", 0, 0)

    @cached_property
    def randomness(self):
        return self.node("ObjectInfo").outputs["Random"]

    def map(self, id, vector, box=False):
        label = id if isinstance(id, str) else " / ".join(id)
        n = self.node("TexImage", label=label)
        n.width = 228
        n.image = self.cache[id]
        if box:
            n.projection = "BOX"
            n.projection_blend = 0.216
        if isinstance(id, str):
            n.extension = "CLIP"
        else:
            self.libraries.add(id[0])
        self.feed(n.inputs[0], vector)
        return n.outputs[0]

    def surface(self, id, measure, box=False):
        if isinstance(measure, (int, float)):
            measure = (measure, measure, measure)
        uv = self.vector(self.p if box else self.course, tuple(1 / s for s in measure))
        return {
            k: self.map((id, k), uv, box)
            for k in ("Diffuse", "Rough", "Displacement", "nor_gl")
            if (id, k) in self.cache
        }

    def detailmap(self, maps, amount=0.446, depth=0.0013, slope=0.48):
        if "nor_gl" in maps:
            node = self.node("NormalMap", label="OpenGL · facet relief")
            node.uv_map = UV
            node.inputs["Strength"].default_value = slope
            self.feed(node.inputs["Color"], maps["nor_gl"])
            self.normal = node.outputs[0]
        self.relief(maps["Displacement"], amount, depth)

    def relief(self, height, amt, depth):
        n = self.node("Bump", label="Relief in metres")
        n.inputs["Strength"].default_value = amt
        n.inputs["Distance"].default_value = depth
        self.feed(n.inputs["Height"], height)
        if self.normal is not None:
            self.feed(n.inputs["Normal"], self.normal)
        self.normal = n.outputs[0]

    def tone(self, maps, id, qty):
        brightness = self.mult(self.luminance(maps["Diffuse"]), 1 / MEAN[id])
        self.toner = self.tint(self.toner, brightness, qty)

    def ceramics(self):
        # Separated from the uneven sand-faced structural brick in other
        # buildings. Chip shape coincides in the pointing and height passes.
        slip = self.key == "redSlip"
        course = (0.204, 0.0615) if slip else (0.2375, 0.06725)
        cols = self.data["kiln"]["columns"]
        rows = self.data["kiln"]["rows"]
        region = self.vector(self.course, (1 / (course[0] * cols), 1 / (course[1] * rows), 1))
        tile = self.node("TexImage", label="釉面 · firing / grout / profile")
        tile.image = self.cache["kiln"]
        self.feed(tile.inputs[0], region)
        clay, lime, height = self.channels(tile.outputs[0])
        # The warm pale inserts form a second population. Grout is muted,
        # especially compared with the smooth cream sills and downstands.
        if slip:
            dark, hot = "70342e", "b47357"
        else:
            dark, hot = "59302e", "9e665b"
        if self.data.get("edition", 0) >= 47:
            # Narrow the spread of firing without flattening the relief.
            clay0 = self.add(0.154, self.mult(clay, 0.619))
            pigment = self.blend(rgb(dark), rgb(hot), clay0)
        else:
            pigment = self.blend(rgb(dark), rgb(hot), clay)
        insert = self.mask(
            clay,
            0.64,
            0.87,
            0,
            0.317 if self.data.get("edition", 0) >= 47 else 0.563,
            "Pale fired inserts",
        )
        pigment = self.blend(pigment, rgb("b27e6a"), insert)
        self.toner = self.blend(pigment, rgb("776766"), self.mult(lime, 0.863))
        maps = self.surface("grey_plaster_02", 0.863)
        self.tone(maps, "grey_plaster_02", 0.382 if self.data.get("edition", 0) >= 47 else 0.444)
        shade = self.mottling(0.392, "Uneven weathering")
        bloom = self.mottling(1.537, "Iron and lime", self.vector(self.p, (1.253, 1.253, 0.291)))
        tone = self.mask(self.add(shade, bloom), 0.648, 1.337, 0.789, 1.132, "Weathered clay")
        self.toner = self.tint(self.toner, tone)
        self.r = self.blend(maps["Rough"], (0.732,) * 3 + (1,), 0.68)
        self.normal = None
        self.detailmap(maps, 0.219, 0.00091, 0.287)
        self.relief(height, 0.635, 0.0049)

    def brick(self):
        if "kiln" in self.data and self.key in ("redBlocks", "redSlip"):
            return self.ceramics()
        # Modern ceramic slips are smaller than the dressed brick. Keep the
        # scans continuous in Z. Neutral joints are recovered from the source
        # diffuse ratio, without drawing a second grid over the photographed one.
        size = (1.174, 1.246, 1) if self.key == "redSlip" else (1.389, 1.459, 1)
        maps = self.surface("red_brick", size)
        raw = maps["Diffuse"]
        red, green, _ = self.channels(raw)
        ratio = self.scalar("DIVIDE", green, self.scalar("MAXIMUM", red, 0.058))
        lime = self.mask(ratio, 0.537, 0.776, 0, 0.814, "Pointing and pale inclusions")
        gains = {
            "brick": (1.28, 0.737, 0.699, 1),
            "brick2": (1.57, 1.098, 0.96, 1),
            "scarlet": (0.917, 0.531, 0.532, 1),
            "redBlocks": (1.237, 0.696, 0.641, 1),
            "redSlip": (1.407, 0.811, 0.659, 1),
        }
        if "kiln" in self.data:
            lime = self.mask(ratio, 0.623, 0.864, 0, 0.24, "Mellow pointing")
            gains0 = {
                "brick": (0.84, 0.627, 0.621, 1),
                "brick2": (1.02, 0.839, 0.801, 1),
                "scarlet": (0.681, 0.489, 0.477, 1),
            }
            fired = self.blend(self.tint(raw, gains0[self.key]), (0.215, 0.079, 0.064, 1), 0.26)
            matrix = self.blend(fired, rgb("93877e"), lime)
        else:
            fired = self.tint(raw, gains[self.key])
            matrix = self.blend(fired, rgb("c1b1a7"), lime)
        variation = self.mottling(0.346, "Firing batches")
        patina = self.mottling(1.08, "Deposits", self.vector(self.p, (0.92, 0.92, 0.277)))
        self.toner = self.tint(
            matrix,
            self.mask(self.add(variation, patina), 0.594, 1.405, 0.688, 1.218, "Patchy oxidation"),
        )
        self.r = self.blend(maps["Rough"], (0.801,) * 3 + (1,), 0.274)
        self.detailmap(maps, 0.314, 0.0035, 0.64)

    def mineral(self):
        tile = next((n for n in self.tree.nodes if n.type == "TEX_BRICK"), None)
        size = (1.802, 1.802, 1)
        if tile:
            self.feed(tile.inputs[0], self.course)
            size = (
                3 * tile.inputs["Brick Width"].default_value,
                2 * tile.inputs["Row Height"].default_value,
                1.0,
            )
        if self.key == "tea_tile":
            id = "grey_roof_tiles_02"
            maps = self.surface(id, 1.51)
            self.toner = tuple(self.m.diffuse_color)
            self.tone(maps, id, 0.86)
            if self.data.get("edition", 0) >= 45:
                self.toner = self.tint(self.toner, (0.927, 0.897, 0.824, 1))
            self.normal = None
            self.detailmap(maps, 0.71, 0.025)
        elif self.key in ("oxideScreen", "oxideEdge"):
            # Irregular fired panel grain. Let the standing edge joints and
            # runoff from actual openings interrupt the broad warm planes.
            id = "grey_plaster_02"
            maps = self.surface(id, 1.372)
            self.tone(maps, id, 0.157)
            self.detailmap(maps, 0.288, 0.00086, 0.26)
        elif self.key in PLASTER:
            id = "grey_plaster_02"
            maps = self.surface(id, 1.347)
            self.tone(
                maps, id, 0.207 if self.key in ("limewash", "honeywash", "chalk", "rosewash") else 0.268
            )
            self.detailmap(maps, 0.27, 0.0013, 0.325)
            if self.data.get("edition", 0) >= 45 and self.key == "honeywash":
                self.toner = self.tint(self.toner, (0.938, 0.943, 0.958, 1))
        elif self.key in (
            "peachstone",
            "rosegranite",
            "hallstone",
            "galleryStone",
            "sandstone",
            "reveal",
            "plinth",
            "greycourse",
        ):
            id = "granite_tile_03"
            maps = self.surface(id, size)
            self.tone(maps, id, 0.46 if self.key != "hallstone" else 0.29)
            self.detailmap(maps, 0.385, 0.0027, 0.42)
        else:
            id = "brushed_concrete_03"
            maps = self.surface(id, 1.815)
            self.tone(maps, id, 0.442)
            self.detailmap(maps, 0.413, 0.0024, 0.428)
        if tile and tile.inputs["Mortar Size"].default_value > 0.0024 and self.key != "tea_tile":
            fac = self.scalar("SUBTRACT", 1, tile.outputs["Fac"])
            self.relief(fac, 0.526, 0.00233)
        self.r = self.blend(self.r, maps["Rough"], 0.418)

    def runoff(self):
        n = self.node("UVMap", label="由窗、檐与金属件计算的水迹")
        n.uv_map = RAIN
        rain, rust, contact = self.channels(self.map("runoff", n.outputs[0]))
        streak = self.mottling(7.97, "Gravity streaks", self.vector(self.p, (1.71, 1.71, 0.102)))
        fine = self.mask(streak, 0.282, 0.675, 0.217, 1.146, "Interrupted edges")
        strength = self.mult(fine, self.add(rain, self.mult(contact, 0.38)))
        self.toner = self.tint(self.toner, (0.259, 0.246, 0.213, 1), self.mult(strength, 0.832))
        self.toner = self.tint(self.toner, (1.037, 0.63, 0.414, 1), self.mult(rust, 0.729))
        # Soil splash and moss sit at the real base, never at each storey.
        xyz = self.node("SeparateXYZ")
        self.feed(xyz.inputs[0], self.p)
        pore = self.mottling(4.68, "Crust and rising damp")
        z = self.add(xyz.outputs[2], self.mult(pore, 0.699))
        tide = self.mask(z, 0.386, 1.371, 0.75, 0, "Rain splash")
        damp = self.mult(tide, self.mask(streak, 0.22, 0.76, 0.292, 0.883, "Sill band"))
        self.toner = self.tint(self.toner, (0.284, 0.319, 0.171, 1), damp)
        self.r = self.blend(
            self.r, (0.395, 0.397, 0.395, 1), self.mult(self.wet, self.add(0.231, damp))
        )

    @cached_property
    def wear(self):
        x, y, u, v = self.data["streetmask"]["bounds"]
        offset = self.node("VectorMath", label="Site origin")
        offset.operation = "SUBTRACT"
        self.feed(offset.inputs[0], self.p)
        offset.inputs[1].default_value = (x, y, 0)
        return self.channels(
            self.map("streetmask", self.vector(offset.outputs[0], (1 / (u - x), 1 / (v - y), 0)))
        )

    def waterfilm(self, scale):
        fine = self.mottling(5.72, "Water rim")
        broad = self.mottling(0.446, "Shallow depressions")
        depth = self.add(broad, self.mult(fine, 0.186))
        wet = self.mult(self.wet, self.mask(depth, 0.501, 0.725, 0.14, scale, "Saturation"))
        self.toner = self.tint(self.toner, (0.319, 0.367, 0.412, 1), wet)
        self.r = self.blend(self.r, (0.068,) * 3 + (1,), wet)
        self.set("Coat Weight", wet)
        self.set("Coat Roughness", 0.052)
        self.set("Coat IOR", 1.334)

    def roadway(self):
        if self.key in ("blackfelt", "roofFelt"):
            maps = self.surface("clean_asphalt", 2.511)
            self.tone(maps, "clean_asphalt", 0.19)
            self.detailmap(maps, 0.35, 0.0014, 0.29)
            return
        clean = self.surface("clean_asphalt", 2.13)
        mix = self.surface("asphalt_07", 2.764)
        if "chips" in self.data:
            from porous import pavement

            return pavement(self, clean, mix)
        edge, tyres, _ = self.wear
        coarse = self.mottling(0.261, "Patches")
        gravel = self.mottling(4.42, "Crushed stone")
        age = self.mask(
            self.add(coarse, self.mult(gravel, 0.349)), 0.498, 0.759, 0.117, 0.918, "Aggregate exposure"
        )
        dark = self.tint(clean["Diffuse"], (1.312, 1.313, 1.353, 1))
        aged = self.tint(mix["Diffuse"], (1.065, 1.399, 1.911, 1))
        base = self.blend(dark, aged, age)
        grime = self.mult(edge, self.add(0.278, self.mult(gravel, 0.972)))
        self.toner = self.blend(base, (0.196, 0.163, 0.094, 1), self.mult(grime, 0.561))
        self.toner = self.tint(self.toner, (0.643, 0.656, 0.707, 1), tyres)
        self.r = self.blend(self.blend(clean["Rough"], mix["Rough"], age), (0.474,) * 3 + (1,), tyres)
        self.detailmap(
            {k: self.blend(clean[k], mix[k], age) for k in ["nor_gl", "Displacement"]},
            0.492,
            0.00267,
            0.483,
        )
        self.waterfilm(1.04)

    def floor(self):
        key = self.key
        if key in ("grass", "greenroof", "soil"):
            dirt = key == "soil"
            id = "park_dirt" if dirt else "grass_ground"
            maps = self.surface(id, 2.93 if dirt else 2.63, box=dirt or key == "greenroof")
            # Secondary scale with a lower contrast and non-integer repeat.
            self.toner = tuple(self.m.diffuse_color)
            self.tone(maps, id, 0.968)
            blotch = self.mottling(0.751, "Mixed growth")
            turf = self.mask(blotch, 0.264, 0.703, 0.571, 1.408, "Patchy cover")
            if self.data.get("edition", 0) >= 49 and not dirt:
                # Broader changes of hue and moisture. Avoid metre-wide acid-green patches.
                blotch = self.mottling(0.146, "Low turf")
                turf = self.mask(blotch, 0.238, 0.714, 0.648, 1.053, "Mown grass")
                self.toner = self.tint(self.toner, (0.781, 0.88, 0.766, 1))
            self.toner = self.tint(self.toner, turf)
            self.toner = self.blend(self.toner, maps["Diffuse"], 0.336 if dirt else 0.196)
            if key == "grass":
                _, _, edge = self.wear
                self.toner = self.blend(self.toner, (0.147, 0.096, 0.035, 1), self.mult(edge, blotch))
            if key == "grass" and self.data.get("edition", 0) >= 65:
                # Variation at handspan and blade scales keeps the carpet
                # between shrubs from reading as a uniform green panel.
                growth = self.mottling(6.811, "Low growth")
                ends = self.mottling(111.43, "Mown tips")
                straw = self.mask(growth, 0.339, 0.712, 0.0, 0.27, "Thin patches")
                pale = self.tint(self.toner, (1.774, 1.083, 0.734, 1))
                self.toner = self.blend(self.toner, pale, straw)
                tone = self.mask(ends, 0.31, 0.687, 0.632, 1.529, "Fine texture")
                self.toner = self.tint(self.toner, tone, 0.641)
                self.toner = self.tint(
                    self.toner, self.mask(growth, 0.296, 0.674, 0.695, 1.226, "Clumping"), 0.792
                )
            self.normal = None
            self.detailmap(maps, 0.565, 0.02, 0.686)
            self.r = self.blend(maps["Rough"], (0.728,) * 3 + (1,), 0.535)
            self.toner = self.tint(self.toner, (0.691, 0.731, 0.625, 1), self.wet)
            return
        if key in ("kerb", "yardstone", "fanGranite", "plazaslab", "granite", "pale", "path", "foot"):
            pavers = key in ("granite", "pale", "path", "foot")
            if key == "kerb":
                maps = self.surface("brushed_concrete_03", 1.634)
                self.tone(maps, "brushed_concrete_03", 0.64)
            else:
                tile = next((n for n in self.tree.nodes if n.type == "TEX_BRICK"), None)
                if tile:
                    u = tile.inputs["Brick Width"].default_value
                    v = tile.inputs["Row Height"].default_value
                    self.feed(tile.inputs[0], self.course)
                    size = (3 * u, 2 * v, 1)
                else:
                    size = (1.8, 1.208, 1) if key != "foot" else (1.941, 0.644, 1)
                maps = self.surface("granite_tile_03", size)
                if pavers:
                    self.toner = tuple(self.m.diffuse_color)
                self.tone(maps, "granite_tile_03", 0.69)
            stains = self.surface("concrete_floor_02", 3.571)
            self.tone(stains, "concrete_floor_02", 0.264)
            self.normal = None
            self.detailmap(maps, 0.616, 0.0048, 0.624)
            self.relief(stains["Displacement"], 0.331, 0.0024)
            self.r = self.blend(stains["Rough"], maps["Rough"], 0.562)
            self.waterfilm(1.0)
        elif key in ("roof", "slate", "rooftile", "roofRepair", "fanPaver", "cycle", "xindaPave"):
            stains = self.surface("concrete_floor_02", 4.375, box=True)
            self.tone(stains, "concrete_floor_02", 0.316 if key != "roof" else 0.502)
            self.relief(stains["Displacement"], 0.365, 0.0027)
            self.r = self.blend(self.r, stains["Rough"], 0.425)

    def wood(self):
        plane = self.surface("bark_platanus", 1.496, box=True)
        camphor = self.surface("japanese_camphor_bark", 1.782, box=True)
        self.toner = self.blend(
            self.tint(plane["Diffuse"], (0.898, 0.853, 0.78, 1)),
            self.tint(camphor["Diffuse"], (0.36, 0.423, 0.451, 1)),
            self.randomness,
        )
        self.r = self.blend(plane["Rough"], camphor["Rough"], self.randomness)
        self.normal = None
        self.relief(
            self.blend(plane["Displacement"], camphor["Displacement"], self.randomness), 0.74, 0.052
        )

    def glass(self):
        p = self.vector(self.p, (1.568, 1.568, 0.074))
        rinse = self.mottling(8.26, "Washed channels", p)
        mist = self.mottling(1.561, "Oxide haze")
        rim = self.mask(
            self.add(mist, self.mult(rinse, 0.52)), 0.674, 1.07, 0.011, 0.437, "Patchy deposit"
        )
        self.r = self.blend(self.r, (0.291,) * 3 + (1,), rim)
        self.set("Coat Roughness", self.add(0.044, self.mult(rim, 0.315)))
        self.toner = self.blend(self.toner, (0.148, 0.144, 0.129, 1), self.mult(rim, 0.354))
        self.relief(rinse, 0.091, 0.00044)
        self.set(
            "Coat Weight", 0.741 if self.key not in ("blinds", "shutter", "smokedTransom") else 0.289
        )

    def metal(self):
        light = self.mottling(93.123, "Oxidised coating")
        patch = self.mottling(1.915, "Chalk and bloom")
        oxide = self.mask(self.add(patch, self.mult(light, 0.353)), 0.777, 1.063, 0, 0.828, "Corrosion")
        steel = self.key in ("zinc", "steel", "silver", "railgrey")
        self.toner = self.tint(
            self.toner, (0.558, 0.313, 0.157, 1) if steel else (0.737, 0.702, 0.624, 1), oxide
        )
        self.r = self.blend(self.r, (0.635,) * 3 + (1,), oxide)
        self.relief(light, 0.149, 0.00026 if steel else 0.00016)
        if self.key == "grilleIron":
            dust = self.mottling(31.94, "Foundry oxide")
            bloom = self.mask(
                self.add(dust, self.mult(light, 0.427)), 0.701, 0.901, 0.023, 0.628, "Iron corrosion"
            )
            speckle = self.mask(light, 0.321, 0.672, 0.482, 1.54, "Cast texture")
            self.toner = self.blend(self.toner, rgb("824632"), bloom)
            self.toner = self.tint(self.toner, speckle, 0.83)
            self.set("Metallic", self.blend(0.714, 0.172, bloom))
            self.relief(light, 0.376, 0.00104)
            self.r = self.blend(self.r, 0.762, bloom)

    def finish(self):
        self.set("Base Color", self.toner)
        self.set("Roughness", self.r)
        if self.normal is not None:
            self.set("Normal", self.normal)
        self.m["finish_layer"] = "Facing · 02" if "kiln" in self.data else "Facing · 01"
        self.m["CC0"] = sorted(self.libraries) if self.libraries else "procedural"
        self.arrange()

    def arrange(self):
        # Sort by longest path to the material output. Prune superseded
        # branches, retain all live lighting sockets and their node names.
        output = next(n for n in self.tree.nodes if n.type == "OUTPUT_MATERIAL")
        rank = {}

        def visit(n, i):
            if rank.get(n, -1) >= i:
                return
            rank[n] = i
            for socket in n.inputs:
                for link in socket.links:
                    visit(link.from_node, i + 1)

        visit(output, 0)
        rows = defaultdict(float)
        for n in list(self.tree.nodes):
            if n not in rank:
                if n.type == "VALUE" and n.name in ("Wetness", "Night light", "Lantern", "Autumn"):
                    continue
                self.tree.nodes.remove(n)
                continue
            col = rank[n]
            n.location = (1310 - col * 278, 442 - rows[col])
            rows[col] += (
                1154
                if n.type == "BSDF_PRINCIPLED"
                else 486
                if n.type in ("TEX_IMAGE", "TEX_NOISE", "TEX_BRICK")
                else 328
                if n.type == "MAP_RANGE"
                else 239
            )


def upgrade(m, cache, data):
    key = m.name
    if key not in RECEIVERS | GROUND | GRANITE | METAL | TREES | GLASS:
        return False
    if not any(n.type == "BSDF_PRINCIPLED" for n in m.node_tree.nodes):
        return False
    layer = Coat(m, cache, data)
    if key in RECEIVERS:
        if key in BRICK:
            layer.brick()
        else:
            layer.mineral()
        layer.runoff()
    elif key in ASPHALT:
        layer.roadway()
    elif key in GLASS:
        layer.glass()
    elif key in METAL:
        layer.metal()
    elif key in TREES:
        layer.wood()
    else:
        layer.floor()
    layer.finish()
    return True
