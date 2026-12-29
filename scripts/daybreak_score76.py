"""Toward the Light. Original 96 s Sound performance with linked phrase levels."""

from pathlib import Path

from band_score76 import ROOT, export

OUT = Path("output/xiasha76-daybreak")
RAW = Path("audio/generated/hdu76-daybreak-v06.wav")
ORIGINAL = "ce6ad6c8cffc75ced57520f1294f6405a09465c93c62639e5f65d298b5c99e0c"
SCORE = OUT / "向光跑去.wav"
MP3 = SCORE.with_suffix(".mp3")
# Keep the pulse under the two string swells. Reserve the peak for the athlete.
LEVELS = (
    (0, 0.40),
    (4, 0.28),
    (7.8, -0.4),
    (10.7, -0.96),
    (14, 0.14),
    (18, 0.42),
    (21.8, -0.53),
    (25, 0.42),
    (30, 0.62),
    (32, 0.08),
    (33.5, -0.88),
    (35.25, -1.47),
    (36.45, -3.55),
    (37.4, -3.25),
    (39.15, -0.95),
    (42, -0.85),
    (43.65, -1.66),
    (44.68, -2.98),
    (45.45, -2.85),
    (46.35, -1.78),
    (47.4, -1.74),
    (48.25, -0.49),
    (52.75, -0.57),
    (57.2, -1.18),
    (60, -0.95),
    (63.8, -1.44),
    (66.25, -1.04),
    (68.8, -0.76),
    (70.4, -0.62),
    (72.25, -0.27),
    (74, -0.42),
    (75.45, -0.73),
    (76.9, -1.72),
    (78.8, -2.12),
    (80, -0.88),
    (82, -1.32),
    (85.35, -2.36),
    (86.42, -2.55),
    (88.4, -1.0),
    (90.15, -0.95),
    (92.5, -0.18),
    (96, -0.18),
)

if __name__ == "__main__":
    assert __debug__ and ROOT == Path.cwd()
    export(SCORE, RAW, ORIGINAL, LEVELS, 761229061)
