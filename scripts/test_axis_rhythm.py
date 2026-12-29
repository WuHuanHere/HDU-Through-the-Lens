"""The rhythm ruler is an inspection tool, never a source of new cut positions."""

import copy
import unittest

import axis_rhythm as rhythm
import numpy as np
from campus_edit import FIRST, LAST, LAUNCH


class RhythmTests(unittest.TestCase):
    def test_entire_edit_and_anchors(self):
        beats = list(rhythm.timeline())
        self.assertEqual([f for f, _, _ in beats], list(range(FIRST, LAST + 1, 12)))
        self.assertEqual(sum(cut for _, _, cut in beats), 21)
        self.assertEqual(beats[96], (57153, "D13", True))
        self.assertEqual(beats[103], (57237, "D13", False))
        self.assertEqual(beats[112], (57345, "D14", True))
        self.assertEqual(beats[141], (LAUNCH, "D17", False))
        self.assertEqual(beats[152], (57825, "D18", True))

    def test_stereo_rms(self):
        zero = np.zeros((24000, 2), dtype="<i2")
        self.assertEqual(rhythm.level(zero), -200)
        zero[:, 0] = 16384
        self.assertEqual(rhythm.level(zero), -9.03)
        zero[:, 1] = -16384
        self.assertEqual(rhythm.level(zero), -6.02)
        with self.assertRaises(ValueError):
            rhythm.level(zero[:-1])

    def test_reject_changed_cut_or_impossible_signal(self):
        rows = [
            {
                "frame": f,
                "shot": shot,
                "sec": (f - FIRST) / 24,
                "dbfs": -12,
                "coverage": 91,
                "median_speed": [0.25, 1.32],
                "light": 30,
            }
            for f, shot, _ in rhythm.timeline()
        ]
        self.assertEqual(len(rhythm.validate(rows)), 192)
        for patch in (
            {"frame": 57154},
            {"shot": "D12"},
            {"coverage": 0},
            {"median_speed": [5, 3]},
            {"dbfs": float("nan")},
        ):
            altered = copy.deepcopy(rows)
            altered[96].update(patch)
            with self.assertRaises(AssertionError):
                rhythm.validate(altered)


if __name__ == "__main__":
    unittest.main()
