"""Assembly-independent checks for the stone entry and stair landing."""

import json
import unittest
from collections import Counter
from itertools import pairwise
from math import cos, hypot, sin
from pathlib import Path
from random import Random

import numpy as np
from library_porch import (
    APEX,
    ASHLAR,
    BRACKET,
    DOORS,
    HEAD,
    LAMPS,
    LANTERN,
    LEVEL,
    MOUTH,
    REVEAL,
    RIM,
    SILL,
    C,
    flights,
    lights_over_doors,
    reveal_band,
    squares,
    stair_approach,
)
from mesh import Builder, Kit
from shapely import LineString, Point, Polygon, box, union_all
from stacks import front_wall, vestibule


class SouthEntry(unittest.TestCase):
    def test_reading_bays_and_luminaires(self):
        from library_gallery import CLOSED

        kit = Kit()
        kit.info["edition"] = 74
        front_wall(kit, Random(11))
        vestibule(kit)
        fixtures = kit.info["reading_lamps"]
        self.assertEqual(
            Counter(key for key, *_ in fixtures),
            {"shelf": 63, "porch": 21, "foyer": 5},
        )
        self.assertEqual(len({tuple(p) for _, p, *_ in fixtures}), len(fixtures))
        rooms = kit.info["reading_rooms"]
        self.assertEqual(len(rooms), 18)
        self.assertEqual({(j, sign) for j, sign, *_, n in rooms if n == 0}, CLOSED)
        for j, _, _, count, covered, total in rooms:
            self.assertLessEqual(covered, count)
            self.assertGreaterEqual(covered, 0)
            self.assertIn(total, (0, 4 if j >= 7 else 5))
        for name, (x, y, z), _, angle, span in fixtures:
            if name != "shelf":
                continue

            # Compare with the local tangent inferred by finite differences.
            def facade(p):
                return 528.26 - 3.84 * ((p - 3) / 22.43) ** 2

            slope = (facade(x + 0.2) - facade(x - 0.2)) / 0.4
            self.assertAlmostEqual(sin(angle) / cos(angle), slope)
            self.assertTrue(1.6 < y - facade(x) < 1.65)
            self.assertTrue(17.6 < z < 51.7)
            self.assertTrue(1.32 < span < 2.13)

    def test_arc_courses_across_triangle_boundaries(self):
        from rain_marks import read_faces

        kit = Kit()
        kit.info["edition"] = 74
        front_wall(kit, Random(19))
        read_faces(kit)
        (index,) = (
            str(i)
            for i, (_, _, tags, _) in enumerate(kit.info["objects"])
            if tags.get("arc_courses")
        )
        xyz = kit.data["v" + index][kit.data["i" + index]]
        uv = kit.data["course" + index]
        z = xyz[:, 2]
        self.assertGreater(z.max(), 57.1)
        self.assertGreater(kit.info["stack_loops"], 8000)
        # Numerically integrate a finely stepped curve in metre space.
        grid = np.linspace(-22.43, 22.43, 10001)
        spine = np.c_[grid, 528.26 - 3.84 * (grid / 22.43) ** 2]
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(spine, axis=0), axis=1))]
        target = np.interp(xyz[:, 0] - 3, grid, u - u[5000]) + 0.538
        good = (abs(uv[:, 0] - target) < 0.00001) & (
            abs(uv[:, 1] - (z - 16.61 + 0.784)) < 0.00001
        )
        self.assertGreaterEqual(np.count_nonzero(good), kit.info["stack_loops"])
        self.assertGreater(np.count_nonzero(good & (z > 57.1)), 100)

    def test_plaza_reaches_the_whole_curve(self):
        apron = stair_approach()
        first, lip = flights()[0][0]
        self.assertTrue(apron.is_valid)
        self.assertLess(lip.difference(apron.buffer(1e-7)).length, 1e-6)
        self.assertLess(first.intersection(apron).area, 0.5 * first.area)
        # Check both end folds as well as the centre of the curve.
        for i in range(401):
            p = lip.interpolate(i / 400, normalized=True)
            self.assertTrue(apron.contains(Point(p.x, p.y - 0.05)))

    def test_landing_and_treads(self):
        runs = flights()
        self.assertEqual([len(run) for run in runs], [13, 13])
        shapes = [q for run in runs for q, _ in run]
        self.assertTrue(all(q.is_valid and q.area > 0.01 for q in shapes))
        total = union_all(shapes)
        self.assertAlmostEqual(total.area, sum(q.area for q in shapes), places=7)
        for a, b in pairwise(shapes):
            self.assertGreater(a.intersection(b).length, 25.5)
        for dx in np.linspace(-12.9, 12.9, 35):
            lane = LineString([(C + dx, APEX + 0.01), (C + dx, SILL + 0.55)])
            self.assertLess(lane.difference(total).length, 1e-8)

    def test_closed_daylight_openings(self):
        panes = [box(a, lo, b, hi) for a, b, lo, hi in lights_over_doors()]
        for centre, w in DOORS:
            panes.append(box(centre - w / 2, LEVEL, centre + w / 2, LEVEL + 2.66))
        self.assertTrue(all(x.area > 0.01 for x in panes))
        shell = union_all(panes)
        self.assertAlmostEqual(shell.area, sum(p.area for p in panes), places=7)
        self.assertAlmostEqual(
            shell.symmetric_difference(box(-MOUTH, LEVEL, MOUTH, HEAD)).area, 0
        )

    def test_light_pads(self):
        k = Kit()
        k.info["lights"] = []
        for x in (-25, 29, 93):
            k.instance("Street", "Twin light", (x, 497, 0))
            k.info["lights"].append([x, 497, 7])
        k.instance("tree", "Tree 0", (*LAMPS["west_inner"], 0))
        obstacle = Point(*LAMPS["east_outer"]).buffer(0.73)
        court = box(-26, 511, 32, 520)
        squares(k, obstacle, court, Polygon(), Polygon())
        poles = [row for row in k.info["instances"] if row[1] == LANTERN]
        self.assertEqual({row[5]["mast"] for row in poles}, set(LAMPS))
        self.assertEqual(sum(row[1] == "Twin light" for row in k.info["instances"]), 1)
        self.assertEqual(k.info["lights"][0], [93, 497, 7])
        self.assertEqual(len(k.info["lights"]), 5)
        for _, _, (x, y, z), _, angle, attrs in poles:
            self.assertGreaterEqual(Point(x, y).distance(obstacle), 0.423)
            self.assertGreaterEqual(
                Point(x, y).distance(Point(*LAMPS["west_inner"])), 1.84
            )
            inside = attrs["mast"].endswith("_inner")
            self.assertEqual(court.covers(Point(x, y)), inside)
            self.assertGreaterEqual(court.boundary.distance(Point(x, y)), 0.423)
            self.assertIn([x, y, z + BRACKET - 0.6], k.info["lights"])
            self.assertEqual(z, 0.099 if inside else 0)
            self.assertAlmostEqual((C - x) * cos(angle) + (518 - y) * sin(angle), 0)
            self.assertAlmostEqual(
                (x - C) * sin(angle) + (518 - y) * cos(angle), hypot(C - x, 518 - y)
            )

    def test_oculus(self):
        metadata = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "data/metadata/library-porch-study.json"
            ).read_text()
        )
        record = metadata["reveal"]
        self.assertEqual(record["splayed"]["setback_radius_m"], list(map(list, REVEAL)))
        self.assertLess(
            record["splayed"]["additional_rms_px"],
            record["straight_pilot"]["additional_rms_px"],
        )
        self.assertIn(str(RIM), metadata["rim_model_comparison"])
        for start, end in pairwise(REVEAL):
            for backing in [False, True]:
                b = Builder(None, "stone", "inner", {})
                reveal_band(b, [i * 0.031 for i in range(7)], start, end, backing)
                edges = Counter()
                volume = 0
                for lo, hi in pairwise([*b.off, len(b.i)]):
                    loop = b.i[lo:hi]
                    edges.update(pairwise([*loop, loop[0]]))
                    a, c, d, e = np.array(b.v)[loop]
                    volume += a @ (np.cross(c, d) + np.cross(d, e)) / 6
                self.assertGreater(volume, 0)
                self.assertTrue(
                    all(
                        count == 1 and edges[v, u] == 1
                        for (u, v), count in edges.items()
                    )
                )

    def test_legacy_and_new(self):
        counts = {}
        for e in (72, 73, 74):
            k = Kit()
            k.info["edition"] = e
            front_wall(k, Random(11))
            vestibule(k)
            for name, array in k.data.items():
                self.assertFalse(array.dtype.hasobject, name)
                self.assertTrue(np.isfinite(array).all(), name)
            meshes = k.info["objects"]
            mats = {m for g, t, p, material in meshes for m in material}
            self.assertEqual(ASHLAR in mats, e >= 74)
            self.assertEqual("classGlass" in mats, e >= 74)
            counts[e] = len(meshes)
        self.assertEqual(counts[72], counts[73])
        self.assertGreater(counts[74], counts[73])
