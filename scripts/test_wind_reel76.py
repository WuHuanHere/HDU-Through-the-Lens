"""Check all *new-time* shadow curves without needing the private frames."""

import shutil
import subprocess
import unittest

import axis_shade
import numpy as np
from wind_edit76 import FRESH, TOTAL, timeline
from wind_reel76 import chain
from wind_sources76 import GAINS, POST, old


class PrintTest(unittest.TestCase):
    def test_picture_continuity(self):
        plan = timeline()
        for t in plan:
            self.assertEqual(t.native_frame(t.start), t.first)
            self.assertEqual(t.native_frame(t.stop - 1), t.last)
        self.assertTrue(set(axis_shade.GAINS).isdisjoint(FRESH))
        self.assertEqual(sum(t.size for t in plan if t.number in GAINS), 276)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required for the LUT test")
    def test_y_and_cuts(self):
        # 32 x 8 Y ramp includes black, white and both sides of the pivot.
        seq = timeline()
        tone = chain(seq).removeprefix(axis_shade.CONVERT + ",")
        frame = bytes(range(256)) + bytes(127 + i % 3 for i in range(128))
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-xerror",
            "-v",
            "error",
            "-filter_threads",
            "1",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-pixel_format",
            "yuv420p",
            "-video_size",
            "32x8",
            "-framerate",
            "24",
            "-i",
            "-",
            "-vf",
            tone,
            "-f",
            "rawvideo",
            "-pix_fmt",
            "yuv420p",
            "-",
        ]
        data = subprocess.check_output(cmd, input=frame * TOTAL)
        values = np.frombuffer(data, np.uint8).reshape(TOTAL, 384)
        expected = np.tile(np.frombuffer(frame, np.uint8), (TOTAL, 1))
        for t in seq:
            if t.number in axis_shade.GAINS:
                expected[t.start : t.stop, :256] = axis_shade.table(t.number)
            elif t.number == 6:
                y = np.arange(256)
                u = np.clip((y - 16) / 39.0, 0, 1)
                lift = np.floor(0.64 * 39 * u * (1 - u) ** 3 + 0.5)
                expected[t.start : t.stop, :256] = y + lift
                self.assertEqual(lift.max(), 3)
        self.assertTrue(np.array_equal(values, expected))

    def test_post_paths(self):
        self.assertEqual(POST.name, "xiasha76-wind-post-1920")
        # Only the 4K-derived insertions and original PNG receipts are read.
        import wind_sources76 as assets

        if assets.BASIS.exists():
            rows = old()
            self.assertEqual(len(rows), 21)
            self.assertEqual(len({p for p, _ in rows.values()}), 21)
            self.assertFalse(any(p.parent == POST for p, _ in rows.values()))


if __name__ == "__main__":
    unittest.main()
