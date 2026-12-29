"""Check the plan-side conventions independently of the Blender run."""

import unittest

import building_grid76 as grid
import building_plate76 as sheet
import numpy as np
from shapely import box


class FootprintTests(unittest.TestCase):
    def test_bins_and_north_up_orientation(self):
        pts = grid.interior(box(0, 0, 2, 1))
        heights = np.array([-100000, 1800, 9999, 10000, 24999, 25000, 26500, 26500])
        image, paths = sheet.cells(pts, heights)
        self.assertEqual(image.tolist(), [[3, 4, 4, 4], [1, 2, 2, 3]])
        self.assertEqual(paths[-1], "M1 0h3v1H1Z")
        with self.assertRaises(AssertionError):
            sheet.cells(pts * 2, heights)

    def test_courtyard_is_open(self):
        polygon = box(-1, -1, 2, 2).difference(box(0, 0, 1, 1))
        points = grid.interior(polygon)
        self.assertEqual(points.shape, (32, 2))
        self.assertFalse(np.any(np.all((points > 0) & (points < 1), axis=1)))

    def test_parts_share_an_origin_and_do_not_sample_the_edge(self):
        left = box(-2, 0, 0.25, 1)
        right = box(0.25, 0, 2, 1)
        a = grid.interior(left)
        b = grid.interior(right)
        self.assertTrue(np.all(a[:, 0] < 0.25))
        self.assertTrue(np.all(b[:, 0] > 0.25))
        self.assertEqual((len(a), len(b)), (8, 6))

    def test_an_empty_parcel_cannot_pass_as_verified(self):
        doc = {
            k: {"grid": 2, "hits": 1, "objects": {"main": 1}, "main_bbox_low_m": 0.0}
            for k in range(94)
        }
        self.assertEqual(grid.summary(doc)["grid_points"], 188)
        doc[2]["hits"] = 0
        with self.assertRaises(AssertionError):
            grid.summary(doc)


if __name__ == "__main__":
    unittest.main()
