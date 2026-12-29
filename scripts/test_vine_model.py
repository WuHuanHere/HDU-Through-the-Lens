"""Offline checks of the Wenyi garden before loading the full school in Blender.

Run PYTHONPATH=scripts .geo/bin/python -m unittest test_vine_model at the
project root. No private photos or previous meshes are required.
"""

import hashlib
import itertools
import json
import math
import unittest
from collections import Counter

import numpy as np
import shapely as sh
from fontTools.ttLib import TTFont
from mesh import Kit
from reading_grove import gallery
from site_data import read
from vine_alley import PIT_AT, Verge, build
from vine_bays import BAYS, HALF, HIGH, POST, SLAB, Site, floor, roof
from vine_fit import measurements
from vine_letter import FILE, LABEL, inscription
from vine_paths import samples
from vine_views import viewpoints


class Garden(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        include = {
            "w855691224",
            "n7979233390",
            "w512992124",
            "w331501426",
            "w512992127",
            "w545022595",
            "w587829156",
        }
        cls.items = [o for o in read() if o.uid in include]
        cls.site = Site(cls.items)
        cls.kit = Kit()
        cls.kit.info["edition"] = 73
        gallery(cls.kit, cls.items)
        cls.row = build(cls.kit, cls.items)
        cls.info = cls.kit.info["wenyi_bays"]

    def test_previous_edition(self):
        previous = Kit()
        previous.info["edition"] = 72
        gallery(previous, self.items)
        self.assertNotIn("wenyi_bays", previous.info)
        old = {name for _, name, _, _ in previous.info["objects"]}
        new = {name for _, name, _, _ in self.kit.info["objects"]}
        self.assertIn("文一苑 · 藤廊", old - new)
        self.assertIn("藤廊寄梦 · 凹刻", new - old)
        self.assertFalse(
            any(
                m.startswith("Wenyi · ")
                for *_, mats in previous.info["objects"]
                for m in mats
            )
        )

    def test_anchor(self):
        s = self.site
        axis = next(f for f in self.items if f.uid == "w855691224")
        self.assertEqual(axis["highway"], "corridor")
        p, q, *_, end = axis.g.coords
        seq = self.info["spine"]
        self.assertEqual(len(seq), BAYS + 1)
        self.assertLess(math.dist(p, seq[0]), 1e-9)
        self.assertLess(math.dist(q, seq[-1]), 1e-9)
        self.assertLess(math.dist(end, self.info["return_axis"][-2]), 1e-9)
        self.assertLess(math.dist(s.world(s.cx, s.cy), self.info["centre"]), 1e-9)
        self.assertAlmostEqual(self.info["plaza_overhang"], 2.213, places=3)
        self.assertAlmostEqual(self.info["source_to_model_max_m"], 7.506, places=3)
        self.assertGreater(self.info["marker_to_nearest_pier_m"], 3)
        self.assertEqual(self.kit.info["reading_grove"]["posts"], 68)

    def test_shape(self):
        s = self.site
        sections = [
            s.main,
            s.arm,
            s.entrance,
            s.upper,
            s.board,
            *s.links,
            s.east_join,
            *s.treads,
        ]
        self.assertTrue(all(g.is_valid and g.area > 0.6 for g in sections))
        for a, b in itertools.combinations(sections, 2):
            self.assertLess(a.intersection(b).area, 1e-7)
        self.assertLess(abs(sum(q.area for q in sections) - s.features.area), 1e-7)
        self.assertEqual(len(sh.get_parts(s.features.buffer(0.0001))), 1)
        self.assertEqual(len(s.openings), 3)
        self.assertGreater(s.arm.distance(sh.Point(s.cx, s.cy)), 2.1)

    def test_observed_proportions(self):
        a = measurements()
        ref = a["axis"]
        self.assertLess(ref["median_held_out_px"], 4.5)
        self.assertLess(abs(ref["pitch_over_span"] - self.site.step / (2 * HALF)), 0.04)
        self.assertLess(abs(ref["white_shaft_over_span"] - 2.184 / (2 * HALF)), 0.02)
        self.assertLess(abs(ref["width_over_span"] - POST / (2 * HALF)), 0.01)
        self.assertLess(abs(a["east"]["frontage_fraction"][1] - 2.576 / 6.43), 0.016)
        self.assertTrue(1.1 < a["south"]["connection_over_camera_height"] < 1.3)

    def test_profile(self):
        meta = self.info
        self.assertEqual(
            list(np.round(np.diff(sorted(set(meta["floor"]))), 5)), [0.128] * 4
        )
        self.assertEqual(len(meta["stairs"]), 2)
        for stair in meta["stairs"]:
            self.assertEqual(len(stair), 5)
            self.assertTrue(np.allclose(np.diff([SLAB, *[p[2] for p in stair]]), 0.168))
            self.assertAlmostEqual(stair[-1][2], HIGH)
        self.assertAlmostEqual(HIGH - floor(BAYS), 0.169)
        for stair in (meta["outer_steps"], *meta["stairs"]):
            self.assertLess(max(np.diff([p[2] for p in stair])), 0.17)

    def test_road(self):
        row = self.row
        self.assertIsInstance(row, Verge)
        self.assertEqual(self.info["alley"]["surface"], "concrete")
        self.assertEqual(len(row.sockets), 10)
        self.assertGreater(self.info["alley"]["clear_width"], 1.25)
        for i, q in enumerate(row.sockets):
            self.assertTrue(row.plan.contains(q))
            self.assertLess(
                math.dist(q.centroid.coords[0], (row.positions[i], PIT_AT)), 1e-8
            )
        self.assertLess(row.cement.intersection(row.walk).area, 4.0)
        self.assertFalse(row.walk.intersects(self.site.transform(self.site.features)))

    def test_reserve_and_pavement(self):
        from vine_paving import join_paths, remove_reserve

        lane = self.site.line.buffer(2.75, quad_segs=4)
        outside = sh.box(300, 301, 324, 310)
        deck = sh.MultiPolygon([outside, sh.set_precision(lane, 0.01)])
        result = remove_reserve(deck, lane)
        self.assertEqual(result.area, outside.area)
        self.assertFalse(result.intersects(lane))
        self.assertEqual(result.geoms[0].wkb, outside.wkb)
        apron = sh.box(0, 0, 4, 5)
        joined = join_paths(sh.MultiPolygon([outside, sh.box(3, 0, 6, 3)]), apron)
        self.assertEqual(joined.area - outside.area, 26)
        self.assertEqual(joined.geoms[0].wkb, outside.wkb)
        with self.assertRaises(AssertionError):
            remove_reserve(sh.MultiPolygon([outside, lane.buffer(1.53)]), lane)

    def test_tables_and_access(self):
        tables = self.info["tables"]
        self.assertEqual(len(tables), 6)
        for x, y, z in tables:
            self.assertEqual(z, HIGH)
            u, v = self.site.local(x, y)
            # Include both seats and leave room for the north guard rail.
            extent = sh.box(u - 0.748, v - 0.838, u + 0.748, v + 0.838)
            self.assertTrue(self.site.upper.buffer(-0.222).contains(extent))
        for a, b in itertools.pairwise(tables):
            self.assertGreater(math.dist(a, b) - 2 * 0.748, 1.0)
        eyes = {k: p for k, p, *_ in viewpoints(self.info)}
        self.assertGreater(
            min(math.dist(eyes["VinePlatform"][:2], q[:2]) for q in tables), 1.05
        )
        self.assertGreater(min(abs(self.row.hump - t) for t in self.row.positions), 2.8)

    def test_perennial_wood(self):
        names = {k for group, k, *_ in self.kit.info["objects"] if group == "MASTER"}
        parts = [r for r in self.kit.info["instances"] if r[1].startswith("Twining · ")]
        variants = {r[1] for r in parts}
        self.assertTrue(variants.issubset(names))
        self.assertEqual({r[-1]["bay"] for r in parts}, set(range(BAYS)))
        self.assertEqual(len(variants), 5)

    def test_both_planters(self):
        beds = Counter()
        site = self.site
        for _, key, p, scale, _, tags in self.kit.info["instances"]:
            sign = tags.get("wenyi_border")
            if not sign:
                continue
            beds[sign] += 1
            self.assertTrue(key.startswith("Grass · 麦冬"))
            u, v = site.local(*p[:2])
            reach = 0.125 * max(scale[:2])
            near = site.cy + 3.215 * sign
            width = 0.556 if sign < 0 else 1.349
            self.assertTrue(site.stairs + reach < u < site.cx + 0.732 - reach)
            self.assertTrue(0.116 + reach < sign * (v - near) < width - 0.116 - reach)
            self.assertAlmostEqual(p[2], 0.558)
        self.assertEqual(beds, {-1: 6, 1: 18})

    def test_leaf_clearance(self):
        """Use exported geometry and world placements at both sides of the bend."""
        from vine_bays import CANOPY
        from vine_roof import Roof

        levels = self.info["return_floor"]
        roof_skin = Roof(self.site, lambda i: levels[min(i, len(levels) - 1)])
        vertices = {
            key: self.kit.data[f"v{n}"].astype(float)
            for n, (group, key, *_) in enumerate(self.kit.info["objects"])
            if group == "MASTER"
        }
        counts = Counter()
        checked = Counter()
        for group, key, p, scale, angle, _ in self.kit.info["instances"]:
            if group != CANOPY:
                continue
            kind = key.split()[0]
            counts[kind] += 1
            counts["raised"] += int("raised" in key)
            # Apply world transform first, then resolve back into the site's
            # frame independently of Roof.train's relative-angle calculation.
            x, y, z = (vertices[key] * scale).T
            xw = x * math.cos(angle) - y * math.sin(angle) + p[0]
            yw = y * math.cos(angle) + x * math.sin(angle) + p[1]
            u, v = self.site.local(xw, yw)
            points = np.column_stack((u, v, z + p[2]))
            heights = roof_skin.height(points)
            on_panel = heights > 0
            if np.any(on_panel):
                checked[kind] += 1
                gap = points[:, 2] - heights
                self.assertGreaterEqual(gap[on_panel].min(), 0.0249, (key, p))
        audit = self.info["supports"]
        self.assertGreater(checked["Twining"], 0)
        self.assertGreater(checked["Wisteria"], 60)
        self.assertEqual(counts["Wisteria"], self.kit.info["reading_grove"]["vines"])
        self.assertEqual(counts["Twining"] + counts["Wisteria"], audit["sprays"])
        self.assertEqual(counts["raised"], audit["raised"])
        self.assertLessEqual(audit["peak_m"], 0.204)

    def test_scattered_leaves(self):
        index, record = next(
            (n, r)
            for n, r in enumerate(self.kit.info["objects"])
            if r[1] == "石阶边 · 少量散叶"
        )
        points = self.kit.data[f"v{index}"].reshape(-1, 21, 3)
        self.assertEqual(len(record[3]), 3)
        self.assertGreater(len(points), 250)
        self.assertEqual(self.kit.data[f"f{index}"].size, len(points) * 12)
        # Each twisted leaflet touches down at its spine and has bent tips.
        ground = points[:, :, 2].min(axis=1)
        levels = np.asarray([*self.info["floor"], HIGH, self.info["south_walk"][0][2]])
        dz = ground[:, None] - levels[None, :]
        gap = dz[np.arange(len(points)), np.abs(dz).argmin(axis=1)]
        np.testing.assert_allclose(gap, 0.0008, atol=2e-6)
        self.assertGreater((points[:, (1, 19), 2] - ground[:, None]).min(), 0.002)

    def test_roof_closed_and_outward(self):
        kit = Kit()
        with kit.mesh("beam", "beam") as b:
            roof(b, (0, 0, 0), 0)
        pts = kit.data["v0"].astype("float64")
        idx = kit.data["i0"]
        edges = Counter()
        volume = 0.0
        for face in np.split(idx, kit.data["o0"][1:]):
            for u, v in itertools.pairwise([*face, face[0]]):
                edges[(u, v)] += 1
            for u, v in itertools.pairwise(face[1:]):
                volume += np.dot(pts[face[0]], np.cross(pts[u], pts[v])) / 6
        self.assertTrue(all(edges[u, v] == edges[v, u] == 1 for u, v in edges))
        self.assertGreater(volume, 0.17)
        self.assertLess(volume, 0.29)

    def test_engraving(self):
        self.assertEqual(
            hashlib.sha256(FILE.read_bytes()).hexdigest(),
            "894289ed18b44becfaf86643c2f8634b8bab872e5667fe1da11dd007c71eebfc",
        )
        with TTFont(FILE) as face:
            self.assertEqual(set(map(chr, face.getBestCmap())), set(LABEL + " "))
        g = inscription()
        self.assertTrue(g.is_valid)
        # Components and closed counters in 梦 寄 廊 藤, from the left.
        windows = itertools.pairwise((-1, -0.34, 0.05, 0.42, 1))
        counts = []
        for lo, hi in windows:
            parts = sh.get_parts(g.intersection(sh.box(lo, -0.34, hi, 0.34)))
            counts.append((len(parts), sum(len(p.interiors) for p in parts)))
        self.assertEqual(counts, [(4, 0), (3, 1), (3, 4), (2, 5)])
        self.assertTrue(sh.box(-1, -0.34, 1, 0.34).contains(g))
        k, record = next(
            (i, row)
            for i, row in enumerate(self.kit.info["objects"])
            if row[1] == "藤廊寄梦 · 凹刻"
        )
        self.assertEqual(record[2]["reading"], LABEL)
        self.assertEqual(record[2]["order"], "right to left")
        # Plane separations must survive float32 export at the real world position.
        v, i, o, f = (self.kit.data[t + str(k)] for t in "viof")
        local = np.array([(*self.site.local(x, y), z) for x, y, z in v.astype(float)])
        normal = np.array(
            [
                0.795 - 0.629,
                0,
                self.site.cx + 0.826 - 0.139 - (self.site.stairs + 0.123),
            ]
        )
        planes = {}
        for key in ("cut", "field"):
            vertices = i[o[f == record[3].index("Wenyi · " + key)]]
            levels = local[vertices] @ (normal / np.linalg.norm(normal))
            self.assertLess(np.ptp(levels), 0.0001)
            planes[key] = np.median(levels)
        self.assertAlmostEqual(planes["field"] - planes["cut"], 0.005, places=4)

    def test_export_and_walk(self):
        self.assertTrue(
            all(
                a.dtype.kind in "fiu" and np.isfinite(a).all()
                for a in self.kit.data.values()
            )
        )
        saved = json.loads(json.dumps(self.info, allow_nan=False))
        lines = list(samples(saved))
        self.assertEqual(len(lines), 12640)
        self.assertEqual(len({q[0] for q in lines}), 20)
        self.assertTrue(
            all(
                -88 < x < 17 and 752 < y < 800 and 0.089 < z < 1.0
                for _, x, y, z in lines
            )
        )

    def test_observers(self):
        views = list(viewpoints(self.info))
        self.assertEqual(len({k for k, *_ in views}), 6)
        self.assertEqual(sum(row[-1] for row in views), 3)
        for name, p, aim, focal, _ in views:
            self.assertTrue(14 < focal < 44 and 1.42 < p[2] < 2.92)
            self.assertGreater(math.dist(p, aim), 3)
            self.assertGreater(
                min(math.dist(p[:2], node) for node in self.info["spine"]), 0.36
            )
            self.assertGreater(
                min(
                    math.dist(p[:2], node[:2]) for node in self.info["alley"]["sockets"]
                ),
                0.44,
            )


if __name__ == "__main__":
    unittest.main()
