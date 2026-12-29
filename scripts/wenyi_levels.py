"""Optional local check of the vertical repetition of dormitory 32.
Do not export the private study, camera poses or world-space points.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from library_survey import aligned
from scipy.optimize import least_squares

# Upper edge of the opening and successive white string courses in the 4K file.
# The lower storeys are occluded. Estimate an interval, never assign floor numbers to them.
PICKS = [
    [
        (3011, 364),
        (3009, 386),
        (3008, 408),
        (3006, 431),
        (3004, 453),
        (3003, 475),
        (3001, 497),
        (2999, 519),
        (2998, 541),
        (2996, 563),
        (2994, 585),
        (2993, 607),
        (2991, 629),
        (2989, 651),
    ],
    [
        (3290, 359),
        (3288, 382),
        (3286, 404),
        (3284, 426),
        (3282, 448),
        (3280, 470),
        (3278, 492),
        (3276, 514),
        (3274, 536),
        (3272, 558),
        (3270, 580),
    ],
    [
        (3462, 356),
        (3460, 379),
        (3458, 401),
        (3456, 423),
        (3454, 445),
        (3452, 467),
        (3450, 489),
        (3448, 511),
        (3446, 533),
        (3444, 555),
        (3442, 577),
        (3440, 599),
    ],
]


def paving(cloud, keep):
    """Sensitivity to ground-plane choice and sparse paving samples.

    Use low points near the library, no terrain values or calibration points
    at the tower. Repeated features and sparse support are sources of bias.
    """
    x, y, z = cloud.T
    planes = []
    for slope in [0.006, 0.010, 0.014, 0.018]:
        select = keep & (abs(x) < 150) & (y > 370) & (y < 690) & (np.abs(z - slope * (y - 510)) < 1.8)
        for quant in (0.10, 0.18, 0.3):
            rows = []
            for col in range(-125, 150, 50):
                for row in range(380, 720, 20):
                    v = cloud[select & (abs(x - col) < 25) & (abs(y - row) < 10)]
                    if len(v) > 6:
                        near = np.median(v, axis=0)
                        near[2] = np.quantile(v[:, 2], quant)
                        rows.append(near)
            rows = np.array(rows)
            assert len(rows) >= 12
            design = np.column_stack([rows[:, 0], rows[:, 1] - 510, np.ones(len(rows))])
            fit = least_squares(
                lambda p: design @ p - rows[:, 2], [0, 0.01, 0], loss="soft_l1", f_scale=0.115
            )
            planes.append(fit.x)
    return np.array(planes)


def compare():
    q, cloud, keep, _ = aligned()
    planes = paving(cloud, keep)
    slopes = []
    pitch = []
    for axis in (865, 880, 895, 910):
        for picks in PICKS:
            points = np.array([q.intersect(14, p, 1, axis, width=3840) for p in picks])
            a, b = np.polyfit(np.arange(len(points)), points[:, 2], 1)
            base = np.r_[points[0, :2] - [0, 510], 1] @ planes.T
            pitch.append(-a)
            slopes.extend(((b - base) / (-a)).tolist())

    def stats(a):
        return dict(
            zip(["low", "median", "high"], np.round(np.percentile(a, [0, 50, 100]), 3).tolist())
        )

    return dict(
        scope="0203, frame 14. Read vertically repeated courses at three horizontal positions. No view of the base. Check approximate interval count. 0025 frame 512 confirms the upper courses only.",
        alternatives="Library reference frame. 4 assumed wall depths over 45 m, 12 local plane fits using different ground masks and quantiles. Low, median and high across variants, not confidence intervals.",
        limitations="Short baseline for this distant roof, unknown lens, roll, pitch drift and first storey height. Regional planar approximation extrapolated far beyond the library. This is a sensitivity test only.",
        visible_intervals=[len(p) - 1 for p in PICKS],
        pitch_m=stats(pitch),
        nominal_intervals_to_grade=stats(slopes),
        candidates={str(n): stats(np.abs(np.array(slopes) - n)) for n in [18, 19, 20, 21]},
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    text = json.dumps(compare(), ensure_ascii=False, indent=2) + "\n"
    if p.parse_args().write:
        Path("data/metadata/wenyi-levels.json").write_text(text)
    print(text)
