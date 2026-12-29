import unittest

import master_levels76 as levels


class Extremes(unittest.TestCase):
    def rows(self, values):
        return [
            {
                "frame": 1 + i,
                "mean": 100,
                levels.DARK: d,
                levels.LIGHT: 0,
                "dark_cells": 0,
                "bright_cells": 0,
            }
            for i, d in enumerate(values)
        ]

    def test_peak_may_move(self):
        cuts = [
            {"first": 1, "last": 3, "name": "first"},
            {"first": 4, "last": 6, "name": "second"},
        ]
        original = levels.film_tones.summary(self.rows([3, 7, 5, 4, 1, 3]), cuts)
        ans = levels.comparisons(self.rows([1, 2, 4, 3, 1, 2]), cuts, original)
        self.assertEqual(
            [
                (x["frame"], x["original"], x["master"])
                for x in ans[0]["extrema"]
                if x["measure"] == levels.DARK
            ],
            [(2, 7, 2), (3, 5, 4)],
        )
        self.assertEqual(len(ans[1]["extrema"]), 2)

    def test_refuse_incomplete_or_changed_report(self):
        cuts = [{"first": 1, "last": 3, "name": "one"}]
        rows = self.rows([1, 3, 1])
        original = levels.film_tones.summary(rows, cuts)
        with self.assertRaises(AssertionError):
            levels.comparisons(rows[:-1], cuts, original)
        original["shots"][0][levels.DARK]["frame"] = 3
        with self.assertRaises(AssertionError):
            levels.comparisons(rows, cuts, original)


if __name__ == "__main__":
    unittest.main()
