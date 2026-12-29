"""Check duration accounting without requiring the raw PNGs."""

import unittest
from copy import deepcopy

from cache_cost76 import measure


class CacheTiming(unittest.TestCase):
    def setUp(self):
        self.rows = {
            str(frame): {"seconds": n, "samples": 72, "batch": name}
            for frame, n, name in [(1, 1, "ab"), (2, 4, "ab"), (3, 2, "c")]
        }
        self.stages = {
            "ab": {"first": 1, "last": 2, "elapsed": 6, "exit": 0, "samples": 72},
            "c": {"first": 3, "last": 3, "elapsed": 3, "exit": 0, "samples": 72},
            "crash": {"first": 3, "last": 3, "elapsed": 10, "exit": 1, "samples": 72},
            "bad_log": {"first": 3, "last": 3, "elapsed": 3, "exit": 0, "samples": 72},
            "incomplete": None,
        }

    def test_frame_work_is_nested_and_retries_are_separate(self):
        result = measure(self.rows, self.stages)
        self.assertEqual(result["accepted_process_s"], 9)
        self.assertEqual(result["accepted_render_s"], 7)
        self.assertEqual(result["median_frame_s"], 2)
        self.assertEqual((result["accepted_batches"], result["frames"]), (2, 3))
        self.assertEqual(result["other_finished_process_s"], 13)
        self.assertEqual(result["other_finished_batches"], 2)
        self.assertEqual(result["batches_without_status"], 1)

    def test_a_registered_batch_must_be_complete_and_clean(self):
        for k, value in [
            ("exit", 1),
            ("last", 3),
            ("samples", 12),
            ("elapsed", float("inf")),
        ]:
            bad = deepcopy(self.stages)
            bad["ab"][k] = value
            with self.subTest(key=k), self.assertRaises(AssertionError):
                measure(self.rows, bad)
        bad = deepcopy(self.stages)
        bad["ab"] = None
        with self.assertRaises(AssertionError):
            measure(self.rows, bad)
        del bad["ab"]
        with self.assertRaises(AssertionError):
            measure(self.rows, bad)

    def test_corrupt_frame_duration_is_rejected(self):
        for n in [float("nan"), -1, 0, 11]:
            bad = deepcopy(self.rows)
            bad["1"]["seconds"] = n
            with self.subTest(seconds=n), self.assertRaises(AssertionError):
                measure(bad, self.stages)


if __name__ == "__main__":
    unittest.main()
