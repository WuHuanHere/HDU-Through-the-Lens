"""Transport complete dressed figures. Optional rucksacks follow the rib cage."""

from math import sin, cos, pi, tau
import numpy as np
from mesh import Builder

PREFIX = "Campus · "


def satchel(fig, pose, template, tailored=False):
    fit = fig.fitting
    accent = fit.trim
    b = Builder(None, "", "", {})
    scale = fit.height / 1.78

    def profile(x, y, z, w, d, h, c):
        n = 24
        first = len(b.v)
        for step, (a, r) in enumerate(
            (
                (0, 0.73),
                (0.032, 0.91),
                (0.11, 0.99),
                (0.28, 1),
                (0.5, 0.987),
                (0.72, 0.96),
                (0.89, 0.91),
                (0.971, 0.782),
                (1, 0.63),
            )
        ):
            for j in range(n):
                t = tau * j / n
                b.v.append(
                    (
                        x + w * 0.5 * r * np.sign(cos(t)) * abs(cos(t)) ** 0.582,
                        y + d * 0.5 * r * np.sign(sin(t)) * abs(sin(t)) ** 0.582 + 0.033 * a**3,
                        z + h * a,
                    )
                )
            if step:
                for j in range(n):
                    i = first + (step - 1) * n
                    q = i + (j + 1) % n
                    b.face((i + j, q, q + n, i + j + n), c)
        b.face(range(first + n - 1, first - 1, -1), c)
        b.face(range(len(b.v) - n, len(b.v)), c)

    profile(0, -0.168, 0.117, 0.304, 0.164, 0.424, fit.bag)
    profile(0, -0.245, 0.151, 0.259, 0.066, 0.196, fit.bag)
    b.wire(
        [(0.132 * cos(t), -0.256, 0.3 + 0.076 * sin(t)) for t in np.linspace(0.08, pi - 0.08, 14)],
        0.003,
        "Tape",
        6,
    )
    b.wire(
        [(0.152 * cos(t), -0.164, 0.408 + 0.113 * sin(t)) for t in np.linspace(0.01, pi - 0.01, 16)],
        0.0034,
        "Tape",
        6,
    )
    b.wire(
        [(0.048 * cos(t), -0.126, 0.518 + 0.054 * sin(t)) for t in np.linspace(0, pi, 11)],
        0.0083,
        "Tape",
        8,
    )
    for sg in (-1, 1):
        pts = np.array(
            (
                (0.071, -0.135, 0.484),
                (0.082, -0.095, 0.532),
                (0.103, -0.068, 0.556),
                (0.119, -0.022, 0.573),
                (0.122, 0.028, 0.571),
                (0.124, 0.067, 0.556),
                (0.127, 0.105, 0.523),
                (0.126, 0.132, 0.473),
                (0.131, 0.147, 0.405),
                (0.145, 0.141, 0.357),
                (0.151, 0.114, 0.317),
                (0.156, 0.078, 0.261),
                (0.171, 0.041, 0.228),
                (0.178, -0.035, 0.185),
                (0.149, -0.133, 0.152),
            )
        )
        pts[:, 0] *= sg
        if tailored and template is not False:
            from pack_webbing import install

            install(b, fig, sg, pts, fit.bag)
            continue
        for j in range(len(pts)):
            start = len(b.v)
            # A flat woven strap, rolled onto its edge below the arm.
            t = np.clip((j - 8) * 0.315, 0, 1) * pi * 0.5
            for k in range(8):
                dx, dy = 0.024 * cos(tau * k / 8), 0.0058 * sin(tau * k / 8)
                b.v.append(pts[j] + (dx * cos(t), dy, dx * sin(t) + dy * (1 if j < 4 else 0)))
            if j:
                for k in range(8):
                    i = start - 8
                    a = i + k
                    c = i + (k + 1) % 8
                    b.face((a, c, c + 8, a + 8), "Tape" if j > 8 else fit.bag)
        b.box(sg * 0.145, 0.144, 0.354, 0.052, 0.014, 0.022, "Tape")
        b.box(sg * 0.145, 0.152, 0.358, 0.032, 0.005, 0.012, fit.bag)
    b.box(0, -0.281, 0.212, 0.081, 0.004, 0.039, accent)
    b.box(0.0, -0.284, 0.219, 0.056, 0.002, 0.018, "Tape")
    b.rod((0.084, -0.258, 0.357), (0.101, -0.277, 0.32), 0.0045, "Metal", 6)
    if fit.variation == 1:
        profile(-0.144, -0.169, 0.145, 0.09, 0.095, 0.107, fit.bag)
        b.cyl(-0.161, -0.151, 0.213, 0.153, 0.033, "Bottle", 14, 0.029)
        b.cyl(-0.161, -0.151, 0.364, 0.014, 0.031, "Tape", 14)
    r, t = pose.controls["rib"]
    if template is False:
        b = Builder(None, "", "", {})
    b.v = (np.asarray(b.v) * scale).reshape(-1, 3) @ r.T + t
    if fit.glasses:
        h, d = pose.controls["head"]
        index = len(b.v)
        b.v = list(b.v)
        eye = fig.parts["eye"]
        middle = eye.pos[:, 2].mean() + 0.001
        front = eye.pos[:, 1].max() + 0.013
        for sg in (-1, 1):
            loop = []
            for phase in np.linspace(0, tau, 33):
                dx = np.sign(cos(phase)) * abs(cos(phase)) ** 0.782
                dz = np.sign(sin(phase)) * abs(sin(phase)) ** 0.822
                loop.append((sg * (0.032 + 0.0261 * dx), front - 0.004 * dx, middle + 0.018 * dz))
            b.wire(loop, 0.00134, "Tape", 6)
            b.wire(
                [
                    (sg * 0.057, front - 0.004, middle + 0.006),
                    (sg * 0.069, front - 0.011, middle + 0.006),
                    (sg * 0.079, front - 0.111, middle + 0.008),
                    (sg * 0.08, front - 0.139, middle - 0.006),
                ],
                0.00156,
                "Tape",
                6,
            )
            b.box(sg * 0.06, front - 0.004, middle + 0.004, 0.004, 0.002, 0.003, "Metal")
        b.wire(
            [
                (-0.007, front + 0.004, middle + 0.004),
                (0, front + 0.005, middle + 0.006),
                (0.007, front + 0.004, middle + 0.004),
            ],
            0.0013,
            "Tape",
            6,
        )
        b.v = np.concatenate(
            (np.asarray(b.v[:index]).reshape(-1, 3), np.asarray(b.v[index:]) @ h.T + d)
        )
    if template is not None and template is not False:
        assert template.i == b.i
    return b


class Character:
    def __init__(self, fig, pack=False, tailored=False):
        self.fig = fig
        self.bag = pack and bool(fig.fitting.bag)
        self.pack = self.bag or fig.fitting.glasses
        self.ruck = None
        self.tailored = tailored

    def shape(self, pose):
        v = pose.bake()
        if self.pack:
            bag = satchel(self.fig, pose, self.ruck if self.bag else False, self.tailored)
            if self.ruck is None:
                self.ruck = bag
            v = np.concatenate((v, bag.v))
        return v.astype("f")

    def write(self, kit, name, coords, **props):
        k = str(len(kit.info["objects"]))
        a = self.fig
        f = a.faces
        indices, offsets, nums = f.ravel(), np.arange(0, f.size, 4), []
        mats, nums = np.unique(a.material, return_inverse=True)
        mats = [PREFIX + q for q in mats]
        uv = a.uv.reshape(-1, 2)
        if self.pack:
            bag = self.ruck
            offsets = np.r_[offsets, np.asarray(bag.off) + indices.size]
            indices = np.r_[indices, np.asarray(bag.i) + len(a.coords)]
            table = []
            for c in bag.ma:
                if PREFIX + c not in mats:
                    mats.append(PREFIX + c)
                table.append(mats.index(PREFIX + c))
            nums = np.r_[nums, np.array(table)[bag.f]]
            uv = np.concatenate((uv, np.asarray(bag.v)[bag.i, :2].astype("f")))
        assert len(coords) == indices.max() + 1 and len(uv) == len(indices)
        assert len(nums) == len(offsets)
        kit.info["objects"].append(
            ["MASTER", name, dict(smooth_sprays=True, student=True, **props), mats]
        )
        for key, values in zip("viof", (coords, indices, offsets, nums)):
            kit.data[key + k] = np.ascontiguousarray(values, dtype="f" if key == "v" else "i")
        kit.data["dress" + k] = np.ascontiguousarray(uv, dtype="f")
