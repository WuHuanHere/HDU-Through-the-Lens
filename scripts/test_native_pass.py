"""Small, media-free checks for a partial trial and selective reassembly."""

import itertools
import unittest
from pathlib import Path
from unittest.mock import patch

import axis_shade
import axis_uhd
import native_pass as take
import produce_sky
import rooms_study
import splice_detail as splice
from campus_edit import FIRST, LAST, TOTAL


class Trials(unittest.TestCase):
    def test_independent_ranges(self):
        paths = {
            rooms_study.BASE,
            axis_uhd.RAW,
            axis_uhd.STUDY,
            axis_uhd.POST,
            axis_uhd.FEATURE,
        }
        for number in take.CENTRES:
            self.assertNotIn(take.folder(number), paths)
            paths.add(take.folder(number))
            shot = take.SHOTS[number - 1]
            pilot = take.pilot_frames(number)
            all_frames = list(range(shot["first"], shot["last"] + 1))
            self.assertEqual(len(set(pilot)), 3 * len(take.CENTRES[number]))
            spec = {
                "ranges": take.intervals(number),
                "shots": [
                    dict(row, light=row["weather"], samples=72) for row in take.SHOTS
                ],
            }
            for batch in (1, 2):
                work = list(produce_sky.split(spec, batch))
                self.assertTrue(
                    all(n == number and samples == 72 for n, _, _, samples in work)
                )
                frames = [i for _, a, b, _ in work for i in range(a, b + 1)]
                self.assertEqual(frames[: len(pilot)], pilot)
                self.assertEqual(sorted(frames), all_frames)
                # A restart with a different batch size must not replay the pilots.
                for count in (0, 1, len(pilot) - 1, len(pilot)):
                    cache = {str(i) for i in pilot[:count]}
                    missing = [
                        i
                        for _, a, b, _ in work
                        for c, d in produce_sky.gaps(a, b, cache)
                        for i in range(c, d + 1)
                    ]
                    self.assertEqual(missing, frames[count:])

    def test_reject_invalid_triples(self):
        for centres in ((57967, 57966), (57825,), (57968,), (57911, 57911)):
            with patch.dict(take.CENTRES, {18: centres}), self.assertRaises(ValueError):
                take.intervals(18)
        with self.assertRaises(ValueError):
            take.folder(13)

    def test_masks_per_shot(self):
        self.assertEqual(set(splice.AVAILABLE) & set(axis_shade.GAINS), {15})
        for n in splice.AVAILABLE:
            before = axis_shade.CONVERT + ","
            if n == 15:
                before += axis_shade.lut(15) + ","
            self.assertEqual(
                splice.transfer(n), before + axis_shade.MARK + ",setsar=1/1"
            )
        with self.assertRaises(ValueError):
            splice.transfer(8)

    def test_cut_boundaries_and_inputs(self):
        for bad in ((), (4,), (13, 8), (12, 14), (1, 21)):
            with self.assertRaises(ValueError):
                splice.cuts(bad)
        for count in range(1, len(splice.AVAILABLE) + 1):
            for selected in itertools.combinations(splice.AVAILABLE, count):
                spans = splice.cuts(selected)
                self.assertEqual(spans[0][0], FIRST)
                self.assertEqual(sum(b for _, b, _ in spans), TOTAL)
                self.assertEqual(spans[-1][0] + spans[-1][1], LAST + 1)
                inserts = {n: Path(f"only-this-shot-{n}") for n in selected}
                deck = splice.Deck(inserts)
                self.assertEqual(
                    [n for _, _, n in spans if n is not None], list(selected)
                )
                for i, row in enumerate(take.SHOTS, 1):
                    for f in (row["first"], row["last"]):
                        filename = f"{f}.png"
                        self.assertEqual(
                            deck / filename,
                            inserts.get(i, axis_shade.FRAMES) / filename,
                        )


if __name__ == "__main__":
    unittest.main()
