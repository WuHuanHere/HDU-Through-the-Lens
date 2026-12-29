"""No media required: guard native frame intervals, provenance and authoring."""

import copy
import unittest

import native_excerpts as takes


class Excerpts(unittest.TestCase):
    def test_selection(self):
        self.assertEqual(set(takes.NAMES), {5, 14, 15, 17})
        durations = {5: 4, 14: 3, 15: 4, 17: 10}
        paths = set()
        for i, seconds in durations.items():
            video, proof = takes.files(i)
            self.assertEqual(video.parent, takes.lake_cut.VIDEO.parent)
            self.assertTrue(video.name.endswith("-3840.mp4"))
            self.assertNotIn(video, paths)
            self.assertNotIn(proof, paths)
            paths.update([video, proof])
            shot = takes.native_pass.SHOTS[i - 1]
            self.assertEqual(shot["last"] + 1 - shot["first"], 24 * seconds)
        with self.assertRaises(KeyError):
            takes.files(13)

    def test_timing_and_sources(self):
        fixed = {
            "range": [57345, 57416],
            "source_sha256": "spec",
            "no_graphics": True,
            "code": {"compare_light": "match", "verify_detail": "edges"},
        }

        def quality(key, **values):
            return {
                "receipt_sha256": "post",
                "spec_sha256": "spec",
                "script_sha256": key,
                **values,
            }

        row = dict(
            fixed,
            decoded=72,
            pts_checked=72,
            audio={"pcm_samples": 144000},
            accepted_batches=37,
            accepted_s=6390.0,
            frames_sha256="1" * 64,
            post_sha256="post",
            largest_error_and_frame=[1, 57361],
            median_mean_abs_error=0.78,
            quality={
                "matched": quality("match", valid_triples=70, triples=70),
                "detail": quality("edges", interior_frames=70, max_abs_change=5),
            },
        )
        takes.validate(row, fixed)
        for key, value in (
            ("decoded", 71),
            ("pts_checked", 73),
            ("audio", {"pcm_samples": 143999}),
            ("largest_error_and_frame", [1, 57417]),
            ("source_sha256", "other"),
            ("post_sha256", "other"),
            ("no_graphics", False),
        ):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                takes.validate({**row, key: value}, fixed)
        for tag, key, value in (
            ("detail", "interior_frames", 69),
            ("detail", "max_abs_change", 8),
            ("matched", "triples", 72),
            ("matched", "valid_triples", 0),
            ("matched", "script_sha256", "unrelated"),
        ):
            changed = copy.deepcopy(row)
            changed["quality"][tag][key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                takes.validate(changed, fixed)


if __name__ == "__main__":
    unittest.main()
