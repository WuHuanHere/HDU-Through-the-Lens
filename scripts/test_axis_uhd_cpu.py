"""CPU OIDN receipts, independent of installed GPU and OIDN libraries."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import axis_uhd as uhd
import axis_uhd_finish as finish


class CpuUhd(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.stage = Path(folder.name)
        library = self.stage / "cpu"
        library.write_bytes(b"local OIDN library fixture")
        cpu = patch.object(uhd, "CPU_LIBRARY", library)
        cpu.start()
        self.addCleanup(cpu.stop)
        self.spec = {
            "revision": uhd.EDITION,
            "width": 3840,
            "height": 2160,
            "sha256": "fixture",
            "tile_size": uhd.TILE,
            "compositor": "CPU FULL",
            "denoise_device": "CPU",
            "oidn_budget": {"maxMemoryMB": 300},
            "cpu_oidn_sha256": uhd.core.digest(library),
            "shots": [{}] * 12 + [{"samples": uhd.SAMPLES}],
        }
        self.log = self.stage / "blender.log"
        self.clean = "\n".join([
            "TBB SOFT 4000", "DEVICE OPTIX ['test']", "DENOISE CPU",
            "LOCKED xiasha76 [57153, 57154] 3840 72", f"TILE {uhd.TILE}",
            "COMPOSITOR CPU FULL", uhd.MARK, uhd.MARK, uhd.MARK,
            "RENDER /fixture/57153.png 112.1",
            "COMPOSITOR CPU FULL", "RENDER /fixture/57154.png 105.7",
            "Blender quit", "",
        ])
        self.log.write_text(self.clean)
        self.event = {"exit": 0, "first": 57153, "last": 57154, "samples": 72}
        self.status = self.stage / "status.json"
        self.status.write_text(json.dumps(self.event))

    def test_scoped_and_reversible(self):
        for module in (uhd.core, finish.film):
            previous = module.clean_times
            self.assertEqual(previous(self.stage, self.spec), {})
            with self.assertRaisesRegex(ValueError, "cancel"):
                with uhd.cpu_logs(module):
                    self.assertEqual(module.clean_times(self.stage, self.spec),
                                     {"57153": 112.1, "57154": 105.7})
                    raise ValueError("cancel")
            self.assertIs(module.clean_times, previous)
            self.assertEqual(self.spec["oidn_budget"], {"maxMemoryMB": 300})

    def test_false_success_and_changed_recipe(self):
        for mark in ("DENOISE CPU", "DEVICE OPTIX", "TBB SOFT 4000",
                     "COMPOSITOR CPU FULL", "LOCKED", "TILE", uhd.MARK, "Blender quit"):
            with self.subTest(mark=mark):
                self.log.write_text(self.clean.replace(mark, "", 1))
                self.assertEqual(uhd.cpu_times(self.stage, self.spec), {})
        for fault in ("| ERROR OIDN error: out of memory", "DENOISE GPU", "Error: CUDA error"):
            self.log.write_text(self.clean + fault)
            self.assertEqual(uhd.cpu_times(self.stage, self.spec), {})
        self.log.write_text(self.clean)
        for key, value in (("cpu_oidn_sha256", "unknown"), ("denoise_device", "GPU"),
                           ("oidn_budget", {"maxMemoryMB": 400})):
            self.assertEqual(uhd.cpu_times(self.stage, {**self.spec, key: value}), {})
        for fault in ({"exit": 1}, {"last": 57155}, {"samples": 48}):
            self.status.write_text(json.dumps({**self.event, **fault}))
            self.assertEqual(uhd.cpu_times(self.stage, self.spec), {})

    def test_portable_receipt_requires_three_proven_positions(self):
        trial = {
            "wh": [3840, 2160], "scene_sha256": self.spec["sha256"], "samples": 72,
            "tests": {str(i): {} for i in uhd.PILOT}, "denoise_device": "CPU",
            "tile_size": uhd.TILE, "cpu_oidn_sha256": self.spec["cpu_oidn_sha256"],
        }
        with patch.object(finish, "doc", return_value=trial):
            finish.check_trial(self.spec)
            for key, bad in (("tests", {}), ("denoise_device", "GPU"), ("wh", [1920, 1080]),
                             ("tile_size", 4096), ("samples", 36), ("scene_sha256", "other")):
                with self.subTest(key=key), patch.dict(trial, {key: bad}):
                    with self.assertRaises(AssertionError):
                        finish.check_trial(self.spec)


if __name__ == "__main__":
    unittest.main()
