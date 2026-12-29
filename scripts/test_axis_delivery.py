"""Offline checks for the film, stills and navigation. No renderer required."""

import copy
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import axis_clips
import axis_compare
import axis_desk
import axis_edit
import axis_plates as plates
import axis_pulse
import axis_uhd
import numpy as np
from campus_edit import FIRST, LAST
from phenology import CONTROLS, time, year
from roam_film import optical_table


def fixture(at, when, optics):
    """Independent yaw, pitch and roll composition from the web viewer angles."""
    xyz, yaw, tilt, bank, lens = optics[:3], *map(math.radians, optics[3:6]), optics[6]
    pitch = tilt + math.pi / 2
    ci, si = math.cos(pitch / 2), math.sin(pitch / 2)
    a, b = (bank - yaw) / 2, (bank + yaw) / 2
    q = [ci * math.cos(a), si * math.cos(b), -si * math.sin(b), ci * math.sin(a)]
    cy, sy = math.cos(yaw), math.sin(yaw)
    cf, sf = math.cos(tilt), math.sin(tilt)
    cb, sb = math.cos(bank), math.sin(bank)
    shot = axis_uhd.SHOT
    p, target, _ = axis_edit.pose(shot, at)
    sun, light = year(time(when))
    return {
        "revision": "xiasha76",
        "width": 3840,
        "height": 2160,
        "samples": 128,
        "tile_size": 1536,
        "pose_at": at,
        "season_at": when,
        "source": "D13 Street",
        "lens": lens,
        "sensor": 36,
        "fstop": shot["fstop"],
        "focus": math.dist(p, target),
        "eye": xyz,
        "quaternion": q,
        "forward": [sy * cf, cy * cf, sf],
        "up": [-sy * sf * cb - cy * sb, -cy * sf * cb + sy * sb, cf * cb],
        "calendar": dict(zip(CONTROLS, sun, strict=True)),
        "sun": light[2],
        "exposure": light[6],
    }


class Stills(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        table = optical_table(axis_edit)
        cls.views = {}
        for key in plates.SPECIMENS:
            at, when = map(int, key.split("-"))
            pose = fixture(at, when, table[at - FIRST])
            cls.views[key] = {"sha256": key, "pose": pose}
        cls.spec = {
            "revision": "xiasha76",
            "width": 3840,
            "height": 2160,
            "samples": 128,
            "tile_size": 1536,
        }

    def test_lens_and_weather_are_independent(self):
        self.assertEqual(len(self.views), 8)
        self.assertEqual(len(set(plates.SPECIMENS.values())), 8)
        plates.same_cameras(self.views)
        for key, info in self.views.items():
            plates.check_pose(info["pose"], self.spec, key)

    def test_reject_wrong_orientation_or_time(self):
        key = "57161-57338"
        for field, value in {
            "quaternion": [1, 0, 0, 0],
            "up": [0, 0, 1],
            "eye": [0, 0, 0],
            "sun": 6.15,
            "exposure": 0.136,
            "season_at": 57161,
            "lens": 17,
            "focus": 1,
            "width": 1920,
        }.items():
            wrong = {**self.views[key]["pose"], field: value}
            with self.subTest(field=field), self.assertRaises(AssertionError):
                plates.check_pose(wrong, self.spec, key)

    def test_reject_copy_or_drift(self):
        for field in ("pose", "sha256"):
            changed = copy.deepcopy(self.views)
            if field == "pose":
                changed["57280-57272"][field]["focus"] += 0.00001
            else:
                changed["57280-57272"][field] = changed["57161-57272"][field]
            with self.subTest(field=field), self.assertRaises(AssertionError):
                plates.same_cameras(changed)


class Screening(unittest.TestCase):
    def test_native_stills(self):
        pairs = axis_desk.native_files()
        self.assertEqual(set(pairs), {5, 13, 14, 15, 17, 18})
        self.assertEqual(set(pairs), set(axis_desk.STILL_FRAMES))
        total, seen = 0, set()
        for number in pairs:
            shot = list(axis_edit.edit())[number - 1]
            a, b = shot["first"], shot["last"]
            total += b - a + 1
            paths = axis_desk.native_stills(number)
            self.assertEqual(paths[0].name, "frames.json")
            self.assertIn(
                axis_desk.DETAIL_CUES[number][1], axis_desk.STILL_FRAMES[number]
            )
            for path in paths[1:]:
                self.assertTrue(a <= int(path.stem) <= b)
                self.assertEqual(path.suffix, ".png")
                self.assertNotIn(path, seen)
                seen.add(path)
        self.assertEqual((total, len(seen)), (840, 19))
        self.assertTrue(set(axis_desk.MOMENTS) <= set(axis_desk.STILL_FRAMES[13]))

    def test_native_original_reject_wrong_cache(self):
        with tempfile.TemporaryDirectory(dir=".") as root:
            base = Path(root).resolve().relative_to(Path.cwd())
            number = 5
            shot = list(axis_edit.edit())[number - 1]
            a, b = shot["first"], shot["last"]
            frame = base / "56480.png"
            header = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
            frame.write_bytes(
                header + (3840).to_bytes(4, "big") + (2160).to_bytes(4, "big")
            )
            h = hashlib.sha256(frame.read_bytes()).hexdigest()
            rows = {str(i): {"sha256": h, "samples": 72} for i in range(a, b + 1)}
            listing = base / "frames.json"
            listing.write_text(json.dumps(rows))
            record = {"range": [a, b], "frames_sha256": axis_desk.digest(listing)}
            with patch("axis_desk.native_root", return_value=base):
                self.assertEqual(
                    axis_desk.verify_frames(number, record), [listing, frame]
                )
                with self.assertRaises(FileNotFoundError):
                    axis_desk.verify_frames(number, record, all_frames=True)
                with self.assertRaises(AssertionError):
                    axis_desk.verify_frames(number, {**record, "range": [a, b - 1]})
                frame.write_bytes(header + bytes(8))
                with self.assertRaises(AssertionError):
                    axis_desk.verify_frames(number, record)
                rows["56480"]["sha256"] = axis_desk.digest(frame)
                listing.write_text(json.dumps(rows))
                with self.assertRaises(AssertionError):
                    axis_desk.verify_frames(number, record)
                record["frames_sha256"] = axis_desk.digest(listing)
                with self.assertRaises(AssertionError):
                    axis_desk.verify_frames(number, record)

    def test_pillar_and_exposure(self):
        # A pillar leaves the image on the left. The centre stays constant.
        flat = np.full((3, 4), 115.0)
        left = flat.copy()
        left[:, 0] -= 36
        pulse = axis_pulse.spatial(flat, left, flat)
        self.assertEqual(pulse, {"centre": 0, "sides": -18, "field": -9})
        self.assertEqual(set(axis_pulse.spatial(flat, flat + 3, flat).values()), {3})
        self.assertEqual(
            set(axis_pulse.spatial(flat - 2, flat, flat + 2).values()), {0}
        )
        windows = [
            n
            for key, (a, b) in axis_pulse.SPANS.items()
            if key != "all"
            for n in range(a, b + 1)
        ]
        self.assertEqual(windows, list(axis_compare.FRAMES)[1:-1])
        a, b = axis_pulse.SPANS["gate"]
        self.assertLess(a, 57237)
        self.assertGreater(b, 57237)

    def test_alternate_print_controls(self):
        import splice_detail

        selected = splice_detail.AVAILABLE
        self.assertEqual(set(selected), set(axis_desk.DETAIL_CUES))
        mocks = axis_desk.players(True, selected)
        self.assertTrue(all(not v["src"] for v in mocks.values()))
        modes = axis_desk.players(False, tuple(reversed(selected)))
        self.assertEqual(len({v["src"] for v in modes.values()}), 6)
        fine = modes["detail"]
        self.assertEqual((fine["a"], fine["b"]), (FIRST, LAST))
        self.assertEqual(fine["src"], "xiasha76-axis/campus-detail.mp4")
        for cue, number in zip(fine["cues"], selected, strict=True):
            shot = list(axis_edit.edit())[number - 1]
            self.assertEqual(cue["code"], f"D{number:02d}")
            self.assertTrue(shot["first"] <= cue["frame"] <= shot["last"])
        self.assertEqual(
            [c["code"] for c in axis_desk.players(False, [18, 13])["detail"]["cues"]],
            ["D13", "D18"],
        )

    def test_sync_and_audio(self):
        modes = axis_desk.players(False)
        self.assertEqual((modes["film"]["a"], modes["film"]["b"]), (FIRST, LAST))
        self.assertEqual(tuple(axis_compare.KEYS), ("reference", "seasons"))
        self.assertEqual(axis_compare.SOUND.name, axis_clips.CASES["seasons"][2])
        self.assertEqual(axis_uhd.ranges(False), [[57153, 57344]])
        self.assertEqual(axis_uhd.ranges(True), [[i, i] for i in axis_uhd.PILOT])
        self.assertEqual(len({x["src"] for x in modes.values()}), 5)
        self.assertEqual((modes["shade"]["a"], modes["shade"]["b"]), (FIRST, LAST))
        self.assertEqual(modes["shade"]["src"], "xiasha76-axis/under-canopy.mp4")
        self.assertTrue(all(not x["src"] for x in axis_desk.players(True).values()))
        for key, count in (("seasons", 192), ("compare", 192), ("context", 312)):
            src = modes[key]
            self.assertEqual(src["b"] - src["a"] + 1, count)
            offset = 48 if key == "context" else 0
            self.assertEqual(src["a"] + offset + 7 * 12, 57237)
            self.assertEqual(src["b"] - (72 if offset else 0), 57344)

    def test_map_and_camera_boundaries(self):
        data = axis_desk.routes(False)
        self.assertEqual(len(data["path"]), 2304)
        self.assertEqual(len(data["shots"]), 21)
        self.assertEqual(data["shots"][12]["name"], axis_edit.SECTION)
        self.assertEqual([x[0] for x in data["previous"]], list(axis_compare.FRAMES))
        self.assertTrue(
            {"三省问天", "图书馆", "信义楼", "藤廊"} <= data["marks"].keys()
        )
        for shot in data["shots"]:
            self.assertEqual(shot["b"] + 1 - shot["a"], shot["beats"] * 12)
            self.assertEqual(data["path"][shot["a"] - FIRST][0], shot["a"])
        for f in axis_desk.MOMENTS:
            self.assertIn(f, axis_compare.FRAMES)
        self.assertTrue(set(plates.PLACES.values()) <= set(axis_desk.MOMENTS))


if __name__ == "__main__":
    unittest.main()
