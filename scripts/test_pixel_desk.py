"""Small fixtures covering native trial planning, frame receipts and crops."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import loop_tiles as loops
import pixel_desk as desk
import sample_sky as sample
from PIL import Image
from produce_sky import digest


class NativeCheck(unittest.TestCase):
    def test_counts_and_cuts(self):
        for mode, total in {
            "quick": 12,
            "focus": 90,
            "edit": 63,
            "motion": 192,
            "campus": 528,
            "all": 2304,
        }.items():
            ranges = list(desk.planned(mode))
            covered = [i for a, b in ranges for i in range(a, b + 1)]
            self.assertEqual(len(covered), total)
            self.assertEqual(covered, sorted(set(covered)))
            for a, b in ranges:
                self.assertEqual(
                    1, sum(s["first"] <= a <= b <= s["last"] for s in desk.SHOTS)
                )
        self.assertEqual(
            list(desk.planned("edit", ["57152:57154", "57151", "57152"])),
            [(57151, 57152), (57153, 57154)],
        )

    def test_invalid_ranges(self):
        for part in (
            "56000",
            "58305",
            "57000:56999",
            "57710:",
            "56001:57000:57100",
            "xyz",
        ):
            with self.assertRaises(ValueError):
                list(desk.planned("quick", [part]))

    def test_locked_preview(self):
        with patch.object(sample, "digest", return_value="fixture"):
            baseline = sample.arguments("xiasha72", list(desk.planned("quick")))
            folder, cmd = baseline
            self.assertEqual(folder.parent, Path("scratch"))
            self.assertEqual(str(folder), cmd[cmd.index("--out") + 1])
            self.assertEqual("3840", cmd[cmd.index("--width") + 1])
            self.assertEqual("32", cmd[cmd.index("--samples") + 1])
            self.assertIn("18=36", cmd)
            self.assertIn("17=34", cmd)
            self.assertIn("--oidn-300", cmd)
            self.assertEqual(12, len(cmd[cmd.index("--trial") + 1 :]))
            self.assertNotEqual(
                folder, sample.arguments("xiasha72", [(57727, 57727)])[0]
            )
            with self.assertRaises(ValueError):
                sample.arguments("xiasha72", [(57152, 57154)])
            with self.assertRaises(ValueError):
                sample.arguments("../xiasha72", [(57152, 57152)])
        with patch.object(sample, "digest", return_value="new geometry"):
            self.assertNotEqual(
                folder, sample.arguments("xiasha72", list(desk.planned("quick")))[0]
            )

    def test_busy(self):
        with tempfile.TemporaryDirectory() as folder:
            lock = Path(folder) / "write.lock"
            with lock.open("wb") as h:
                sample.fcntl.flock(h, sample.fcntl.LOCK_EX)
                with self.assertRaises(SystemExit), sample.reserve(lock):
                    self.fail("cannot share a production lock")

    def test_integer_track(self):
        pts = loops.shoulder(57685, 48)
        self.assertEqual(len(pts), 48)
        self.assertEqual(pts[42], [258, 707])
        self.assertEqual(loops.position([[4, 5], [4, 6]], 0), "4")
        self.assertEqual(loops.position([[4, 5], [4, 6]], 1), "eq(n,0)*5+eq(n,1)*6")
        for x, y in pts:
            self.assertTrue(0 <= x <= 3840 - loops.W and 0 <= y <= 2160 - loops.H)
        for data in ([], pts[:-1], pts[:-1] + [[-1, 8]], pts[:-1] + [[1, 1.5]]):
            with self.assertRaises(ValueError):
                loops.tiles(None, None, 57685, 48, 0, 0, data)

    def test_full_campus_crop_centres(self):
        windows = list(desk.campus_windows())
        self.assertEqual(len(windows), 21)
        self.assertTrue(set(loops.WINDOWS).issubset(windows))
        for (f, n, x, y, _), shot in zip(windows, desk.SHOTS, strict=True):
            self.assertTrue(shot["first"] <= f <= f + n - 1 <= shot["last"])
            self.assertEqual(loops.native_origin(x, y, (3840, 2160)), [x, y])
            for w, h in ((2304, 1296), (1920, 1080)):
                left, top = loops.native_origin(x, y, (w, h))
                self.assertTrue(0 <= left <= w - loops.W)
                self.assertTrue(0 <= top <= h - loops.H)
                self.assertTrue(left <= (x + loops.W / 2) * w / 3840 <= left + loops.W)
                self.assertTrue(top <= (y + loops.H / 2) * h / 2160 <= top + loops.H)
        coords = [
            loops.native_origin(x, y, (1920, 1080))
            for x, y in loops.shoulder(57685, 48)
        ]
        self.assertEqual(coords[0], [682, 230])
        self.assertEqual(coords[-1][0], 0)
        with self.assertRaises(ValueError):
            loops.native_origin(0, 0, (540, 280))
        with self.assertRaises(ValueError):
            loops.tiles(None, None, 57685, 48, 1550, 500, wh=(1920, 1080))

    def test_uncalibrated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaises(ValueError):
                desk.local(path)
            image = path / "57000.png"
            Image.new("RGB", (64, 36)).save(image)
            good = digest(image)
            desk.check_image(path, 57000, good, (64, 36))
            for sha, size in ((good, (65, 36)), ("bad", (64, 36))):
                with self.assertRaises(ValueError):
                    desk.check_image(path, 57000, sha, size)
            link = path / "57001.png"
            link.symlink_to(image)
            with self.assertRaises(ValueError):
                desk.check_image(path, 57001, good, (64, 36))

    def test_output_escapes_script(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "page.html"
            obj = {"title": "</script><script>1</script>"}
            desk.write_page(obj, path)
            value = path.read_text().split('id="data">', 1)[1].split("</script>", 1)[0]
            self.assertEqual(json.loads(value), obj)
            self.assertNotIn("<", value)

    def test_reflection_window(self):
        first, n, x, y, _ = loops.WINDOWS[-1]
        self.assertEqual(first + n - 1, desk.SHOTS[19]["last"])
        self.assertIn(58153, range(first, first + n))
        self.assertEqual((x + loops.W // 2, y + loops.H // 2), (2472, 1848))
        for _, count, x, y, _ in loops.WINDOWS:
            self.assertEqual(count % loops.COLS, 0)
            self.assertTrue(0 <= x <= 3840 - loops.W)
            self.assertTrue(0 <= y <= 2160 - loops.H)

    def test_missing_tail_excludes_loop(self):
        first, count, *_ = loops.WINDOWS[-1]
        shot = {"frames": list(range(first, first + count - 1)), "post": False}
        data = {"version": "xiasha72", "shots": [shot]}
        with patch.object(loops, "tiles") as create, patch.object(Path, "mkdir"):
            loops.attach(data, Path("raw"), None)
            create.assert_not_called()
        self.assertNotIn("loop", shot)


if __name__ == "__main__":
    unittest.main()
