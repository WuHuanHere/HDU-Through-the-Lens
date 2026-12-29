"""Offline, metre-scale IK and skinning for adult students.

The forward axis is local Y, cameras and edits play no role here. Ball-of-
foot and heel pivots come from the actual trainers. The mesh compiler keeps
all fitted clothing, accessories and anatomy on one numerical skeleton.
"""

from math import cos, pi, radians, sin, sqrt, tau

import numpy as np
from scipy.spatial.transform import Rotation

from student_mesh import JOINTS, SIDES

X, Y, Z = np.eye(3)
BOTH = tuple(zip(SIDES, (-1, 1)))


def rx(a):
    c, s = cos(a), sin(a)
    return np.array(((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c)))


def rz(a):
    c, s = cos(a), sin(a)
    return np.array(((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0)))


def unit(a):
    return a / max(np.linalg.norm(a), 1.0e-10)


def frame(v, normal):
    a = unit(v)
    c = unit(np.cross(a, normal))
    assert c @ c > 0.999
    return np.column_stack((a, np.cross(c, a), c))


def mix(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ik(a, c, pole, u, v):
    d = np.linalg.norm(c - a)
    q = (c - a) / d
    d = min(u + v - 0.00012, max(abs(u - v) + 0.00012, d))
    p = unit(pole - q * (q @ pole))
    x = (d * d + u * u - v * v) / (2 * d)
    return a + x * q + sqrt(max(0.0, u * u - x * x)) * p, a + q * d


def length(p, q):
    return float(np.linalg.norm(p - q))


def mul(a, b):
    # vector first, Hamilton convention
    x, y, z, w = a.T
    l, m, n, k = b.T
    return np.stack(
        (
            w * l + k * x + y * n - z * m,
            w * m + k * y + z * l - x * n,
            w * n + k * z + x * m - y * l,
            w * k - x * l - y * m - z * n,
        ),
        axis=1,
    )


def deform(fig, transforms):
    # Sign-correct dual quaternion blend. The elbow and near-straight
    # supporting knee retain their cross section even during a fast turn.
    r, t = map(np.asarray, zip(*(transforms[k] for k in JOINTS)))
    q = Rotation.from_matrix(r).as_quat()
    dual = mul(np.column_stack((t, np.zeros(len(t)))), q) * 0.5
    if not hasattr(fig, "largest"):
        fig.largest = np.argsort(-fig.wt, axis=1, kind="stable")[:, :4]
        fig.influence = np.take_along_axis(fig.wt, fig.largest, axis=1)
    i = fig.largest
    dots = np.where(q @ q.T < 0, -1.0, 1.0)
    w = fig.influence * dots[i[:, 0, None], i]
    joint = np.einsum("ij,ijk->ik", w, np.column_stack((q, dual))[i])
    joint /= np.linalg.norm(joint[:, :4], axis=1)[:, None]
    a, d = joint[:, :4], joint[:, 4:]
    offset = 2 * mul(d, a * (-1, -1, -1, 1))[:, :3]
    rot = 2 * np.cross(a[:, :3], fig.coords)
    return fig.coords + a[:, 3:4] * rot + np.cross(a[:, :3], rot) + offset


class Pose:
    def __init__(self, fig):
        self.fig = fig
        self.scale = fig.fitting.height / 1.78
        self.rest = fig.at
        self.controls = {}
        self.points = {}
        self.feet = {}
        self.error = []
        self.leg = {}
        self.arm = {}
        for side, _ in BOTH:
            a, b, c = (fig.at(j + "." + side) for j in ("upperleg01", "lowerleg01", "foot"))
            self.leg[side] = (a, b, c, length(a, b), length(b, c))
            a, b, c = (fig.at(j + "." + side) for j in ("upperarm01", "lowerarm01", "wrist"))
            self.arm[side] = (a, b, c, length(a, b), length(b, c))

    def pin(self, key, r, a, b):
        self.controls[key] = (r, b - r @ a)
        self.points[key] = b

    def shoe(self, side, x, y, angle=0.0, lift=0.0, yaw=0.0, pivot=0.0):
        r = rz(yaw) @ rx(angle)
        sole = self.fig.sole[side]
        at = np.array((x, y, -np.min(sole @ r[2]) + lift))
        hinge = np.array((0.0, pivot, sole[:, 2].min()))
        at[:2] += (hinge - r @ hinge)[:2]
        self.feet[side] = (at, r)
        return at

    def spine(
        self, origin, bend, look, twist=0.0, yaw=0.0, tilt=0.0, sway=0.0, turn=0.0, sitting=False
    ):
        hip = rz(yaw) @ rx(-bend * (0.3 if sitting else 0.61))
        mid = rz(0.4 * yaw + 0.6 * twist) @ rx(-0.85 * bend)
        rib = rz(twist) @ rx(-bend) @ Rotation.from_rotvec(Y * tilt).as_matrix()
        neck = rz(0.5 * turn + 0.5 * twist) @ rx(-0.47 * bend - 0.53 * look)
        head = rz(turn) @ rx(-look) @ Rotation.from_rotvec(Y * sway).as_matrix()
        centre = np.asarray(origin, dtype=float)
        # If either knee would have to hyperextend, settle the hips. Do not
        # move a planted shoe, including the foot rolling off its toes.
        for side, sg in BOTH:
            ankle = self.feet[side][0]
            off = hip @ self.leg[side][0]
            u, v = self.leg[side][-2:]
            h2 = (u + v - 0.0017) ** 2 - ((centre + off - ankle)[:2] ** 2).sum()
            if not sitting:
                centre[2] = min(centre[2], ankle[2] + sqrt(max(0.0, h2)) - off[2])
        self.pin("hip", hip, np.zeros(3), centre)
        pivot = self.rest("spine04")
        last = centre + hip @ pivot
        self.pin("lumbar", mid, pivot, last)
        new = self.rest("spine02") + 0.30 * (self.rest("spine01") - self.rest("spine02"))
        last = last + mid @ (new - pivot)
        self.pin("rib", rib, new, last)
        next_ = self.rest("neck01")
        last = last + rib @ (next_ - new)
        self.pin("neck", neck, next_, last)
        high = self.rest("head")
        self.pin("head", head, high, last + neck @ (high - next_))
        for side, sg in BOTH:
            a, b, c, u, v = self.leg[side]
            start = centre + hip @ a
            end, shoe = self.feet[side]
            knee, test = ik(start, end, Y + sg * (0.07 if sitting else 0.04) * X, u, v)
            self.error.append(length(test, end))
            for key, p, q, dest, target in [("thigh", a, b, start, knee), ("shin", b, c, knee, end)]:
                r = frame(target - dest, X) @ frame(q - p, X).T
                self.pin(key + "." + side, r, p, dest)
            self.pin("shoe." + side, shoe, c, end)

    def shoulder(self, side):
        r, t = self.controls["rib"]
        return r @ self.arm[side][0] + t

    def swing(self, side, upper, flex, spread=0.07, across=0.04):
        sg = -1 if side == "L" else 1
        sh = self.shoulder(side)
        u, v = self.arm[side][-2:]
        elbow = sh + u * unit(np.array((sg * spread, sin(upper), -cos(upper))))
        wrist = elbow + v * unit(np.array((-sg * across, sin(upper + flex), -cos(upper + flex))))
        return elbow, wrist

    def reach(self, side, wrist, pole):
        return ik(self.shoulder(side), wrist, pole, *self.arm[side][-2:])

    def arms(self, side, elbow, wrist, direction, radial, curl=0.45):
        sg = -1 if side == "L" else 1
        sh = self.shoulder(side)
        a, b, c, u, v = self.arm[side]

        # At rest each elbow is off the flank and the forearm faces inward.
        # Carry the same hinge through the full range of arm angles.
        def axis(a, b, c):
            return unit(np.cross(b - a, c - b))

        neutral = axis(a, b, c)
        moving = axis(sh, elbow, wrist)
        rot0 = frame(elbow - sh, moving) @ frame(b - a, neutral).T
        rot1 = frame(wrist - elbow, moving) @ frame(c - b, neutral).T
        self.pin("arm." + side, rot0, a, sh)
        self.pin("forearm." + side, rot1, b, elbow)
        middle = self.rest("finger3-1." + side)
        cross = self.rest("finger2-1." + side) - self.rest("finger5-1." + side)
        palm = frame(direction, radial) @ frame(middle - c, cross).T
        self.pin("palm." + side, palm, c, wrist)
        centre = wrist + palm @ (middle - c)
        joint2 = self.rest("finger3-2." + side)
        r = unit(cross - unit(middle - c) * (unit(middle - c) @ cross))
        # Index-to-pinky direction is mirrored on the other hand.
        fingers = palm @ Rotation.from_rotvec(r * sg * curl * 0.91).as_matrix()
        tips = palm @ Rotation.from_rotvec(r * sg * curl * 1.94).as_matrix()
        self.pin("fingers." + side, fingers, middle, centre)
        self.pin("tips." + side, tips, joint2, centre + fingers @ (joint2 - middle))
        thumb = self.rest("finger1-1." + side)
        rt = palm @ Rotation.from_rotvec(-unit(middle - c) * sg * 0.31 * curl).as_matrix()
        self.pin("thumb." + side, rt, thumb, wrist + palm @ (thumb - c))

    def bake(self):
        v = deform(self.fig, self.controls)
        assert np.isfinite(v).all()
        if getattr(self, "start", 1.0) <= 0:
            # Finger pads are the third and fourth ground contacts at set.
            # Length variation across hands is absorbed in the wrist flex.
            for side, sg in BOTH:
                distal = sum(
                    self.fig.wt[:, JOINTS.index(k + "." + side)]
                    for k in ("palm", "thumb", "fingers", "tips")
                )
                wrist = self.points["palm." + side]
                joint = self.points["forearm." + side]
                w = np.clip((joint[2] - v[:, 2]) / (joint[2] - wrist[2]), 0, 1)
                mask = distal + 0.64 * w * self.fig.wt[:, JOINTS.index("forearm." + side)]
                v[:, 2] += (0.00042 - v[distal > 0.89, 2].min()) * mask
        if getattr(self, "at_desk", False):
            # Allow the palm and fingertips to rest on the arched pages.
            # Only the terminal few millimetres move, with a soft contact.
            x, y, z = v.T
            digits = (y > 0.36) & (z > 0.69) & (abs(x) < 0.212)
            u = (np.abs(x) - 0.004) / 0.162
            pages = (u >= 0) & (u <= 1) & (y >= 0.4725) & (y <= 0.6975)
            h = np.where(pages, 0.769 + 0.008 * np.sin(pi * u) - 0.002 * u, 0.754)
            d = z[digits] - h[digits]
            z[digits] = h[digits] + 0.5 * (d + np.sqrt(d * d + 0.000011))
        return v


def walking(fig, phase, stride=1.26):
    t = phase % 1
    p = Pose(fig)
    a = t * tau
    scale = p.scale
    for side, sg in BOTH:
        f = (t + (0 if side == "L" else 0.5)) % 1
        if f <= 0.615:
            y = stride * (0.254 - f)
            angle = 0.225 * (1 - smooth(f / 0.111)) - 0.86 * smooth((f - 0.429) / 0.186)
            pivot = -0.061 if angle > 0 else 0.171
            h = 0.0
        else:
            q = (f - 0.615) / 0.385
            y = stride * (0.254 - f + smooth(q))
            angle = mix(-0.86, 0.225, smooth(q))
            pivot = mix(0.171, -0.061, smooth(q))
            h = 0.073 * sin(pi * q) ** 1.55
        p.shoe(
            side, sg * (0.083 + 0.005 * cos(tau * f)) * scale, y, angle, h, -sg * 0.073, pivot * scale
        )
    z = (0.931 - 0.019 * cos(2 * a - 0.676)) * scale
    bend = 0.109 if fig.fitting.bag else 0.068
    p.spine(
        (-0.021 * sin(a), 0, z),
        bend + 0.015 * sin(2 * a),
        0.096 + 0.026 * sin(a),
        0.101 * cos(a),
        -0.097 * cos(a),
        0.026 * sin(a),
        0.022 * cos(a),
        0.06 + 0.028 * cos(a),
    )
    for side, sg in BOTH:
        beat = sg * cos(a - 0.12)
        u = -0.122 + 0.323 * beat
        flex = 0.365 + 0.095 * beat
        elbow, wrist = p.swing(side, u, flex, 0.206 if fig.fitting.bag else 0.177, 0.05)
        ph = u + flex - 0.09
        p.arms(side, elbow, wrist, rx(ph) @ (-Z) + sg * 0.045 * X, rx(ph) @ Y, 0.342 + 0.063 * beat)
    return p


def studying(fig, k):
    p = Pose(fig)
    p.at_desk = True
    u = p.scale
    for side, sg in BOTH:
        # Offset the feet, with the ankles clear of the seat crossbars.
        spread = 0.124 + 0.012 * cos(k * 1.9)
        p.shoe(side, sg * spread, (0.326 + sg * 0.054 * sin(k + 0.6)) * u, -0.028, 0, -sg * 0.092)
    z = 0.45 + 0.092 * u
    turn = 0.062 * sin(k + 0.6)
    p.spine(
        (0, 0.014, z),
        0.345 + 0.041 * sin(k),
        0.781 + 0.04 * cos(k),
        turn * 0.49,
        0,
        turn * 0.55,
        turn * 0.28,
        turn,
        True,
    )
    for side, sg in BOTH:
        dest = np.array((sg * (0.136 + 0.009 * cos(k)), 0.427 + sg * 0.027 * cos(k + 0.17), 0.806))
        elbow, wrist = p.reach(side, dest, np.array((sg * 0.53, -0.45, -1)))
        p.arms(side, elbow, wrist, np.array((-sg * 0.28, 1.0, -0.073)), -sg * X, 0.028)
    return p
