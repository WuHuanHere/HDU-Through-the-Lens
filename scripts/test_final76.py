"""Checks independent of media, GPU access or the actual render workstation."""

import copy
import unittest

import axis_desk
import detail_print
import final76 as finish
import frame_edit
import numpy as np
import playback76
import print_edit
import splice_detail


class Finish(unittest.TestCase):
    def test_edit_opens_with_the_correct_cut_and_retains_the_entire_shot_list(self):
        body = "24 fps\nCC BY 4.0\n0001–0096　56001–56096　D01\n"
        for frames in (True, False):
            heading = "逐光　/　HDU Through the Lens"
            if frames:
                heading += "　/　精细版无损剪辑"
            notes = finish.editor_notes(heading + "\n" + body, frames)
            self.assertNotIn("精细版", notes.splitlines()[0])
            self.assertIn("终剪", notes.splitlines()[0])
            self.assertEqual(notes.count(finish.LABEL), 1)
            self.assertTrue(notes.endswith(body))
            self.assertEqual("campus-master.mp4" in notes, not frames)
        with self.assertRaises(AssertionError):
            finish.editor_notes("Other project\n" + body, True)

    def test_frame_alignment(self):
        images = [np.zeros((16, 32), dtype=np.uint8) for _ in range(6)]
        for i, frame in enumerate(images):
            frame[:, 4 * i : 4 * i + 2] = 190
        offset = [frame + 7 for frame in images]
        result = playback76.compare(images, offset, 421)
        self.assertEqual(result["range"], [421, 426])
        self.assertEqual(result["maximum_centered_mae"][0], 0)
        self.assertGreater(result["smallest_margin"][0], 0)
        for i in (0, 2, 4):
            swapped = offset.copy()
            swapped[i], swapped[i + 1] = swapped[i + 1], swapped[i]
            with self.assertRaises(ValueError):
                playback76.compare(images, swapped, 421)

    def test_isolated_configuration(self):
        old = (
            detail_print.VIDEO,
            detail_print.REPORT,
            frame_edit.BLEND,
            print_edit.BLEND,
        )
        printed = finish.module("detail_print")
        frames = finish.module("frame_edit")
        edit = finish.module("print_edit")
        self.assertEqual(printed.REPORT, frames.DETAIL)
        self.assertEqual(printed.REPORT, edit.MEDIA)
        self.assertEqual(printed.VIDEO, edit.MOVIE)
        self.assertEqual(finish.destination()[0].name, printed.VIDEO.name)
        self.assertEqual(finish.destination()[1].name, printed.REPORT.name)
        self.assertEqual(printed.signature(), detail_print.signature())
        self.assertEqual(
            old,
            (
                detail_print.VIDEO,
                detail_print.REPORT,
                frame_edit.BLEND,
                print_edit.BLEND,
            ),
        )
        self.assertEqual(
            len({*old, printed.VIDEO, printed.REPORT, frames.BLEND, edit.BLEND}), 8
        )
        with self.assertRaises(ValueError):
            finish.module("../outside")

    def test_new_frames_only(self):
        def selected(shots):
            return {
                f
                for start, dur, index in splice_detail.cuts(shots)
                if index
                for f in range(start, start + dur)
            }

        all_images, delta = selected(finish.CHOICE), selected(finish.EXTRA)
        four = selected({13, 14, 15, 18})
        self.assertFalse(four & delta)
        self.assertEqual(all_images, four | delta)
        self.assertEqual((len(four), len(delta), len(all_images)), (504, 336, 840))
        self.assertTrue({57685, 57693, 57723, 56480} <= delta)
        self.assertTrue({57237, 57409, 57493, 57911} <= four)
        self.assertEqual(sorted(finish.CHOICE), sorted(axis_desk.native_files()))

    def test_film_modes(self):
        modes = axis_desk.players(False, [13, 14, 15, 18], finish.CHOICE)
        self.assertEqual(len(modes), 7)
        self.assertEqual(len({x["src"] for x in modes.values()}), 7)
        self.assertEqual(
            [cue["code"] for cue in modes["master"]["cues"]],
            ["D05", "D13", "D14", "D15", "D17", "D18"],
        )
        self.assertEqual(len(modes["detail"]["cues"]), 4)
        with self.assertRaises(AssertionError):
            axis_desk.players(False, [13], [13, 14, 15, 17])

    def test_images_must_improve(self):
        def track():
            return {"valid": 99, "old": {"p95": 2.0}, "new": {"p95": 1.75}}

        checks = {
            "triples": 100,
            "lk": {"original": track(), "trial": track()},
            "contrast": {"strong": {"pooled": 0.998}},
            "bias": {"largest": 0.32, "pulse": 0.09},
        }
        finish.quality(checks)
        for key, sub, bad in (
            ("lk", "original", {**track(), "valid": 94}),
            ("lk", "original", {**track(), "old": {"p95": 1.74}}),
            ("lk", "trial", {**track(), "new": {"p95": 2.05}}),
            ("contrast", "strong", {"pooled": 0.94}),
            ("bias", "pulse", 2.24),
            ("bias", "largest", 5),
        ):
            q = copy.deepcopy(checks)
            q[key][sub] = bad
            with self.subTest(key=key, sub=sub), self.assertRaises(AssertionError):
                finish.quality(q)


if __name__ == "__main__":
    unittest.main()
