"""Sampling order checks without a Blender or OpenCV requirement."""

import unittest

import axis_uhd
import produce_sky
import rooms_study as rooms


class RoomsStudy(unittest.TestCase):
    def test_unique_and_separate(self):
        sections = rooms.intervals()
        order = [i for first, last in sections for i in range(first, last + 1)]
        self.assertEqual(sorted(order), list(range(57345, 57417)))
        self.assertEqual(len(set(rooms.PILOT)), 9)
        self.assertEqual(order[:9], list(rooms.PILOT))
        self.assertLess(axis_uhd.END, min(order))
        for p in (axis_uhd.RAW, axis_uhd.POST, axis_uhd.FEATURE, axis_uhd.STUDY):
            self.assertNotEqual(p, rooms.BASE)
            self.assertFalse(rooms.BASE.is_relative_to(p))

    def test_oversampling_does_not_extend_into_the_corridor(self):
        plan = {
            "ranges": rooms.intervals(),
            "shots": [
                {
                    "first": r["first"],
                    "last": r["last"],
                    "light": r["weather"],
                    "samples": 72,
                }
                for r in rooms.axis_edit.edit()
            ],
        }
        for batch in (1, 2):
            items = list(produce_sky.split(plan, batch))
            self.assertTrue(
                all(n == 14 and samples == 72 for n, _, _, samples in items)
            )
            self.assertTrue(all(0 < b - a + 1 <= batch for _, a, b, _ in items))
            first = [f for _, a, b, _ in items for f in range(a, b + 1)][:9]
            self.assertEqual(tuple(first), rooms.PILOT)
            # A batch never crosses the trial / continuation boundary.
            for _, a, b, _ in items:
                self.assertEqual(a in rooms.PILOT, b in rooms.PILOT)

    def test_peak_is_a_real_interior(self):
        worst = axis_uhd.doc(axis_uhd.META / "xiasha76-stability.json")["shots"][13]
        self.assertEqual(worst["name"], rooms.SHOT["name"])
        self.assertEqual(worst["worst"]["frame"] + 56000, rooms.CENTRES[0])
        self.assertEqual(worst["triples"], rooms.LAST - rooms.FIRST - 1)


if __name__ == "__main__":
    unittest.main()
