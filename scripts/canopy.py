"""Refine the folded leaf mesh in the campus scene, leaving the portable kit intact."""

import numpy as np


def leaves(kit):
    """Reuse the four original vertices. Add a tapered base and shoulder either side of the fold."""
    for index, (layer, name, meta, mats) in enumerate(kit.info["objects"]):
        if layer != "MASTER" or not (
            name.startswith("Tree ") or name in ("Azalea", "Laurel", "Photinia", "Willow")
        ):
            continue
        vert, loop, offset, face = [kit.data[k + str(index)] for k in "viof"]
        length = np.diff(np.r_[offset, len(loop)])
        # leaf() stores (base,tip,left),(base,right,tip). Only paired triangles qualify.
        tri = np.flatnonzero((length[:-1] == 3) & (length[1:] == 3) & (face[1:] == face[:-1]))
        pick = loop[offset[tri, None] + np.arange(6)]
        valid = (pick == pick[:, 0, None] + np.array([0, 2, 1, 0, 3, 2])).all(axis=1)
        begin = tri[valid]
        v = pick[valid, 0]
        assert len(v) > 2100
        keep = np.ones(len(face), bool)
        keep[begin] = keep[begin + 1] = False
        extra = np.arange(len(v), dtype=np.int32) * 4 + len(vert)
        rng = np.random.default_rng(index + 1701)
        size = (
            rng.uniform(0.64, 0.97, (len(v), 1))
            if name != "Willow"
            else rng.uniform(0.84, 1, (len(v), 1))
        )
        mid = vert[v]
        delta = (vert[v + 2] - mid) * size
        lateral = (vert[v + 1] - vert[v + 3]) * 0.5 * size * (0.88 if name == "Willow" else 0.79)
        angle = rng.uniform(-0.62, 0.62, len(v))
        lateral[:, 2] = np.linalg.norm(lateral[:, :2], axis=1) * np.sin(angle)
        lateral[:, :2] *= np.cos(angle)[:, None]
        fold = np.zeros_like(delta)
        fold[:, 2] = np.linalg.norm(delta, axis=1) * rng.uniform(0.037, 0.104, len(v))
        vert[v + 1] = mid + delta * 0.47 + lateral + fold
        vert[v + 3] = mid + delta * 0.47 - lateral + fold
        vert[v + 2] = mid + delta - fold * 0.316
        leaf = np.stack(
            [
                mid + delta * 0.181 + lateral * 0.672 + fold * 0.667,
                mid + delta * 0.762 + lateral * 0.669 + fold * 0.645,
                mid + delta * 0.181 - lateral * 0.672 + fold * 0.667,
                mid + delta * 0.762 - lateral * 0.669 + fold * 0.645,
            ],
            axis=1,
        )
        # Three triangles form each side. The middle rib and tip remain crisp.
        patches = np.array(
            [
                [v, v + 2, v + 1],
                [v, v + 1, extra],
                [v + 1, v + 2, extra + 1],
                [v, v + 3, v + 2],
                [v, extra + 2, v + 3],
                [v + 3, extra + 3, v + 2],
            ],
            dtype=np.int32,
        )
        lengths = np.r_[length[keep], np.full(6 * len(v), 3, dtype=np.int32)]
        kit.data["v" + str(index)] = np.concatenate((vert, leaf.reshape(-1, 3))).astype(np.float32)
        kit.data["i" + str(index)] = np.r_[
            loop[np.repeat(keep, length)], patches.transpose(2, 0, 1).ravel()
        ].astype(np.int32)
        kit.data["o" + str(index)] = np.cumsum(np.r_[0, lengths[:-1]], dtype=np.int32)
        kit.data["f" + str(index)] = np.r_[face[keep], face[begin].repeat(6)].astype(np.int32)
        assert lengths.sum() == len(kit.data["i" + str(index)])
