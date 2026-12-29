"""Numerical checks for fitted bags and independent landing gestures."""

import unittest
from collections import Counter
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from mesh import Builder, Kit
from pack_webbing import crossing, install


class Webbing(unittest.TestCase):
    def test_ray(self):
        v = np.array(
            [
                [x, y, z]
                for y in (-0.4, 0.17, 0.38)
                for x, z in [(-1, -1), (1, -1), (0, 1)]
            ]
        )
        tri = np.arange(9).reshape(-1, 3)
        origin = np.array([0, 0, 0])
        for sign, d in [(1, 0.38), (-1, 0.4)]:
            self.assertAlmostEqual(crossing(v, tri, origin, np.array([0, sign, 0])), d)
        with self.assertRaises(ValueError):
            crossing(v, tri, origin, np.array([0, 0, 1]))

    def test_buckle_bars_do_not_break_the_belt(self):
        # A pre-fitted synthetic strap with 15 eight-point cross sections.
        figure = SimpleNamespace(
            webbing={
                1: (
                    np.linspace((0.1, 0, 0.1), (0.1, 0.2, 0.69), 15),
                    np.tile([1, 0, 0], (15, 1)),
                )
            }
        )

        b = Builder(None, "test", "strap", {})
        install(b, figure, 1, None, "Blue")
        faces = [b.i[i:j] for i, j in pairwise([*b.off, len(b.i)])]
        edges = Counter()
        for face in faces:
            edges.update(pairwise([*face, face[0]]))
        self.assertTrue(all(x == 1 for x in edges.values()))
        exposed = {edge for edge in edges if edge[::-1] not in edges}
        self.assertEqual(len(exposed), 16)
        self.assertEqual(set(b.i), set(range(len(b.v))))
        self.assertTrue(all(u < 8 or u >= len(b.v) - 8 for u, v in exposed))

    @unittest.skipUnless(
        Path("assets/cache/cast/base.obj").is_file(), "CC0 wardrobe not installed"
    )
    def test_all_sizes_and_motion(self):
        from body_motion import walking
        from library_visitors import visitors
        from student_kit import Character
        from student_mesh import CLOSET, Figure

        for i, fit in enumerate(CLOSET):
            if not fit.bag:
                continue
            fig = Figure(fit)
            old = Character(fig, pack=True)
            new = Character(fig, pack=True, tailored=True)
            before = old.shape(walking(fig, i / 8))
            poses = np.array(
                [new.shape(walking(fig, i / 8 + j / 24)) for j in range(25)]
            )
            self.assertTrue(np.isfinite(poses).all())
            np.testing.assert_array_equal(
                before[: len(fig.coords)], poses[0, : len(fig.coords)]
            )
            np.testing.assert_allclose(poses[0], poses[-1], atol=1e-6)
            self.assertEqual(len(fig.webbing), 2)
            for belt, _ in fig.webbing.values():
                self.assertTrue(
                    np.all(np.linalg.norm(np.diff(belt, axis=0), axis=1) > 0.014)
                )
        k = Kit()
        visitors(k)
        self.assertEqual(len(k.info["instances"]), 6)
        for i, (_, _, _, _, _, props) in enumerate(k.info["instances"]):
            base = k.data["v" + str(i)]
            motion = k.data[props["attention"]]
            self.assertEqual(base.shape, motion.shape)
            self.assertGreater(len(base), 12000)
            self.assertTrue(np.isfinite(motion).all())
            grounded = base[:, 2] < 0.1
            np.testing.assert_allclose(base[grounded], motion[grounded], atol=0.0003)
