"""Repeat relative measurements if the authorised 0203 study is available locally.

No EXIF or flight coordinates. Marks were read on 1,000-wide inspection images,
before fitting the cameras in stacks_fit.py. A set of high-residual or occluded
marks at the lintel, parapet step, balcony return and east step was rejected.
The primary model uses reviewed, rounded parameters and works without this file.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from relative import ViewSet, unit

ROOT = Path("references/survey/studies")
SPAN = 115.74
MARKS = {
    "front-west-top": {"14": [313, 130], "957": [402, 119], "449": [335, 130], "667": [357, 126]},
    "front-east-top": {
        "14": [679, 127],
        "957": [585, 128],
        "1537": [441, 128],
        "2334": [446, 177],
        "449": [678, 132],
        "667": [642, 130],
    },
    "east-bay-rear": {"957": [724, 120], "1537": [639, 127], "2334": [517, 196]},
    "east-block-front": {"957": [743, 119], "1537": [679, 124], "2334": [536, 201]},
    "east-rear-top": {"1537": [768, 124], "2334": [610, 211], "2987": [230, 404]},
    "east-stairs-top": {"2334": [756, 201], "2987": [407, 403]},
    "west-stairs-top": {"2334": [809, 198], "2987": [471, 403]},
    "west-rear-top": {"2334": [925, 185], "2987": [644, 402]},
    "wing-west": {"14": [93, 418], "957": [354, 310], "449": [178, 373], "667": [253, 339]},
    "front-west-foot": {"14": [356, 538], "957": [422, 451], "449": [374, 510], "667": [389, 482]},
    "oculus": {"14": [496, 194], "957": [499, 187], "449": [503, 194], "667": [501, 191]},
    "wing-east": {"449": [975, 479], "667": [974, 533], "14": [917, 419]},
    "wing-west-in": {"449": [221, 378], "667": [283, 345], "14": [153, 417]},
    "wing-east-in": {"449": [891, 469], "667": [879, 511], "14": [853, 419]},
    "oculus-t": {"449": [504, 161], "667": [498, 159], "14": [496, 159]},
    "oculus-b": {"449": [502, 227], "667": [497, 223], "14": [496, 228]},
}


def aligned(source=ROOT / "0203-a/study.npz"):
    with np.load(source, allow_pickle=False) as a:
        q = ViewSet(a)
        pts = {k: q.meet(uv)[0] for k, uv in MARKS.items()}
        up = q.vertical()
        f = pts["front-east-top"] - pts["front-west-top"]
        w = pts["wing-east"] - pts["wing-west"]
        origin = (pts["front-east-top"] + pts["front-west-top"]) / 2
        # Translate the frontal axis and wing faces onto the fitted footprint.
        # Pick a first approximation to the street plane below the eaves, then
        # use the median of the well tracked points in the forecourt.
        tr = q.align(unit(f), up, origin, np.array([3.0, 524.42, 57.0]), SPAN / np.linalg.norm(w))
        cloud = tr(a["xyz"])
        x, y, z = cloud.T
        keep = (a["error"] < 0.88) & (a["length"] > 2)
        paving = keep & (abs(x) < 45) & (y > 495.17) & (y < 515.17) & (z > -3.12) & (z < 3.48)
        assert paving.sum() > 40
        datum = np.median(z[paving])
        q.pos[:, 2] -= datum
        cloud[:, 2] -= datum
        stats = dict(
            images=len(q.ids),
            points=len(cloud),
            mean_feature_error_px_at_1600=round(float(a["error"].mean()), 4),
            ground_samples=int(paving.sum()),
            paving_quantiles_20_50_80=np.quantile(z[paving], [0.2, 0.5, 0.8]).round(3).tolist(),
            wing_vs_front_deg=round(float(np.degrees(np.arccos(np.clip(unit(w) @ unit(f), -1, 1)))), 3),
        )
    return q, cloud, keep, stats


def summary():
    q, cloud, keep, stats = aligned()
    pts = {}
    residual = {}
    for k, uv in MARKS.items():
        p, err = q.meet(uv)
        pts[k] = p
        residual[k] = round(float(max(err.values())), 3)
    x, y, z = cloud.T

    def median(v, where):
        return round(float(np.median(v[keep & where])), 3)

    def delta(a, b, axis):
        return round(float(pts[a][axis] - pts[b][axis]), 3)

    return dict(
        source="0203",
        scale_source="w502268388",
        scale_span_m=SPAN,
        scope="Relative fit. A shared lens, level image horizontals, approximate street plane and OSM scale are assumed. No absolute surveying or per-frame trajectory.",
        study=stats,
        max_manual_residual_px_at_1000=residual,
        dimensions_m=dict(
            width=delta("front-east-top", "front-west-top", 0),
            height=round(float((pts["front-east-top"][2] + pts["front-west-top"][2]) / 2), 3),
            side_band=delta("east-block-front", "east-bay-rear", 1),
            south_to_back=delta("east-rear-top", "front-east-top", 1),
            oculus_sag=delta("oculus", "front-east-top", 1),
            oculus_height=round(float(pts["oculus"][2]), 3),
            oculus_diameter=delta("oculus-t", "oculus-b", 2),
            rear_width=delta("east-rear-top", "west-rear-top", 0),
            recess_width=delta("east-stairs-top", "west-stairs-top", 0),
            east_offset=median(x, (y > 527) & (y < 537) & (x > 20) & (x < 27) & (z > 22) & (z < 57))
            - 3,
            west_wing_face_y=median(
                y, (x < -24) & (x > -47) & (y > 527) & (y < 537) & (z > 1) & (z < 17)
            ),
            east_wing_face_y=median(
                y, (x > 26) & (x < 50) & (y > 527) & (y < 537) & (z > 1) & (z < 17)
            ),
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    audit = json.dumps(summary(), indent=2) + "\n"
    if args.write:
        dest = Path("data/metadata/library-orbit.json")
        dest.write_text(audit)
    print(audit)
