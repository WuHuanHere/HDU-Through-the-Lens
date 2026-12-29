"""Test what is allowed to vary between two independent Blender saves."""

import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import axis_rebuild as comparison


class Rehearsal(unittest.TestCase):
    def test_scene_metadata_is_bound_before_comparison(self):
        with tempfile.TemporaryDirectory() as base:
            path = Path(base) / "report.json"

            def read(name, frame=57237, issues=None):
                path.write_text(
                    json.dumps(
                        {"frame": frame, "scene_sha256": name, "issues": issues or []}
                    )
                )
                return comparison.read_bound(path, name)

            key = read("delivery")
            self.assertEqual(key, read("rebuild"))
            with self.assertRaises(ValueError):
                comparison.read_bound(path, "delivery")
            with self.assertRaises(ValueError):
                read("rebuild", issues=["collision"])
            with self.assertRaises(ValueError):
                comparison.require_equivalent(
                    {"axis": key}, {"axis": read("rebuild", 57238)}
                )

    def test_npz_file_order_does_not_hide_a_member_change(self):
        with tempfile.TemporaryDirectory() as base:
            path = Path(base) / "sample.npz"

            def array_hash(items):
                with ZipFile(path, "w") as archive:
                    for key, data in items:
                        archive.writestr(key, data)
                return comparison.arrays(path)

            data = [("alpha.npy", b"one"), ("beta.npy", b"two")]
            first = array_hash(data)
            self.assertEqual(first[0], 2)
            self.assertEqual(first, array_hash(reversed(data)))
            self.assertNotEqual(first, array_hash([data[0], ("beta.npy", b"other")]))
            self.assertNotEqual(first, array_hash([data[0], ("gamma.npy", b"two")]))
            with self.assertRaises(ValueError):
                array_hash([("unknown", b"bytes")])


if __name__ == "__main__":
    unittest.main()
