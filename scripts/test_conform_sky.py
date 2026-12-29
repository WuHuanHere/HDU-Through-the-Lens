"""Exercise the real local encoder at cuts with and without Blender's sRGB chunk."""

import subprocess
import tempfile
import unittest
import wave
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import conform_sky as movie
import numpy as np
from PIL import Image, PngImagePlugin


class ColourTags(unittest.TestCase):
    def test_boundary_only_profile(self):
        # Keep this fixture private-data free. Provide non-constant moving RGB
        # and a brief local stereo track to the same filters as the 4K edit.
        n = 12
        w = 320
        h = 180
        ramp = np.arange(w * h, dtype=np.int32).reshape(h, w)
        profile = PngImagePlugin.PngInfo()
        profile.add(b"sRGB", b"\x00")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            soundtrack = folder / "sample.wav"
            with wave.open(str(soundtrack), "wb") as audio:
                audio.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
                audio.writeframes(bytes(n * 2000 * 4))
            decoded = []
            for number, tagged in enumerate((set(), {0, 4, 5, n - 1}, set(range(n)))):
                for i in range(n):
                    y = np.uint8((ramp // w + i * 3) % 221)
                    x = np.uint8((ramp % w + i * 7) % 253)
                    im = Image.fromarray(np.stack((x, y, x ^ y), axis=2))
                    im.save(
                        folder / f"{movie.FIRST + i:05d}.png",
                        pnginfo=profile if i in tagged else None,
                    )
                path = folder / f"{number}.mp4"
                with (
                    patch.object(movie, "MASTER", soundtrack),
                    patch.object(movie, "credit_text", return_value="test footage"),
                ):
                    movie.encode(folder, path, w, length=n, preset="veryfast")
                stream = movie.ffprobe(path, "-show_streams")["streams"][0]
                for key in ("color_primaries", "color_space", "color_transfer"):
                    self.assertEqual(stream[key], "bt709")
                self.assertEqual(stream["color_range"], "tv")
                self.assertEqual(Fraction(stream["r_frame_rate"]), 24)
                self.assertEqual(int(stream["nb_frames"]), n)
                data = subprocess.check_output(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-xerror",
                        "-nostdin",
                        "-i",
                        str(path),
                        "-map",
                        "0:v",
                        "-fps_mode",
                        "passthrough",
                        "-f",
                        "rawvideo",
                        "-pix_fmt",
                        "yuv420p",
                        "-",
                    ]
                )
                self.assertEqual(len(data), w * h * 3 * n // 2)
                decoded.append(data)
            # Avoid printing megabytes of frame differences on failure.
            self.assertTrue(
                decoded[0] == decoded[1] == decoded[2],
                "Input profile tags changed decoded picture samples.",
            )


if __name__ == "__main__":
    unittest.main()
