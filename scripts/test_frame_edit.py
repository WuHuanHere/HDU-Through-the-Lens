"""Exercise the standalone PNG edit without requiring Blender or media."""

import copy
import unittest
from pathlib import Path

import axis_shade
import frame_edit as edit
import numpy as np
import shadow_track


class RGBTimeline(unittest.TestCase):
    def setUp(self):
        self.base = {"post_source": "renders/xiasha76-post-1920", "post": []}
        self.detail = {"shots": {}, "packets": {"changed": 0}}
        for n, item in enumerate(edit.SHOTS, 1):
            a, b = item["first"], item["last"]
            self.base["post"].append(
                {"name": item["name"], "frames": b - a + 1, "receipt_sha256": "base"}
            )
            if n not in (13, 15, 18):
                continue
            self.detail["packets"]["changed"] += b - a + 1
            self.detail["shots"][str(n)] = {
                "frames": [a, b],
                "fixed_shadow_gain": edit.GAIN.get(n),
                "shot": item["name"],
                "post": f"renders/xiasha76-resolve-1920/d{n}-quarter/post",
                "kernel": "quarter",
                "png": {"checks": {f"post/{a}-{b}.json": "new"}},
            }

    def test_sharing_and_controls(self):
        rows = edit.selection(self.base, self.detail)
        self.assertEqual(len(rows), 21)
        self.assertEqual([n for n, *_, s in rows if s == "new"], [13, 15, 18])
        main, off = edit.anchors(rows)
        # The darkest point of D08 is already the tail sample of that cut.
        self.assertEqual((len(main), len(off)), (64, 7))
        self.assertEqual(main[56816], (8, Path(self.base["post_source"])))
        self.assertEqual(off[57437], (15, Path(self.detail["shots"]["15"]["post"])))
        self.assertEqual({n for n, _ in off.values()}, {8, 15})
        self.assertEqual(set(main), set(main) | set(off))

    def test_reject_wrong_media(self):
        for field, value in (
            ("frames", [57153, 57310]),
            ("kernel", "../tent"),
            ("post", "renders/xiasha76-post-1920"),
            ("fixed_shadow_gain", 0.8),
            ("shot", "D18 Lake"),
        ):
            with self.subTest(field=field), self.assertRaises(AssertionError):
                data = copy.deepcopy(self.detail)
                data["shots"]["13"][field] = value
                edit.selection(self.base, data)
        with self.assertRaises(AssertionError):
            self.detail["packets"]["changed"] -= 1
            edit.selection(self.base, self.detail)

    def test_continuous_taper_against_integer_release(self):
        self.assertEqual(edit.GAIN, axis_shade.GAINS)
        self.assertAlmostEqual(sum(shadow_track.COEFFICIENTS), 1.0)
        source = np.arange(0, 255.01, 0.01)
        for n, gain in edit.GAIN.items():
            rgb = (
                source
                + gain
                * source
                * np.maximum(0, 1 - source / (255 * shadow_track.KNEE)) ** 3
            )
            self.assertTrue(np.all(np.diff(rgb) > 0))
            self.assertEqual(rgb[0], 0)
            self.assertTrue(np.array_equal(source[source >= 46], rgb[source >= 46]))
            old = axis_shade.table(n)[np.rint(16 + 219 * source / 255).astype(int)]
            new = np.rint(16 + 219 * rgb / 255)
            self.assertLessEqual(np.abs(new - old).max(), 1)


if __name__ == "__main__":
    unittest.main()
