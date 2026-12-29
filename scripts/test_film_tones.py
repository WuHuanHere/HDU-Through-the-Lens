"""Independent sample-level checks. Run with the external Python from the root."""

import unittest

import numpy as np
from film_tones import inspect, summary


class Tones(unittest.TestCase):
    def test_limited_range(self):
        for stored in (0, 15, 16, 21, 22, 36, 37, 127, 214, 215, 229, 230, 235, 255):
            with self.subTest(stored=stored):
                v = inspect(bytes([stored]) * 480 * 270, (480, 270), 0)
                expanded = (stored - 16) * 255 / 219
                self.assertAlmostEqual(v["mean"], expanded, places=4)
                self.assertEqual(v["below_6_pct"], 100 if expanded < 6 else 0)
                self.assertEqual(v["above_249_pct"], 100 if expanded > 249 else 0)
                self.assertEqual(v["dark_cells"], 576 if expanded < 24 else 0)
                self.assertEqual(v["bright_cells"], 576 if expanded > 231 else 0)

    def test_patch_variation(self):
        im = np.full((540, 960), 105, dtype=np.uint8)
        im[:30, :90] = 16
        im[30:60, :60] = 235
        # Contrasting halves in a single cell. A dark mean alone does not count.
        im[:15, 60:90] = 31
        # A second cell at the edge of the five-code tolerance.
        im[45:60, 30:60] = 230
        result = inspect(im.tobytes(), (960, 540), 56002)
        self.assertEqual(result["dark_cells"], 2)
        self.assertEqual(result["bright_cells"], 2)
        self.assertEqual(result["frame"], 56002)
        self.assertAlmostEqual(result["mean"], (im.mean() - 16) * 255 / 219, places=4)

    def test_first_and_last(self):
        rows = [
            inspect(bytes([x]) * 480 * 270, (480, 270), i)
            for i, x in enumerate((16, 16, 16, 16, 235, 235, 235, 235), 56001)
        ]
        shots = [
            {"name": "A", "first": 56001, "last": 56004},
            {"name": "B", "first": 56005, "last": 56008},
        ]
        table = summary(rows, shots)
        self.assertEqual(table["frames"], 8)
        for row in table["shots"]:
            self.assertEqual(row["pulse"]["excursion"], 0)
        rows[1]["mean"] += 2
        self.assertEqual(
            summary(rows, shots)["shots"][0]["pulse"], {"frame": 56002, "excursion": 2}
        )


if __name__ == "__main__":
    unittest.main()
