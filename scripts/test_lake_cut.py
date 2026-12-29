"""Media-free checks for the Lake extract, including presentation-order B frames."""

import copy
import unittest
from unittest.mock import patch

import axis_shade
import lake_cut as lake
import native_pass


class LakeCut(unittest.TestCase):
    def setUp(self):
        credits = patch.object(lake, "credit_text", return_value="test credit\n")
        credits.start()
        self.addCleanup(credits.stop)
        self.probe = {
            "format": {
                "tags": {"title": lake.film.TITLE, "comment": lake.credit_text()}
            },
            "streams": [
                {
                    "width": 3840,
                    "height": 2160,
                    "codec_name": "h264",
                    "pix_fmt": "yuv420p",
                    "color_range": "tv",
                    "color_space": "bt709",
                    "color_primaries": "bt709",
                    "color_transfer": "bt709",
                    "sample_aspect_ratio": "1:1",
                    "avg_frame_rate": "24/1",
                    "r_frame_rate": "24/1",
                    "start_pts": 0,
                    "time_base": "1/24000",
                    "duration_ts": 144000,
                },
                {
                    "codec_name": "aac",
                    "channels": 2,
                    "sample_rate": "48000",
                    "start_pts": 0,
                    "time_base": "1/48000",
                    "duration_ts": 288000,
                },
            ],
        }
        self.packets = [
            {"pts": 1000 * i, "duration": 1000, "flags": "K_" if not i % 48 else "__"}
            for i in range(144)
        ]

    def test_bounded_camera_master(self):
        self.assertEqual(lake.SHOT, axis_shade.SHOTS[17])
        self.assertEqual(lake.FIRST - lake.film.FIRST, 76 * 24)
        self.assertEqual(lake.LENGTH, 144)
        self.assertEqual(lake.LAST + 1, axis_shade.SHOTS[18]["first"])
        self.assertTrue({57849, 57911} <= set(native_pass.pilot_frames(18)))
        self.assertNotEqual(lake.RAW, lake.POST)
        self.assertNotEqual(lake.VIDEO, lake.axis.CLIP)

    def test_decode_order(self):
        self.packets[1:4] = [self.packets[i] for i in (3, 1, 2)]
        lake.stream(self.probe, self.packets, 144)

    def test_reject_truncation_and_bad_timing(self):
        for n, key, value in (
            (0, "flags", "__"),
            (42, "pts", 43000),
            (143, "duration", 999),
        ):
            packets = copy.deepcopy(self.packets)
            packets[n][key] = value
            with self.subTest(frame=n), self.assertRaises(AssertionError):
                lake.stream(self.probe, packets, 144)
        with self.assertRaises(AssertionError):
            lake.stream(self.probe, self.packets[:-1], 144)

    def test_reject_wrong_delivery(self):
        for n, key, value in (
            (0, "width", 1920),
            (0, "color_transfer", "smpte2084"),
            (0, "sample_aspect_ratio", "8:9"),
            (0, "color_range", "pc"),
            (1, "duration_ts", 287999),
            (1, "start_pts", 1024),
        ):
            probe = copy.deepcopy(self.probe)
            probe["streams"][n][key] = value
            with self.subTest(stream=n, field=key), self.assertRaises(AssertionError):
                lake.stream(probe, self.packets, 144)
        self.probe["format"]["tags"]["comment"] = ""
        with self.assertRaises(AssertionError):
            lake.stream(self.probe, self.packets, 144)


if __name__ == "__main__":
    unittest.main()
