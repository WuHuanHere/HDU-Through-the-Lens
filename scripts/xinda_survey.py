"""Multi-take analysis of the west and east ends of Xinda, and optical
measurements of the small blue/white plaque. The camera solution and the two
HDU publications remain local and are not required to rebuild the model."""

import hashlib
import json
from pathlib import Path

import numpy as np
from crossview import main
from library_survey import aligned
from PIL import Image

SETS = [(14, 2878, 1080), (231, 2980, 1110), (304, 3144, 1110), (376, 3232, 1144), (449, 3378, 1150)]
pts = {
    "NW end": [(134, 109), (160, 100), (60, 122), (107, 118), (148, 154)],
    "SW rear": [(191, 152), (219, 146), (111, 171), (154, 169), (188, 211)],
    "NW shaft": [(252, 86), (281, 78), (181, 102), (226, 99), (266, 139)],
    "SW shaft": [(274, 101), (304, 95), (202, 120), (246, 119), (286, 160)],
    "SE shaft": [(333, 101), (366, 96), (267, 121), (315, 122), (359, 165)],
    "start arc": [(330, 175), (361, 172), (260, 199), (306, 203), (344, 248)],
    "inner pier": [(543, 241), (585, 243), (490, 276), (548, 290)],
    "window top": [(368, 218), (400, 215), (299, 245), (350, 251), (389, 306)],
    "window sill": [(365, 265), (395, 267), (294, 298), (341, 308), (382, 361)],
    "window sill2": [(358, 331), (389, 338), (286, 373), (332, 386)],
    "ladder": [(644, 216), (690, 218), (603, 253)],
    "sign": [(650, 383), (696, 389), (604, 432)],
    "cover-left": [(537, 102), (579, 106), (493, 141), (564, 145)],
    "cover-foot": [(524, 165), (572, 166), (487, 195), (556, 206)],
    "cover-rear": [(453, 64), (499, 58), (420, 83), (497, 84)],
    "clerestory": [(733, 116), (797, 117)],
    "clerestory-other": [(580, 44), (642, 39), (570, 66)],
}
V = [(2070014, 2820, 1000), (2070398, 3192, 1268)]
D = {
    "SE roof": [(75, 327), (108, 509)],
    "NE roof": [(296, 366), (458, 594)],
    "NE lower": [(362, 427), (596, 698)],
    "NE inner seat": [(424, 375), (608, 576)],
    "SE top": [(94, 269), (120, 411)],
    "NE top": [(335, 308), (497, 497)],
    "SE step": [(181, 215), (215, 310)],
    "NE step": [(347, 238), (470, 361)],
    "NW step": [(425, 161), (515, 207)],
    "ledge southwest": [(296, 124), (307, 134)],
    "ledge nook": [(468, 143), (550, 174)],
    "ladder SE": [(256, 132), (258, 144)],
    "base east": [(222, 377), (350, 607)],
    "shaft west": [(474, 86), (516, 62)],
    "shaft east": [(516, 92), (567, 72)],
}


def study():
    q, _, qas = main()
    west, *_ = aligned()

    def group(q, plates, marks):
        records = {}
        for label, observed in marks.items():
            a, d = q.meet(
                {i: (u + x, v + y) for (u, v), (i, x, y) in zip(observed, plates)}, width=3840
            )
            records[label] = {
                "relative_m": a.round(3).tolist(),
                "max_err_px": round(float(max(d.values())), 3),
                "views": len(d),
            }
        return records

    g = Path("references/guide21")
    files = {k: hashlib.sha256((g / (str(k) + ".jpg")).read_bytes()).hexdigest() for k in [28, 29]}
    im = np.array(Image.open(g / "28.jpg"))
    assert im.shape[:2] == (810, 1080)
    measurements = {}
    for c, (x, y, x1, y1) in zip(
        "信达楼", [(517, 114, 552, 147), (570, 114, 604, 146), (621, 114, 657, 147)]
    ):
        tone = im[y:y1, x:x1].mean(2)
        measurements[c] = dict(
            bounds_px=[x, y, x1, y1],
            median_cut_135=float(round(np.mean(tone < 135), 4)),
            cut_125_145=[float(round(np.mean(tone < i), 4)) for i in (125, 145)],
        )
    return dict(
        source="0203-a, component-2 incl. 0207, guide21 28 and 29",
        warning="Provisional heights above library datum, estimated local pavement at 1.25 m. Xinda east end differs by about 4 metres on the map. Retain mapped end wall. The two oblique frames weakly constrain the depth. Do not use the NE lower outlier. Measurements of the lettering bound the type, not its identity or an absolute colour.",
        west=group(west, SETS, pts),
        east=group(q, V, D),
        alignment=qas,
        lettering=measurements,
        sha256=files,
    )


if __name__ == "__main__":
    p = study()
    Path("data/metadata/xinda-study.json").write_text(
        json.dumps(p, ensure_ascii=False, indent=2) + "\n"
    )
    print(p["alignment"], p["lettering"])
