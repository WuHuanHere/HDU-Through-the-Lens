"""Bridge the single-take 0203 reference model and the longer 2024 component.
Optional, private reconstructions. No camera flight log or control coordinates.
"""

import numpy as np
from library_survey import ROOT, aligned
from relative import ViewSet


def register(reference, target, from_id, to_id):
    # Least-squares proper similarity on repeated centres. Directions assessed separately.
    ids = [v for v in reference.ids if v + to_id - from_id in target.ids]
    a = [reference.ids.index(i) for i in ids]
    b = [target.ids.index(i + to_id - from_id) for i in ids]
    x, y = reference.pos[a], target.pos[b]
    u, v = x - x.mean(axis=0), y - y.mean(axis=0)
    m, w, n = np.linalg.svd(v.T @ u)
    r = m @ n
    assert np.linalg.det(r) > 0.99999 and len(a) >= 8
    k = np.sum(w) / np.sum(v * v)

    def transform(points):
        return ((points - y.mean(axis=0)) @ r) * k + x.mean(axis=0)

    target.pos = transform(target.pos)
    target.R = target.R @ r
    angles = np.degrees(np.arccos(np.clip((target.R[b, 2] * reference.R[a, 2]).sum(axis=1), -1, 1)))
    error = np.linalg.norm(target.pos[b] - x, axis=1)
    return transform, dict(
        shared=len(a),
        centres_median_max_m=np.quantile(error, [0.5, 1]).round(4).tolist(),
        directions_median_max_deg=np.quantile(angles, [0.5, 1]).round(5).tolist(),
    )


def main():
    ref, *_ = aligned()
    src = next(ROOT.glob("*-wide/component-2.npz"))
    with np.load(src, allow_pickle=False) as a:
        q = ViewSet(a)
        transform, metrics = register(ref, q, 0, 2030000)
        return q, transform(a["xyz"]), metrics


if __name__ == "__main__":
    q, xyz, quality = main()
    print(quality)
    for j in [14, 206, 398, 591, 847, 975]:
        i = 2070000 + j
        k = q.ids.index(i)
        a = q.project(
            i,
            [[66.71, 599.6, 13.2], [93.27, 575.12, 13.2], [151, 575, 13.2], [151, 598.6, 13.2]],
            width=3840,
        )
        print(i, "centre", q.pos[k].round(1), "prediction", a.round().astype(int).ravel())
