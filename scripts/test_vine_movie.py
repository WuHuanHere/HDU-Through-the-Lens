"""Exercise the actual side-by-side encoder without any campus or music assets."""

import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import check_rehearsal
import numpy as np
import vine_movie as clip
from PIL import Image, PngImagePlugin


class ViewComparison(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual((clip.A, clip.B, clip.START, clip.N), (57417, 57512, 59, 96))
        self.assertEqual((clip.FPS, clip.VIEW), (24, 14))

    def test_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "programme.wav"
            # Two slightly different sweeps, present only over the requested shot.
            t = np.arange(4 * 48000) / 48000
            tone = np.stack(
                [np.sin(2 * np.pi * (f * t + 34 * t * t)) for f in [237, 312]], axis=1
            )
            with wave.open(str(source), "wb") as audio:
                audio.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
                audio.writeframes(bytes(59 * 48000 * 4))
                audio.writeframes((tone * 8619).astype("<i2").tobytes())
                audio.writeframes(bytes((96 - 63) * 48000 * 4))
            folders = [root / "old", root / "new"]
            size = (384, 216)
            profile = PngImagePlugin.PngInfo()
            profile.add(b"sRGB", bytes([0]))
            x, y = np.meshgrid(np.arange(size[0]), np.arange(size[1]))
            for k, folder in enumerate(folders):
                folder.mkdir()
                for j in clip.CLIP:
                    f = j - clip.A
                    r = 36 + 137 * k + (x + 2 * f) // 12
                    g = 16 + 2 * f + y // 9
                    b = 204 - 149 * k + (x + y) // 14
                    im = Image.fromarray(np.uint8(np.stack([r, g, b], axis=2)))
                    im.save(
                        folder / f"{j}.png",
                        pnginfo=profile if j in (clip.A, clip.B) else None,
                    )
            with (
                patch.object(clip, "SIZE", size),
                patch.object(clip, "PROXY", (64, 36)),
                patch.object(clip, "MASTER", source),
                patch.object(clip, "credit_text", lambda: "Encoder test"),
                patch.object(check_rehearsal, "MIX", source),
            ):
                for file, seq in ((clip.SINGLE, folders[1:]), (clip.PAIR, folders)):
                    out = root / file
                    clip.encode(seq, out)
                    report = clip.readback(out, seq)
                    self.assertEqual(report["decoded"], 96)
                    self.assertEqual(report["pts_checked"], 96)
                    self.assertGreater(report["audio"]["min_zero_lag"], 0.99)
                    self.assertEqual(report["audio"]["sample_count"], 192000)
                with self.assertRaises(AssertionError):
                    clip.readback(root / clip.PAIR, folders[::-1])


if __name__ == "__main__":
    unittest.main()
