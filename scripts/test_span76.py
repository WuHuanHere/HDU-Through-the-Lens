"""No media, network, Blender, OpenCV or rendering needed."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import axis_desk
import final76
import span_cut76 as cut
import span_finish76 as film
import span_join76 as join
import span_motion76 as motion
import span_post76 as post
import span_render76 as render


class NativeSpan(unittest.TestCase):
    def test_motion_excludes_all_seven_cut_boundaries(self):
        rows = []
        for item in cut.SHOTS:
            count = item["last"] - item["first"] + 1
            rows.append(
                {
                    "name": item["name"],
                    "frames": count,
                    "triples": count - 2,
                    "median": {"p95": 1.3, "coverage": 0.9},
                    "worst": {"frame": item["first"] - cut.START + 2, "hot": 0.5},
                }
            )
        smaller = copy.deepcopy(rows)
        for row in smaller:
            row["worst"]["frame"] += 984
        common = {"method": "test", "wh": [640, 360], "trim_frames": [0, 0]}
        hd = dict(
            **common,
            source=str(final76.VIDEO),
            frames=2304,
            shots=[None] * 10 + smaller,
        )
        trial = dict(**common, source=str(cut.VIDEO), frames=984, shots=rows)
        with patch.object(motion, "doc", return_value=hd):
            matches = motion.compare(trial)
            self.assertEqual(sum(row["triples"] for row in matches), 968)
            self.assertEqual(matches[2]["peak_frames_hd_4k"], [57154, 57154])
            rows[0]["worst"]["frame"] = 120
            with self.assertRaises(AssertionError):
                motion.compare(trial)

    def test_desk_uses_the_existing_3d_clock(self):
        selected = tuple(map(str, final76.CHOICE))
        modes = axis_desk.players(False, selected, selected, span=True)
        self.assertEqual(modes["span"]["src"], "xiasha76-axis/library-to-lake-4k.mp4")
        self.assertEqual([modes["span"][key] for key in ("a", "b")], [56985, 57968])
        self.assertEqual(modes["master"]["a"], 56001)
        self.assertNotIn("span", axis_desk.players(True))
        with self.assertRaises(ValueError):
            axis_desk.players(False, span=True)

    def test_ranges_reuse_all_pilots(self):
        self.assertEqual(set(render.PILOT), {11, 12, 16})
        sizes = []
        for n in render.PILOT:
            first, count = join.extent(n)
            ranges = render.ranges(n)
            self.assertEqual(ranges[0], list(render.frames(n)[::2]))
            positions = [f for a, b in ranges for f in range(a, b + 1)]
            self.assertEqual(sorted(positions), list(range(first, first + count)))
            self.assertEqual(positions[:3], list(render.frames(n)))
            sizes.append(count)
        self.assertEqual(sizes, [120, 48, 72])
        self.assertEqual(sum(sizes) - 9, 231)
        self.assertEqual(set(film.KEPT) | set(post.NEW), set(film.ORDER))
        self.assertTrue(set(film.KEPT).isdisjoint(post.NEW))
        for n in (13, 14, 15, 17, 18):
            with self.assertRaises(ValueError):
                render.shot(n)

    def test_complete_edit(self):
        self.assertEqual(join.window(range(11, 19)), (56985, 984))
        self.assertEqual(join.window((13, 14, 15)), (57153, 360))
        self.assertEqual(join.window((16,)), (57513, 72))
        self.assertEqual(film.SIZE, (3840, 2160))
        self.assertEqual(film.VIDEO, cut.VIDEO)
        self.assertEqual(film.REPORT, cut.MEDIA)
        self.assertEqual(film.SHOTS, cut.SHOTS)
        for broken in (
            (),
            (10, 11),
            (18, 19),
            (11, 13),
            (13, 12),
            (12, 12),
            (11, 11, 12),
        ):
            with self.assertRaises(ValueError):
                join.window(broken)

    def test_continuous_local_mix(self):
        self.assertEqual(
            join.trim(*join.window(film.ORDER)),
            "atrim=start_sample=1968000:end_sample=3936000,asetpts=PTS-STARTPTS,"
            "afade=t=in:ss=0:ns=1440,afade=t=out:ss=1963200:ns=4800",
        )
        with self.assertRaises(AssertionError):
            join.trim(56000, 984)

    def test_keyframe_payload_and_dts(self):
        original = [
            {"pts": 0, "dts": -2000, "data_hash": "A", "flags": "K_", "duration": 1000},
            {"pts": 1000, "dts": 0, "data_hash": "B", "flags": "__", "duration": 1000},
        ]
        later = copy.deepcopy(original)
        for packet in later:
            for key in ("pts", "dts"):
                packet[key] += 120000
        self.assertEqual(join.payload(original, 0), join.payload(later, 120))
        later[1]["dts"] += 1000
        self.assertNotEqual(join.payload(original, 0), join.payload(later, 120))
        for i, key, value in (
            (0, "flags", "__"),
            (0, "pts", 1000),
            (1, "duration", 999),
        ):
            wrong = copy.deepcopy(original)
            wrong[i][key] = value
            with self.assertRaises(ValueError):
                join.payload(wrong, 0)
        with self.assertRaises(ValueError):
            join.payload([], 0)

    def test_no_playlist_injection(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            folder = Path(tmp)
            clip = folder / "lake's copy.mp4"
            clip.touch()
            self.assertEqual(join.path_line(clip).count("\n"), 1)
            self.assertIn("lake'\\''s copy", join.path_line(clip))
            for name in ("a\nb.mp4", "a\rb.mp4", "a.mkv"):
                path = folder / name
                path.touch()
                with self.assertRaises(ValueError):
                    join.path_line(path)
            alias = folder / "loop.mp4"
            alias.symlink_to(clip)
            with self.assertRaises(ValueError):
                join.path_line(alias)

    def test_shade_at_same_frame_and_pulse(self):
        original = [
            {"frame": n, "mean": 80, "below_6_pct": float(n == 57437) * 4}
            for n in range(57417, 57513)
        ]
        graded = [
            {**r, "mean": 80.5, "below_6_pct": 1 + float(r["frame"] == 57447)}
            for r in original
        ]
        result = post.shade_metrics(original, graded)
        self.assertEqual(result["same_frame_after"]["frame"], 57437)
        self.assertEqual(result["after_peak"]["frame"], 57447)
        self.assertEqual(result["max_added_pulse"], 0)
        with self.assertRaises(AssertionError):
            post.shade_metrics(original, original)
        graded[40]["mean"] += 1
        with self.assertRaises(AssertionError):
            post.shade_metrics(original, graded)

    def test_timeline_cues(self):
        self.assertEqual((cut.position(56985), cut.position(57968)), (1, 984))
        for n in (56984, 57969):
            with self.assertRaises(ValueError):
                cut.position(n)
        self.assertEqual(len(cut.markers()), 11)
        self.assertEqual(cut.markers()["穿柱"], 253)
        self.assertEqual(cut.markers()["起跑"], 709)
        self.assertEqual(cut.markers()["越肩"], 739)
        self.assertEqual(len(cut.points()), 27)
        self.assertEqual(cut.markers(), json.loads(json.dumps(cut.markers())))
        for shot in cut.SHOTS:
            self.assertIn(shot["first"], cut.points())
            self.assertIn(shot["last"], cut.points())


if __name__ == "__main__":
    unittest.main()
