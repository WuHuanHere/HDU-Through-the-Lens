"""Relative architectural measurements from a private SIMPLE_RADIAL reconstruction.
The coordinate system is arbitrary before alignment. Do not interpret poses as telemetry.
"""

import numpy as np


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


class ViewSet:
    """Relative camera rays, in the video frame, with principal point fixed."""

    def __init__(self, a):
        self.ids = a["ids"].tolist()
        self.pos = a["centre"]
        self.R = a["rotation"]
        self.intr = a["intrinsics"]

    def align(self, x, z, origin, offset, scale):
        """Orthogonalisation preserves handedness."""
        y = unit(np.cross(z, x))
        frame = np.stack([np.cross(y, z), y, z])
        assert abs(np.linalg.det(frame) - 1) < 1e-5
        self.pos = scale * (self.pos - origin) @ frame.T + offset
        self.R = self.R @ frame.T
        return lambda xyz: scale * (xyz - origin) @ frame.T + offset

    def vertical(self):
        # Horizon-stabilised footage. Obtain gravity from the least-squares
        # direction orthogonal to image horizontal, independent of tilt.
        _, _, axes = np.linalg.svd(self.R[:, 0, :])
        z = axes[-1]
        return z if np.mean(self.R[:, 1, :] @ z) < 0 else -z

    def ray(self, photo, xy, width=1000):
        i = self.ids.index(int(photo))
        f, x, y, k = self.intr[i]
        uv = (np.array(xy) * (x * 2 / width) - (x, y)) / f
        d = uv
        for n in range(7):
            d = uv / (1 + k * (d @ d))
        return self.pos[i], unit(np.r_[d, 1] @ self.R[i])

    def project(self, photo, xyz, width=1000, distortion=True):
        i = self.ids.index(int(photo))
        f, x, y, k = self.intr[i]
        q = (np.array(xyz) - self.pos[i]) @ self.R[i].T
        d = q[..., :2] / q[..., 2:]
        if distortion:
            d = d * (1.0 + k * np.sum(d * d, axis=-1, keepdims=True))
        return (d * f + [x, y]) * width / (x * 2)

    def intersect(self, photo, xy, dim, coord, width=1000):
        origin, direction = self.ray(photo, xy, width)
        return origin + direction * ((coord - origin[dim]) / direction[dim])

    def meet(self, pairs, width=1000):
        rays = [self.ray(k, uv, width) for k, uv in pairs.items()]
        pos, direction = map(np.array, zip(*rays))
        normal = np.eye(3)[None, :, :] - direction[:, :, None] * direction[:, None, :]
        point = np.linalg.solve(normal.sum(axis=0), np.einsum("ijk,ik->j", normal, pos))
        error = {
            frame: np.linalg.norm(self.project(frame, point, width) - uv) for frame, uv in pairs.items()
        }
        return point, error
