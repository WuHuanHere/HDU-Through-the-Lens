"""Fast deterministic edit, timing, and ingestion tests. No Blender or media required."""

import json
import math
import tempfile
import unittest
from pathlib import Path

import daybreak_cut76 as cut
import daybreak_edit76 as ed
import daybreak_sources76 as source
import numpy as np
from daybreak_capture76 import GROUPS, picks
from daybreak_reel76 import chain, sample_lag


class Cut(unittest.TestCase):
    def setUp(self):
        self.shots = {t.key: t for t in ed.timeline()}

    def test_editor_arguments(self):
        base = ["blender", "-b", "--factory-startup", "-P", "scripts/daybreak_cut76.py"]
        self.assertEqual(cut.options(base).action, "create")
        for command in ("create", "sample", "record", "check"):
            for args in (base + ["--"], ["daybreak_cut76.py"]):
                self.assertEqual(cut.options([*args, command]).action, command)
                self.assertFalse(cut.options([*args, command]).frames)
                self.assertTrue(cut.options([*args, command, "--frames"]).frames)
        self.assertEqual(cut.FILM, ed.FILM)
        self.assertNotEqual(cut.blend(True), cut.blend(False))
        self.assertNotEqual(cut.report(True), cut.report(False))

    def test_editor_marks_and_samples(self):
        marks = cut.marks()
        self.assertEqual(len(marks), len(set(marks.values())))
        stops = cut.stops()
        self.assertEqual(stops, sorted(set(stops)))
        self.assertEqual((stops[0], stops[-1]), (0, ed.TOTAL - 1))
        self.assertLessEqual(set(ed.cues().values()), set(stops))
        for t in self.shots.values():
            self.assertEqual(marks[cut.marker(t)], t.start + 1)
            self.assertLessEqual(
                {t.start, (t.start + t.stop - 1) // 2, t.stop - 1}, set(stops)
            )
        arbor = self.shots["H15"]
        self.assertLessEqual(set(range(arbor.start, arbor.stop, 12)), set(stops))

    def test_clock(self):
        runs = list(ed.frames())
        self.assertEqual([i for i, _, _ in runs], list(range(96 * 24)))
        self.assertEqual(len(self.shots), 22)
        self.assertEqual(len({(t.key, f) for _, t, f in runs}), 2304)
        self.assertEqual(sum(t.size for t in ed.pickups()), 575)
        self.assertEqual(
            sum(t.size for t in ed.timeline() if t not in ed.pickups()), 1729
        )
        self.assertEqual(sum(t.size - 2 for t in ed.timeline()), 2260)
        self.assertEqual(len({t.camera for t in ed.timeline()}), 22)
        self.assertEqual(
            [t.key for t in ed.timeline()][7:12], ["D09", "D08", "W10", "H10", "W11"]
        )
        for i, t, f in runs:
            self.assertEqual(t.film_index(f), i)
            self.assertEqual(f, t.first + i - t.start)
            self.assertEqual(i * 2000 * ed.FPS, i * 48000)
        # The student shot overlaps the library stage time for exactly two seconds.
        a, b = self.shots["H10"], self.shots["W11"]
        self.assertEqual(a.last - b.first + 1, 48)
        self.assertNotEqual(a.film_index(b.first), b.film_index(b.first))
        for t in self.shots.values():
            with self.assertRaises(ValueError):
                t.film_index(t.last + 1)
            with self.assertRaises(ValueError):
                t.native_frame(t.stop)

    def test_action(self):
        marks = ed.cues()
        self.assertEqual(
            [marks[name] for name in ("穿柱", "蹬地", "越肩")], [1237, 1699, 1729]
        )
        run = self.shots["D17"]
        self.assertEqual((run.first, run.last, run.size), (57585, 57818, 234))
        self.assertEqual(marks["越肩"] - marks["蹬地"], 30)
        self.assertEqual(run.stop, marks["月雅湖"])
        self.assertEqual(self.shots["D13"].size, 192)
        self.assertEqual(self.shots["D18"].first, 57825)
        self.assertEqual(self.shots["D18"].size, 144)
        self.assertFalse(any("stone" in t.camera.lower() for t in ed.timeline()))

    def test_arbor(self):
        t = self.shots["H15"]
        self.assertEqual((t.size, ed.STEP), (7 * 12, 12))
        self.assertAlmostEqual(
            math.dist(ed.WEST, ed.EAST), ed.PITCH * ed.BAYS, places=6
        )
        self.assertTrue(0 < ed.BAY_IN < ed.BAY_IN + t.size / ed.STEP < ed.BAYS)
        for k in range(t.size):
            f = t.first + k
            pos = ed.pose(t, f)[0]
            x, y = ed.station(ed.BAY_IN + k / ed.STEP)
            self.assertAlmostEqual(pos[0], x)
            self.assertLessEqual(abs(pos[1] - y), 0.02601)
            if f < t.last:
                self.assertAlmostEqual(
                    math.dist(pos, ed.pose(t, f + 1)[0]) * ed.FPS, 5.382, delta=0.007
                )

    def test_optics(self):
        for t in GROUPS:
            self.assertEqual(len(picks(t, True)), 3)
            self.assertEqual(picks(t), list(range(t.first, t.last + 1)))
            self.assertTrue(all(f in picks(t) for f in picks(t, True)))
            self.assertEqual(t.section, ed.OPTICS[t.key][2])
            focus = []
            pos = []
            for f in range(t.first - 1, t.last + 2):
                p, q, roll = ed.pose(t, f)
                d = ed.focus(t, f, math.dist(p, q))
                self.assertTrue(d > 1 and abs(math.degrees(roll)) < 3.2)
                focus.append(d)
                pos.append(p)
            if t.key == "H10":
                self.assertLess(focus[1], 4.0)
                self.assertAlmostEqual(focus[-2], 43)
                self.assertLess(
                    max(abs(v) for v in np.diff(1 / np.array(focus))), 0.016
                )
            if t.key == "H21":
                speed = np.linalg.norm(np.diff(pos[1:-1], axis=0), axis=1)
                self.assertGreater(np.min(speed), 0.0001)
                self.assertLess(speed[-1], 0.01 * speed[0])

    def test_grade(self):
        filters = chain(ed.timeline())
        expected = [("W06", "0.64"), ("D08", "1.18"), ("H15", "0.51")]
        self.assertEqual(filters.count("lutyuv="), 3)
        for key, gain in expected:
            t = self.shots[key]
            self.assertIn(f"between(n,{t.start},{t.stop - 1})", filters)
            self.assertIn("val+" + gain + "*(val-16)", filters)
        self.assertEqual(filters.count("between(val,17,54)"), 3)

    def test_audio_offset(self):
        rng = np.random.default_rng(7276)
        x = rng.normal(size=14001)
        for delay in (0, 1, -1, 1024, -2000):
            lag, sim = sample_lag(np.roll(x, delay), x)
            self.assertEqual(lag, delay)
            self.assertAlmostEqual(sim, 1, places=10)

    def test_reject_mismatched_receipts(self):
        t = self.shots["W10"]
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
            root = Path(d).relative_to(Path.cwd())
            name = root / f"{t.first}-{t.last + 36}.json"
            frames = []
            for j in range(t.first, t.last + 37):
                p = root / f"{j}.png"
                p.write_bytes(str(j).encode())
                frames.append({"frame": j, "sha256": source.sha(p)})
            info = {
                "range": [t.first, t.last + 36],
                "shot": t.camera,
                "source": [r["sha256"] for r in frames],
            }

            def store():
                name.write_text(json.dumps({"frames": frames, "input": info}))
                return source.sha(name)

            ref = store()
            r = source.row(t, name, ref, True)
            self.assertEqual(r["frames"], 108)
            self.assertEqual(
                r["audio_samples_half_open"], [t.start * 2000, t.stop * 2000]
            )
            # A later unused frame is irrelevant, a changed selected frame is fatal.
            (root / f"{t.last + 1}.png").write_bytes(b"unused")
            self.assertEqual(r, source.row(t, name, ref, True))
            (root / f"{t.last}.png").write_bytes(b"bad")
            with self.assertRaises(AssertionError):
                source.row(t, name, ref, True)
            info["shot"] = "H10 Pages"
            with self.assertRaises(AssertionError):
                source.row(t, name, store(), False)
            info["shot"] = t.camera
            frames[4] = frames[5]
            with self.assertRaises(AssertionError):
                source.row(t, name, store(), False)
            with self.assertRaises(AssertionError):
                source.row(t, name, ref, False)


if __name__ == "__main__":
    unittest.main()
