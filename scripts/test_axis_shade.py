"""Synthetic video levels and packet boundaries. No release media needed."""

import shutil
import subprocess
import unittest

import axis_shade as shade
import numpy as np


class Grade(unittest.TestCase):
    def test_limits(self):
        x = np.arange(256)
        for n, peak in [(8, 5), (15, 2)]:
            y = shade.table(n).astype(int)
            self.assertTrue((np.diff(y) >= 0).all())
            self.assertTrue((y >= x).all())
            self.assertEqual((y - x).max(), peak)
            self.assertEqual((y[:17] - x[:17]).sum(), 0)
            self.assertEqual((y[55:] - x[55:]).sum(), 0)
        self.assertTrue((shade.table(8) >= shade.table(15)).all())

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs system FFmpeg")
    def test_chroma_and_all_luma_codes(self):
        y = bytes(range(256))
        uv = y[::-1] + y[83:] + y[:83]
        for n in (8, 15):
            actual = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-xerror",
                    "-threads",
                    "1",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "yuv444p",
                    "-s:v",
                    "16x16",
                    "-i",
                    "pipe:0",
                    "-filter_threads",
                    "1",
                    "-vf",
                    shade.lut(n),
                    "-frames:v",
                    "1",
                    "-pix_fmt",
                    "yuv444p",
                    "-c:v",
                    "rawvideo",
                    "-threads",
                    "1",
                    "-f",
                    "rawvideo",
                    "pipe:1",
                ],
                input=y + uv,
            )
            self.assertEqual(actual[:256], shade.table(n).tobytes())
            self.assertEqual(actual[256:], uv)


class Packets(unittest.TestCase):
    def setUp(self):
        self.old = [
            {
                "pts": i * 1000,
                "dts": (i - 2) * 1000,
                "duration": 1000,
                "data_hash": str(i),
            }
            for i in range(2304)
        ]
        self.new = [row.copy() for row in self.old]
        for i in (*range(720, 816), *range(1416, 1512)):
            self.new[i]["data_hash"] += "-changed"

    def test_two_full_takes(self):
        self.assertEqual(shade.equality(self.old, self.new), 192)

    def test_wrong_hash_inside_and_out(self):
        for i in [0, 719, 720, 815, 816, 1415, 1416, 1511, 1512, 2303]:
            changed = self.new.copy()
            changed[i] = (
                self.old[i]
                if self.old[i] != changed[i]
                else {**changed[i], "data_hash": "unexpected"}
            )
            with self.subTest(index=i), self.assertRaises(ValueError):
                shade.equality(self.old, changed)

    def test_clock_and_missing_frame(self):
        for i, key in [(720, "pts"), (1505, "duration"), (1415, "dts")]:
            changed = self.new.copy()
            changed[i] = {**changed[i], key: changed[i][key] + 1}
            with self.subTest(index=i, key=key), self.assertRaises(AssertionError):
                shade.equality(self.old, changed)
        with self.assertRaises(AssertionError):
            shade.equality(self.old, self.new[:-1])


if __name__ == "__main__":
    unittest.main()
