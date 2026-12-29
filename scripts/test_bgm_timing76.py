"""Portable tests with synthetic transients. The score lives outside Git."""

import itertools
import math
import unittest

import bgm_timing76 as bg
import numpy as np
import wind_capture76 as capture
import wind_edit76 as edit
import wind_foley76 as foley
from wind_mix76 import RATE, gain


class EditTest(unittest.TestCase):
    def test_straight_source_time(self):
        all_frames = list(edit.frames())
        self.assertEqual([i for i, _, _ in all_frames], list(range(2304)))
        for i, t, j in all_frames:
            self.assertEqual(t.film_index(j), i)
            self.assertEqual(t.native_frame(i), j)
        self.assertEqual(len({(t.camera, j) for i, t, j in all_frames}), 2304)
        self.assertEqual(
            sum(t.number not in edit.FRESH for i, t, j in all_frames), 1818
        )
        self.assertEqual(len(capture.BY_FRAME), 486)
        self.assertEqual(
            [j for i, t, j in all_frames if t.number == 17], list(range(57585, 57819))
        )
        self.assertEqual(
            [j for i, t, j in all_frames if t.number == 13], list(range(57153, 57345))
        )

    def test_musical_landmarks(self):
        self.assertEqual(
            {k: edit.cues()[k] for k in ("信义楼", "穿柱", "蹬地", "越肩", "月雅湖")},
            {"信义楼": 384, "穿柱": 1236, "蹬地": 1698, "越肩": 1728, "月雅湖": 1824},
        )
        self.assertIn("问鼎广场", edit.timeline()[12].origin["section"])
        self.assertNotIn("学林街", edit.timeline()[12].origin["section"])
        self.assertEqual(
            [i for i, _, _ in edit.frames() if i % 24 == 0], list(range(0, 2304, 24))
        )
        for t in edit.timeline():
            with self.assertRaises(ValueError):
                t.film_index(t.last + 1)
            with self.assertRaises(ValueError):
                t.native_frame(t.stop)

    def test_camera_clock(self):
        for t in capture.GROUPS:
            self.assertEqual(
                capture.picks(t, True), [t.first, (t.first + t.last) // 2, t.last]
            )
            self.assertAlmostEqual(edit.source_time(t, t.first), t.origin["first"])
            self.assertAlmostEqual(edit.source_time(t, t.last), t.origin["last"])
            points = [edit.pose(t, f)[0] for f in range(t.first - 1, t.last + 2)]
            steps = [math.dist(p, q) * 24 for p, q in itertools.pairwise(points)]
            self.assertGreater(min(steps), 2.5)
            self.assertLess(max(steps), 19)
            self.assertLess(
                max(abs(a - b) * 24 for a, b in itertools.pairwise(steps)), 2.0
            )
            self.assertEqual(t.origin["weather"], "sun")

    def test_detection_is_independent_of_grid(self):
        x = np.zeros((RATE * 2, 2), dtype=np.int16)
        x[RATE + RATE // 8] = 25000
        signal = bg.flux(x)
        peaks = bg.attacks(signal)
        self.assertAlmostEqual(
            float(peaks[signal[peaks].argmax()] / 200), 1.125, delta=0.02
        )
        hit = bg.nearest(peaks, signal, 24)
        self.assertGreater(hit["delta_ms"], 90)
        self.assertIsNone(bg.nearest(peaks, signal, 0))
        self.assertIsNone(bg.nearest(bg.attacks(bg.flux(np.zeros_like(x))), signal, 24))
        self.assertIsNone(bg.nearest([], signal, 12))

    def test_shifts_align_foley(self):
        x = np.zeros((RATE * 4, 2), dtype=float)
        x[int(1.5 * RATE)] = [0.25, -0.5]
        changes = ((0, 0, 0), (1, -0.25, 0.2), (3, 0, 0.2))
        out = np.concatenate(
            [foley.conform(x, changes, i * RATE, RATE) for i in range(4)]
        )
        self.assertEqual(np.argmax(out[:, 0]), int(1.75 * RATE))
        self.assertEqual(np.count_nonzero(out), 2)
        self.assertEqual(foley.SHOES[1][1], -0.25)
        a = np.array([-8388607, -1, 0, 1, 8388607], dtype="<i4")
        raw = foley.pcm24(a)
        self.assertEqual(
            raw, b"".join(int(v).to_bytes(3, "little", signed=True) for v in a)
        )

    def test_automation_and_pitch_profile(self):
        x = gain(np.arange(0, 96, 0.001))
        self.assertGreater(min(x), 0.60)
        self.assertLess(max(x), 1.0)
        self.assertLess(max(abs(np.diff(x))), 0.001)
        y = np.sin(2 * np.pi * 440 * np.arange(RATE) / RATE)
        hist = bg.classes(np.column_stack((y, y)) * 3200)
        self.assertGreater(hist["A"], 99.0)


if __name__ == "__main__":
    unittest.main()
