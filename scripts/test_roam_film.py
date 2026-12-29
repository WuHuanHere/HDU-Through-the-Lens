"""Frame identity and optics across the 72 film and the two campus viewers."""

import copy
import json
import math
import unittest

from campus_edit import FIRST, LAST, edit
from roam_film import optical_table, signature, timeline
from route_reader import flight_frames


class ViewJump(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = flight_frames()
        cls.earlier = {"revision": "xiasha72-explore", "fps": 24, "flight": paths}
        cls.later = {"revision": "xiasha73-explore", "fps": 24, "flight": paths}

    def test_all_frames(self):
        film = timeline(self.earlier, self.later)
        rows = film["frames"]
        self.assertEqual(len(rows), 2304)
        self.assertEqual((film["first"], film["last"]), (56001, 58304))
        self.assertEqual(signature(rows), signature(json.loads(json.dumps(rows))))
        for shot in edit():
            for n in range(shot["first"], shot["last"] + 1):
                x, y, z, az, tilt, bank, lens = rows[n - FIRST]
                self.assertEqual(shot["lens"], lens)
                self.assertTrue(
                    -480 <= x < 2260 and -120 <= y < 1004 and 0.68 <= z <= 350
                )
                self.assertTrue(0 <= az < 360 and abs(tilt) < 84 and abs(bank) < 45)
                self.assertTrue(0 < math.atan(10.125 / lens) < math.pi / 2)
        self.assertLess(rows[0][1], -108)
        self.assertEqual(LAST - FIRST + 1, len(rows))

    def test_reject_drift(self):
        for changed in [{"fps": 25}, {"revision": "xiasha72-explore"}]:
            with self.assertRaises(AssertionError):
                timeline(self.earlier, {**self.later, **changed})
        bad = copy.deepcopy(self.later)
        bad["flight"][57417 - FIRST][1] += 0.01
        with self.assertRaises(AssertionError):
            timeline(self.earlier, bad)
        with self.assertRaises(AssertionError):
            timeline({**bad, "revision": "xiasha72-explore"}, bad)

    def test_current_frame_transfer(self):
        current = {**self.later, "revision": "xiasha74-explore"}
        self.assertEqual(
            timeline(self.earlier, current), timeline(self.earlier, self.later)
        )
        with self.assertRaises(AssertionError):
            timeline(self.earlier, {**current, "revision": "xiasha75-explore"})

    def test_change_of_bank(self):
        rows = optical_table()
        key = signature(rows)
        rows[98][5] += 0.00001
        self.assertNotEqual(key, signature(rows))


if __name__ == "__main__":
    unittest.main()
