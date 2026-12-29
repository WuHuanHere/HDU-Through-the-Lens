"""Twin camera solves. Reuse numeric point reads only. Roof points used to fit
the camera never count as unseen evidence for the metric quality of the model.
"""

import json
from pathlib import Path

import numpy as np
from faculty_basis import world
from registration import describe, solve_camera
from xinren_bridge import STATIONS, R, X
from xinren_plan import OWNER

EAST = {
    "north NE": (135.02, 209.409, 27.458),
    "south NE": (108.68, 162.2, 22.844),
    "north NW": (62.729, 209.409, 27.458),
    "north SE return": (128.01, 183.05, 23.127),
    "north disk": (135.149, 203.58, 20.406),
    "south SE": (102.27, 142.33, 27.458),
    "south stair": (107.92, 147.55, 30.03),
    "rear south parapet": (47.215, 154.758, 33.275),
    "west annex": (65.21, 135.45, 15.659),
    "brow": (46.925, 198.926, 33.275),
    "arc SW": (70.436, 132.79, 7.073),
    "arc SE": (99.66, 139.891, 7.073),
    "arc sill": (97.195, 139.81, 6.014),
}
for i, (y, z) in enumerate(STATIONS[1:], 1):
    for tag, d in (("e", 1), ("w", -1)):
        EAST[f"{tag}{i}"] = (X + d * R, y, z + 0.936)
WEST = {
    "annex SW": (33.83, 135.45, 15.659),
    "annex SE": (65.21, 135.45, 15.659),
    "sign": (28.196, 144.619, 16.152),
    "west blade": (28.325, 146.168, 19.444),
    "upper annex": (48.322, 142.98, 19.331),
    "main SW": (64.12, 142.33, 27.458),
    "blade S": (47.215, 154.758, 33.275),
    "rear blade S": (57.148, 154.758, 33.275),
    "blade N": (49.538, 192.126, 32.191),
    "rear blade N": (57.148, 192.126, 32.191),
    "head": (50.12, 187.77, 7.677),
    "cross N": (46.925, 198.926, 33.275),
    "annex strip": (55.709, 139.297, 24.793),
    "west board": (49.943, 176.43, 6.028),
}


def check(frame, pose, western=False):
    name = "west" if western else "study"
    index = "0056" if western else "0140"
    source = json.loads(Path(f"data/metadata/xinren-{name}.json").read_text())["marks"]
    control = (
        {"annex SW", "annex SE", "blade S", "blade N", "cross N", "main SW"}
        if western
        else {"north NE", "south NE", "north NW", "north SE return", "south SE", "rear south parapet"}
    )
    pairs = []
    for key, (u, v, z) in (WEST if western else EAST).items():
        if key not in source:
            continue
        note = source[key]
        if str(frame) not in note["uv"] or not note["use"]:
            continue
        uv = np.array(note["uv"][str(frame)]) * 1000 / note.get("width", 1000)
        pairs.append((key, (*world(u, v), z), uv.tolist(), int(key in control)))
    guess = np.r_[pose, 26.42534 if western else 26.64802, 0.0]
    span = np.array([5.0, 5.0, 2.2, 0.2, 0.2, 3.0, 0.07])
    size = (1000, 563)
    sol = solve_camera(
        pairs,
        guess,
        (guess - span, guess + span),
        size,
        lambda v: (v - guess) / [1.93, 1.93, 1.0, 0.049, 0.049, 0.62, 0.02],
    )
    return describe(pairs, sol, size, f"Local {index}_{frame:04}")


def solve():
    return dict(
        xinren=dict(
            since=44,
            source_id=OWNER,
            warning="0140 and 0056 relative estimates use separate OSM spans. Unknown lens correction. The camera and dimension estimates use the same imagery.",
            cameras=dict(
                XinrenStudy=check(14, [161.407, 88.417, 82.362, -0.656778, -0.463419]),
                SpanStudy=check(565, [206.885, 138.909, 82.91, -1.166243, -0.469744]),
                NorthStudy=check(932, [222.652, 204.338, 83.788, -1.709709, -0.477995]),
                PoolStudy=check(103, [-11.108, 123.214, 47.935, 1.026996, -0.359733], True),
                BladeStudy=check(727, [7.193, 101.371, 48.203, 0.701052, -0.364098], True),
                AnnexStudy=check(1352, [25.993, 90.514, 48.078, 0.339995, -0.367567], True),
            ),
        )
    )
