"""Projection, height separation and daylight transfer on known geometry."""

import base64
import unittest

import numpy as np
from roam_ambient import checked, compiled, pack, soft


class LightTiles(unittest.TestCase):
    def test_height_filter_never_treats_a_stair_as_a_single_plane(self):
        stair = np.zeros((5, 5, 3), "u1")
        stair[..., :2] = 224
        stair[..., 2] = np.array([41, 41, 63, 85, 85])
        stair[:, 2, :2] = 0
        stair[3, 2, 2] = 0  # a genuine gap
        np.testing.assert_array_equal(soft(stair), stair)
        # A slight variation within a single paving slab should be smoothed.
        stair[..., 2] = 41
        stair[:, 2, 2] = 42
        np.testing.assert_array_less(0, soft(stair)[:, 2, :2])

    def test_banding_and_plane_order(self):
        rng = np.random.default_rng(20)
        tile = rng.integers(0, 256, (288, 16, 3), "u1")
        tile[..., 2] = 41
        tile[::67, :, 2] = 0
        blob, row = pack(tile)
        shape = [0, 0, 4, 72, 4, 48]
        planes = checked(blob, shape, row)
        np.testing.assert_array_equal(planes, soft(tile).transpose(2, 0, 1))
        self.assertTrue(np.all(planes[:, ::67] == 0))
        tail = base64.b64encode(base64.b64decode(blob) + b"tail")
        for invalid, test in (
            (tail, dict(row, bytes=row["bytes"] + 4)),
            (blob, dict(row, sha256="0" * 64)),
            (blob, dict(row, covered=0)),
            (blob, dict(row, mean_sun_blocked=-1)),
        ):
            with self.assertRaises(AssertionError):
                checked(invalid, shape, test)

    def test_single_cell(self):
        np.testing.assert_array_equal(
            soft(np.array([[[0, 255, 41]]], "u1")), [[[0, 252, 41]]]
        )


class GroundProjection(unittest.TestCase):
    def test_known_sun_sky_water_and_crossing(self):
        with compiled(2) as field:

            def rectangle(x, y, w, h, z, slot):
                vertices = np.array([[0, 0, 0], [w, 0, 0], [w, h, 0], [0, h, 0]], "f")
                faces = np.array([[0, 1, 2], [2, 3, 0]], "u4")
                mesh = field.mesh(vertices, faces, np.full(2, slot, "u2"), False)
                pose = np.eye(4, dtype="f")
                pose[:3, 3] = (x, y, z)
                field.put(mesh, pose)

            codes = np.array([0, 4, 2, 1], "u1")
            sky = [0, 0, 1]
            survey = [-8, -4, 16, 8, 4, 96]
            rectangle(-8, -4, 15, 8, 0, 0)
            rectangle(-8, -4, 4, 8, 2, 0)
            rectangle(-4, -4, 2, 8, 2, 1)
            rectangle(-2, -4, 2, 8, 2, 3)
            rectangle(1, -4, 2, 8, 0.25, 0)
            rectangle(5, -4, 2, 8, 0.125, 2)
            with self.assertRaises(ValueError):
                field.block(codes, sky, 0.01, survey, 0, 32)
            field.ready()
            tile = field.block(codes, sky, 0.01, survey, 0, 32)
            self.assertEqual(tile.shape, (32, 64, 3))
            self.assertTrue(np.all(tile[:, :16, 1] == 255))
            self.assertTrue(np.all(tile[:, 16:24, 1] == 232))
            self.assertTrue(np.all(tile[:, 24:32, 1] == 196))
            self.assertTrue(np.all(tile[:, 34:51, 1] == 0))
            self.assertTrue(np.all(tile[:, :36, 2] == 41))
            self.assertTrue(np.all(tile[:, 36:44, 2] == 73))
            self.assertTrue(np.all(tile[:, 52:] == 0))
            self.assertGreater(tile[15, 8, 0], tile[15, 48, 0] + 40)
            # A new strip does not change the pseudo-random rotation.
            for offset, size in ((0, 1), (2, 29), (13, 4)):
                part = field.block(codes, sky, 0.01, survey, offset, size)
                np.testing.assert_array_equal(tile[offset : offset + size], part)
            # Sending light from the negative x direction casts a shadow
            # from the 25 cm step onto the ground immediately to its east.
            oblique = field.block(codes, [-0.8, 0, 0.6], 0.01, survey, 0, 32)
            self.assertGreater(oblique[15, 44, 1], 240)
            self.assertEqual(oblique[15, 46, 1], 0)
            for ray, offset, count in (([0, 1, -1], 0, 1), (sky, -1, 2), (sky, 31, 2)):
                with self.assertRaises(ValueError):
                    field.block(codes, ray, 0.01, survey, offset, count)
            with self.assertRaises(ValueError):
                field.block(codes[:, None], sky, 0.01, survey, 2, 1)


if __name__ == "__main__":
    unittest.main()
