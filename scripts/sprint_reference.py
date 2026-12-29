"""Extract timing and signed angles, without distributing optical motion files.

Run once with a directory containing CMU 104.asf and runs 104_53, 104_54.
The campus compiler takes the small measured table, so offline builds do not
need motion files or an internet connection. No original subject mesh.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re

import numpy as np
from scipy.signal import savgol_filter
from scipy.spatial.transform import Rotation

TABLE = Path("data/metadata/sprint-reference.json")
PINS = {
    "104.asf": "89cbe32f72f93c1fd71df364d2dd7a15a6738b19f20bf3858d211bf9460c0c0b",
    "104_53.amc": "fc16f1b1dca1d2f7dbc480c0e747ee2707716e7cb1486756fbb4e148153f6091",
    "104_54.amc": "205e5c48e4d63dc66caeac362a14ebe00d9929a467bf8ea79c9b777fb6f93ab4",
}
# Left arm drives, opposite knee high, right arm drives, then left again.
# Indices are zero based at 120 Hz. No crouch in these recordings.
PEAKS = {"104_53.amc": (182, 220, 256), "104_54.amc": (157, 191, 225)}
FIELDS = ["pitch", "hip", "rib", "roll", "arm_l", "arm_r", "flex_l", "flex_r", "knee_l", "knee_r"]


def rot(ang):
    return Rotation.from_euler("xyz", ang, degrees=True).as_matrix()


def decode(asf, amc):
    scale = 0.0254 / float(asf.split("length")[1].split()[0])
    desc, tree = asf.split(":hierarchy")
    skel = {}
    for block in re.findall(r"\bbegin\b(.+?)\bend\b", desc.split(":bonedata")[1], re.S):
        b = {a.split()[0]: a.split()[1:] for a in block.splitlines() if a.strip()}
        dofs = [("rx", "ry", "rz").index(v) for v in b.get("dof", [])]
        skel[b["name"][0]] = (
            np.array(b["direction"], float) * float(b["length"][0]) * scale,
            rot(np.array(b["axis"][:3], float)),
            dofs,
        )
    acc = {}
    for row in amc.splitlines():
        if row and row[0].isalpha():
            k, *v = row.split()
            acc.setdefault(k, []).append(np.asarray(v, float))
    root = np.array(acc["root"])
    pts, m = {"root": root[:, :3] * scale}, {"root": rot(root[:, 3:])}
    for row in tree.split("begin")[1].split("end")[0].splitlines():
        if not row.strip():
            continue
        parent, *children = row.split()
        for name in children:
            v, c, dofs = skel[name]
            ang = np.zeros((len(root), 3))
            if dofs:
                ang[:, dofs] = np.asarray(acc[name])
            m[name] = m[parent] @ c @ rot(ang) @ c.T
            pts[name] = pts[parent] + m[name] @ v
    return pts


def extract(pts, peaks):
    root = pts["root"]
    forward = root[-1] - root[0]
    forward[1] = 0
    forward /= np.linalg.norm(forward)
    lateral = np.cross(forward, (0, 1, 0))

    def line(j):
        return pts["r" + j] - pts["l" + j]

    def yaw(j):
        v = line(j)
        return np.arctan2(v @ forward, v @ lateral)

    def flex(a, b):
        dot = (a * b).sum(axis=1)
        return np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), dot)

    v = pts["thorax"] - root
    lean = np.arctan2(v @ forward, v[:, 1])
    shoulder = line("clavicle")
    roll = np.arctan2(-shoulder[:, 1], shoulder @ lateral)
    row = [lean, yaw("hipjoint"), yaw("clavicle"), roll]
    for side in "lr":
        v = pts[side + "humerus"] - pts[side + "clavicle"]
        row.append(np.arctan2(v @ forward, -v[:, 1]))
    for u, v, w in [("clavicle", "humerus", "radius"), ("hipjoint", "femur", "tibia")]:
        for side in "lr":
            row.append(flex(pts[side + v] - pts[side + u], pts[side + w] - pts[side + v]))
    # Both capture sides are fitted together. No synthetic half-stride mirroring.
    a = savgol_filter(np.stack(row, axis=1), 11, 3, axis=0)
    t = np.arange(len(root))
    knots = np.interp(np.linspace(0.0, 1.0, 49), [0, 0.5, 1], peaks)
    sample = np.stack([np.interp(knots, t, y) for y in a.T], axis=1)
    assert sample[0, 4] > sample[0, 5] + 0.8 and sample[24, 5] > sample[24, 4] + 0.8
    return sample


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    raw = {}
    for path, digest in PINS.items():
        b = (args.source / path).read_bytes()
        assert hashlib.sha256(b).hexdigest() == digest, path
        raw[path] = b.decode("ascii")
    trials = {k: extract(decode(raw["104.asf"], raw[k]), peaks) for k, peaks in PEAKS.items()}
    doc = dict(
        origin="CMU Graphics Lab Motion Capture Database, NSF #0196217",
        url="http://mocap.cs.cmu.edu/subjects/104/",
        sha256=PINS,
        fps=120,
        unit="radians",
        channels=FIELDS,
        peaks=PEAKS,
        use="Derived joint angles during acceleration. No blocks or hand contact in the recordings.",
        curves={k: v.round(6).tolist() for k, v in trials.items()},
    )
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    if args.check:
        assert TABLE.read_text() == text
    else:
        TABLE.write_text(text)
    print("SPRINT", *(v.shape for v in trials.values()), TABLE)


if __name__ == "__main__":
    main()
