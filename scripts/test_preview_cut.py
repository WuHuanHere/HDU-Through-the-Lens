"""Motion rehearsal safety and geometry fixtures. No campus asset, GPU or external image."""

import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from campus_edit import edit
from check_rehearsal import track
from layout_view import View, material_id, seasonal_palette
from preview_cut import FIRST, LAST, ROOT, plan, video_check


class TestSchedule(unittest.TestCase):
    def test_independent_pose(self):
        axis = [1, 2, 3, 0, 1, 0] + [0] * 10
        records = [[FIRST, next(iter(edit()))["name"], axis, "a" * 64]]
        ref = [[FIRST, 1, 2, 3, 360, 0]] * (LAST - FIRST + 1)
        self.assertEqual(track(records, ref)["max_heading_deg"], 0)
        for k, value in ((0, 1.01), (3, 0.001), (4, 0.9), (2, float("nan"))):
            old = axis[k]
            axis[k] = value
            with self.assertRaises(ValueError):
                track(records, ref)
            axis[k] = old

    def test_manual_and_seasonal_tones(self):
        from types import SimpleNamespace

        green, red = np.array([0.1, 0.3, 0.1]), np.array([0.5, 0.1, 0.1])
        dial = SimpleNamespace(default_value=1.0)
        leaves = {1: (green, red, dial, True, False)}
        palette = np.zeros((2, 6), dtype="f")

        def draw(k=0, s=0, a=0, winter=0):
            return seasonal_palette(palette, leaves, (k, s, a, winter, winter, 0))[1]

        np.testing.assert_allclose(draw()[:3], red)
        np.testing.assert_allclose(draw(1)[:3], green)
        self.assertGreater(draw(1, 1)[0], green[0])
        self.assertGreater(draw(1, 0, 1)[0], red[0])
        self.assertLess(draw(1, 0, 1, 1)[0], red[0])
        self.assertAlmostEqual(draw(1, 0, 1, 1)[5], 0.44)
        dial.default_value = 0.25
        np.testing.assert_allclose(draw()[:3], green * 0.75 + red * 0.25)
        self.assertFalse(palette.any())

    def test_evaluated_slot(self):
        class Material:
            def __init__(self, src=None):
                self.original = src or self

        saved = Material()
        evaluated = Material(saved)
        lookup = {saved: 7}
        self.assertEqual(material_id(None, lookup), 0)
        self.assertEqual(material_id(evaluated, lookup), 7)
        self.assertEqual(material_id(saved, lookup), 7)
        with self.assertRaises(KeyError):
            material_id(Material(), lookup)

    def test_points(self):
        self.assertEqual(len(plan("xiasha72", FIRST, LAST, None)), 2304)
        self.assertEqual(plan("xiasha72", 57152, 57153, None), [57152, 57153])
        self.assertEqual(plan("xiasha73", FIRST, LAST, [56916, 57727]), [56916, 57727])

    def test_invalid(self):
        for version, start, end, sheet in (
            ("../xiasha72", FIRST, LAST, None),
            ("xiasha65", FIRST, LAST, None),
            ("xiasha72", LAST, FIRST, None),
            ("xiasha72", FIRST, 10**20, None),
            ("xiasha72", FIRST, LAST, [FIRST, FIRST]),
            ("xiasha72", FIRST, LAST, [LAST, FIRST]),
            ("xiasha72", FIRST, LAST, [LAST + 1]),
            ("xiasha72", FIRST, FIRST + 1, [FIRST]),
        ):
            with self.assertRaises(ValueError):
                plan(version, start, end, sheet)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg")
    def test_video_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "clip.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=blue:r=24:s=256x144:d=0.5",
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc=r=48000:cl=stereo:d=0.5",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "1",
                    "-c:a",
                    "aac",
                    str(target),
                ],
                check=True,
            )
            meta = video_check(target, 256, 12)
            self.assertEqual(
                meta["sha256"], hashlib.sha256(target.read_bytes()).hexdigest()
            )
            with self.assertRaises(ValueError):
                video_check(target, 256, 13)


@unittest.skipUnless(
    shutil.which("g++") and Path("/usr/include/embree4/rtcore.h").is_file(),
    "optional Embree 4 headers",
)
class TestPreview(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.lib = Path(work.name) / "view.so"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-fPIC",
                "-fopenmp",
                "-shared",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-o",
                str(self.lib),
                str(ROOT / "scripts/layout_view.cpp"),
                "-lembree4",
            ],
            check=True,
        )

    def test_geometry(self):
        camera = [[0, 0, 4, 0, 0, -1, 1, 0, 0, 0, 1, 0, 0.5, 0.5, 0.03, 100.0]]
        sun = [0, 0, 1, 1.4, 1.3, 1.2, 1, 1, 1, 0.7, 0, 0, 1]
        colors = [[0.71, 0.041, 0.015, 0, 0, 0], [0.02, 0.71, 0.1, 0, 0, 0]]
        p = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], "f")
        f = np.array([[0, 1, 2], [2, 3, 0]], "u4")
        m = np.array([0, 1], "u2")
        mat = np.eye(4, dtype="f")
        with View(self.lib, 2) as v:
            k = v.mesh(p, f, m, True)
            obj = v.put(k, mat)

            def draw():
                return v.draw(256, 144, camera, sun, colors)

            first = draw()
            self.assertGreater(int(first[41, 96, 1]), int(first[41, 96, 0]) * 2)
            self.assertGreater(int(first[84, 166, 0]), int(first[84, 166, 1]) * 2)
            v.move(obj, mat, False)
            self.assertFalse(np.array_equal(draw(), first))
            v.move(obj, mat, True)
            v.change(k, p * 1.35)
            self.assertFalse(np.array_equal(draw(), first))
            v.change(k, p)
            self.assertTrue(np.array_equal(draw(), first))
            mat[1, 3] = 1.7
            v.move(obj, mat, True)
            self.assertFalse(np.array_equal(draw(), first))
            with self.assertRaises(ValueError):
                v.change(k, p[:3, :2])
            with self.assertRaises(ValueError):
                v.draw(256, 144, camera, sun[:-1], colors)
            with self.assertRaises(ValueError):
                v.draw(256, 144, [camera[0][1:]], sun, colors)
            with self.assertRaises(ValueError):
                v.put(k, mat[:3, :])


if __name__ == "__main__":
    unittest.main()
