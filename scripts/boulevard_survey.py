"""Relative scale of the planted verge from visible tree pits. For local repeat only."""

import json
from pathlib import Path

import numpy as np
from library_survey import aligned

# Samples in a 735-wide preview of the 630 x 480 crop. Camera units from library alone.
PITS = [(480, 370), (511, 400), (557, 433), (600, 465), (640, 502), (677, 531)]


def measure():
    q, _, _, _ = aligned()
    pix = (3210, 840) + np.array(PITS) * 6 / 7

    def floor(z):
        return np.stack([q.intersect(1609, uv, 2, z, 3840) for uv in pix])

    pts = floor(0.1)
    gaps = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    return dict(
        basis="Local 0203, 1609. Relative distances on an assumed plane. No coordinate transfer.",
        pits=len(PITS),
        gaps_m=gaps.round(2).tolist(),
        median_m=round(float(np.median(gaps)), 2),
        perpendicular_scatter_m=round(float(np.std(pts[:, 1])), 2),
        step_m_for_plane_minus1_plus1=[
            round(float(np.median(np.diff(floor(z)[:, 0]))), 2) for z in (-0.9, 1.1)
        ],
        uncertainty="Occlusions, local registration, assumed flat road and unknown species. South row inferred.",
    )


if __name__ == "__main__":
    data = measure()
    print(data)
    Path("data/metadata/xuelin-spacing.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
