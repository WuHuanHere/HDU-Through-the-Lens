"""Regression tests for the two different failure modes observed in 4K trials.

These are tiny data fixtures, independent of the Blender projects and of the GPU.
Run with .geo/bin/python scripts/test_produce_sky.py from the project root.
"""

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from produce_sky import clean_times, digest, inspect_png, load_records

CLEAN = """00:00.100 cycles | WARNING HIPEW initialization failed: Error opening HIP dynamic library
DEVICE OPTIX
DENOISE CPU
LOCKED xiasha72 [57336, 57336] 3840 28
RENDER /trial/57336.png 60.0
Blender quit
"""


class RenderChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.batch = self.out / "batches" / "57336-57336-42"
        self.batch.mkdir(parents=True)
        self.spec = {
            "denoise_device": "CPU",
            "ranges": [[57336, 57336]],
            "width": 160,
            "height": 90,
        }
        self.status = self.batch / "status.json"
        self.log = self.batch / "blender.log"
        self.write_event()
        self.png = self.out / "57336.png"
        fixture = Image.new("RGB", (160, 90))
        fixture.paste((130, 130, 130), (0, 0, 68, 90))
        fixture.save(self.png)
        self.manifest = {
            "57336": {
                "batch": self.batch.name,
                "seconds": 60.0,
                "sha256": digest(self.png),
            }
        }
        (self.out / "frames.json").write_text(json.dumps(self.manifest))

    def write_event(self, log=CLEAN, status=0):
        self.status.write_text(
            json.dumps({"first": 57336, "last": 57336, "exit": status})
        )
        self.log.write_text(log)

    def test_good(self):
        self.assertEqual({"57336": 60}, clean_times(self.batch, self.spec))
        self.assertEqual(self.manifest, load_records(self.out, self.spec, True))

    def test_exit_diagnostic(self):
        from produce_sky import SHUTDOWN

        trailer = SHUTDOWN + "\n"
        self.write_event(CLEAN + trailer)
        self.assertEqual({"57336": 60}, clean_times(self.batch, self.spec))
        for bad in (
            CLEAN.replace("Blender quit", SHUTDOWN + "\nBlender quit"),
            CLEAN + trailer + "Error: OIDN error\n",
            CLEAN + trailer.replace("0.000031", "2.000000"),
            CLEAN.replace("RENDER", "Error: OIDN error\nRENDER") + trailer,
        ):
            self.write_event(bad)
            self.assertEqual({}, clean_times(self.batch, self.spec))
        self.write_event(CLEAN + trailer, status=1)
        self.assertEqual({}, clean_times(self.batch, self.spec))

    def test_budgeted_filters(self):
        from oidn_budget import MARK

        self.spec.update(
            denoise_device="GPU", tile_size=4096, oidn_budget={"maxMemoryMB": 300}
        )
        log = CLEAN.replace("DENOISE CPU", "DENOISE GPU\nTILE 4096")
        for n in range(3):
            self.write_event(log + (MARK + "\n") * n)
            self.assertEqual({}, clean_times(self.batch, self.spec))
        expected = log + (MARK + "\n") * 3
        self.write_event(expected)
        self.assertEqual({"57336": 60}, clean_times(self.batch, self.spec))
        self.write_event(expected.replace("4096", "2048"))
        self.assertEqual({}, clean_times(self.batch, self.spec))

    def test_compositing_requires_one_record_per_frame(self):
        self.spec.update(compositor="CPU FULL")
        for count in range(3):
            log = CLEAN.replace(
                "DENOISE CPU", "DENOISE CPU\n" + "COMPOSITOR CPU FULL\n" * count
            )
            self.write_event(log)
            self.assertEqual(
                {"57336": 60} if count == 1 else {}, clean_times(self.batch, self.spec)
            )
        self.write_event(log.replace("Blender quit", ""))
        self.assertEqual({}, clean_times(self.batch, self.spec))

    def test_saved_after_denoising_error(self):
        for log in (
            CLEAN.replace(
                "RENDER", "01:06.732  cycles | ERROR OIDN error: out of memory\nRENDER"
            ),
            CLEAN + "Error: Error running denoiser.\n",
            CLEAN.replace("DENOISE CPU", "DENOISE GPU"),
            CLEAN.replace("57336.png", "57337.png"),
            CLEAN + "RENDER /trial/57336.png 60.0\n",
        ):
            with self.subTest(log=log):
                self.write_event(log)
                self.assertEqual({}, clean_times(self.batch, self.spec))
                with self.assertRaises(ValueError):
                    load_records(self.out, self.spec, True)
        self.write_event(CLEAN, 1)
        self.assertEqual({}, clean_times(self.batch, self.spec))
        self.assertEqual({}, load_records(self.out, self.spec, False))
        self.assertFalse(self.png.exists())
        self.assertEqual(1, len(list((self.out / "rejected").glob("*.png"))))

    def test_one_level_dither(self):
        dark = Image.new("RGB", (160, 90))
        dark.paste((1, 1, 1), (80, 0, 160, 90))
        dark.save(self.png)
        with self.assertRaisesRegex(ValueError, "flat render"):
            inspect_png(self.png, self.spec)

    def test_truncated(self):
        self.png.write_bytes(self.png.read_bytes()[:40])
        with self.assertRaises(ValueError):
            load_records(self.out, self.spec, True)
        self.assertEqual({}, load_records(self.out, self.spec, False))


if __name__ == "__main__":
    unittest.main()
