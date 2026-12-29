"""The lower-resolution nearest-frame test cannot establish native equality."""

import tempfile
import unittest
from pathlib import Path

from inspect_edit import difference, native, sample
from PIL import Image
from produce_sky import digest


class NativeReadback(unittest.TestCase):
    def test_native_size_and_lowpass(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            width, height = 960, 540
            source = root / "source.png"
            result = root / "readback.png"
            originals = Image.new("RGB", (width, height), (90, 150, 223))
            originals.save(source, compress_level=1)
            originals.save(result, compress_level=9)
            self.assertNotEqual(digest(source), digest(result))
            native(result, (width, height), source)
            originals.putpixel((17, 9), (90, 150, 222))
            originals.save(result)
            # A one-byte change is invisible after downsampling.
            self.assertEqual(
                difference(
                    sample(source, digest(source)), sample(result, digest(result))
                ),
                0,
            )
            with self.assertRaisesRegex(ValueError, "sequence pixels differ"):
                native(result, (width, height), source)
            for resized in (originals.resize((480, 270)), originals.convert("RGBA")):
                resized.save(result)
                with self.assertRaisesRegex(ValueError, "non-native"):
                    native(result, (width, height))
            sample.cache_clear()


if __name__ == "__main__":
    unittest.main()
