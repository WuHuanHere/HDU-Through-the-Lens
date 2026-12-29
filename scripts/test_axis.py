"""Fast route, timing, batch and book regressions. No .blend or renders needed."""

import csv
import itertools
import math
import unittest
from pathlib import Path

import axis_edit as axis
import axis_render
import campus_edit
import roam_film
import route_reader
import shot_evidence

OLD = list(campus_edit.edit())
NEW = list(axis.edit())
TAKE = NEW[12]


class Northbound(unittest.TestCase):
    def test_one_cut_changes(self):
        self.assertEqual(len(NEW), 21)
        for i, (before, after) in enumerate(zip(OLD, NEW, strict=True), 1):
            for key in ("name", "first", "last", "beats", "weather"):
                self.assertEqual(before[key], after[key])
            if i != 13:
                self.assertEqual(before, after)
        self.assertEqual(list(campus_edit.edit()), OLD)
        self.assertEqual(TAKE["section"], axis.SECTION)
        self.assertEqual((TAKE["first"], TAKE["last"]), (57153, 57344))
        self.assertEqual((TAKE["lens"], TAKE["beats"]), (22, 16))

    def test_splines(self):
        for track in (axis.PATH, axis.GLASS):
            for row in track:
                self.assertLess(math.dist(axis.at(track, row[0]), row[1:]), 1e-9)
            for t, *_ in track[1:-1]:
                h = 0.0001
                for a, b, c in zip(*(axis.at(track, u) for u in (t - h, t, t + h))):
                    self.assertLess(abs(a - 2 * b + c) / h, 0.0002)
        with self.assertRaises(AssertionError):
            axis.coefficients(((0, 0), (1, 2), (1, 1)))

    def test_handles_and_subframe_speed(self):
        left, right = TAKE["first"] - 1, TAKE["last"] + 1
        samples = [axis.pose(TAKE, t / 8) for t in range(8 * left, 8 * right + 1)]
        step = []
        for (a, q, bank), (b, _, roll) in itertools.pairwise(samples):
            self.assertLess(a[1], b[1])
            self.assertGreater(math.dist(a, q), 15)
            self.assertLess(abs(math.degrees(roll - bank)) * 8, 1.1)
            step.append(math.dist(a, b) * 8 * campus_edit.FPS)
        self.assertGreater(min(step), 29)
        self.assertLess(max(step), 31.1)
        self.assertLess(max(step) / min(step), 1.075)
        # The distance table covers the take itself. Blender evaluates the
        # extrapolated handles by interpolating between the *baked* frame
        # keys, never by extrapolating the northing lookup at subframes.
        inside = step[8:-8]
        self.assertLess(max(abs(b - a) for a, b in itertools.pairwise(inside)), 0.009)
        baked = [
            math.dist(a[0], b[0]) * campus_edit.FPS
            for a, b in itertools.pairwise(samples[::8])
        ]
        self.assertLess(max(abs(b - a) for a, b in itertools.pairwise(baked)), 0.05)
        self.assertAlmostEqual(axis.northing(0), axis.START_Y)
        self.assertAlmostEqual(axis.northing(1), axis.END_Y)

    def test_shutter_and_beat(self):
        gate = TAKE["first"] + 7 * campus_edit.BEAT
        self.assertEqual(gate, 57237)
        self.assertEqual((gate - campus_edit.FIRST) / campus_edit.FPS, 51.5)
        p, _, angle = axis.pose(TAKE, gate)
        self.assertAlmostEqual(p[1], 319.85, places=2)
        self.assertTrue(4.2 < p[0] < 4.6 and 6 < p[2] < 7)
        self.assertTrue(6 < math.degrees(angle) < 7)
        self.assertGreater(TAKE["exit"][2], 25)
        self.assertLess(abs(TAKE["bank"][1]), 0.2)

    def test_transfer(self):
        old = route_reader.flight_frames("xiasha74")
        new = route_reader.flight_frames("xiasha76")
        self.assertEqual(old, route_reader.flight_frames("xiasha72"))
        self.assertEqual(
            [b[0] for a, b in zip(old, new, strict=True) if a != b],
            list(range(57153, 57345)),
        )
        audit = {"revision": "xiasha76-explore", "fps": 24, "scene_sha256": "example"}
        inspected = dict(audit, issues=[], shots=NEW)
        positions = dict(audit, flight=new)
        frames = roam_film.timeline(inspected, positions)["frames"]
        self.assertEqual(len(frames), 2304)
        self.assertEqual(frames[57237 - 56001][6], 22)
        with self.assertRaises(AssertionError):
            roam_film.timeline(inspected, dict(positions, flight=old))
        with self.assertRaises(AssertionError):
            roam_film.timeline(inspected, dict(positions, scene_sha256="other"))

    def test_every_frame_once(self):
        spec = {
            "revision": "xiasha76",
            "shots": [
                dict(s, light=s["weather"], samples=72 if i == 13 else 48)
                for i, s in enumerate(NEW, 1)
            ],
            "ranges": [[56001, 58304]],
        }
        for n in (1, 8, 12, 32, 96):
            jobs = list(axis_render.priority(spec, n))
            frames = [f for _, a, b, _ in jobs for f in range(a, b + 1)]
            self.assertEqual(sorted(frames), list(range(56001, 58305)))
            self.assertEqual(frames[:192], list(range(57153, 57345)))
            self.assertEqual(frames[192:240], list(range(57105, 57153)))
            self.assertEqual(frames[240:312], list(range(57345, 57417)))
            self.assertTrue(
                all(count == 72 and b - a < 32 for i, a, b, count in jobs if i == 13)
            )

    def test_history_and_photographic_pair(self):
        with Path("data/metadata/photos.tsv").open() as fp:
            photos = {r["index"]: r for r in csv.DictReader(fp, delimiter="\t")}
        self.assertEqual(shot_evidence.moments(OLD[12], 74, False)[0][1], 57248)
        self.assertEqual(shot_evidence.moments(TAKE, 76, False)[0][1], 57213)
        self.assertEqual(shot_evidence.moments(TAKE, 76, True)[0][1], 57206)
        note = shot_evidence.note(TAKE, photos, False, False, edition=76)
        self.assertIn("ForumSouth", note)
        self.assertIn("Library25", note)
        self.assertIn(photos["12"]["article"], note)
        self.assertNotIn("学林街", note)
        self.assertNotIn("../references", note)
        previous = shot_evidence.note(OLD[12], photos, False, False, edition=74)
        self.assertIn("学林街", previous)


if __name__ == "__main__":
    unittest.main()
