"""East face, two courts and road junction in 0134. Repeated picks use 1000 px
image widths. Scale by the mapped *width* only. Inspect the other wings, relative
levels and gaps independently. Not a geographic or terrain measurement.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import ROOT
from relative import ViewSet, unit
from site_data import read

OWNER = "w362975664"
KEYS = [1171, 1248, 1711, 1788, 1943, 2251]
POINTS = {
    "corner SE": [(763, 178), (775, 190), (275, 224), (270, 247), (260, 267), (124, 556)],
    "corner NE": [(932, 202), (954, 214), (525, 195), (537, 213), (539, 230), (562, 462)],
    "round sign": [(889, 214), (907, 226), (476, 225), (485, 245), (484, 262), (480, 517)],
    "door": [(828, 252), (843, 265), (416, 303), (421, 327), (419, 348), None],
    "balcony": [(828, 273), (840, 287), (419, 334), (426, 360), (418, 385), None],
    "canopy L": [(809, 250), (823, 262), (383, 306), (386, 331), (382, 353), None],
    "canopy R": [(852, 256), (865, 271), (450, 301), (456, 322), (456, 343), None],
    "well SE": [(826, 186), (843, 195), (369, 196), (371, 215), (365, 232), (299, 474)],
    "well NE": [(872, 191), (890, 200), (433, 189), (436, 207), (433, 224), (405, 453)],
    "well SW": [(861, 162), (875, 170), (344, 142), (346, 153), (340, 165), (284, 336)],
    "well NW": [(900, 166), (920, 174), (396, 138), (398, 149), (395, 161), (361, 326)],
    "stair block L": [(815, 145), (825, 152), (262, 119), (259, 130), (251, 141), (160, 309)],
    "stair block R": [(963, 156), (983, 164), (462, 103), (470, 116), (466, 123), (456, 269)],
    "stair end L": [(842, 137), (856, 144), (329, 76), (335, 82), (326, 91), (248, 229)],
    "stair end R": [(915, 141), (931, 149), (388, 73), (392, 78), (386, 84), (346, 216)],
    "south cross": [(731, 132), (741, 140), (122, 129), (108, 144), (89, 157), None],
    "south crown": [(728, 111), (740, 121), (111, 32), (98, 37), (79, 42), None],
    "white car": [(704, 231), (716, 240), (172, 319), (165, 344), (151, 367), None],
    "west bridge L": [(789, 106), (801, 113), (134, 55), (130, 60), (119, 67), (23, 181)],
    "west bridge R": [(916, 110), (922, 117), (297, 44), (297, 49), (294, 54), (244, 165)],
    "plaza gate": [(819, 278), (836, 295), (520, 390), (533, 431), (537, 464), None],
    "zebra": [(920, 337), (947, 353), (644, 320), (661, 353), (664, 382), None],
}


def measure():
    f = next(f for f in read() if f.uid == OWNER)
    sw, ne = np.array(f.g.exterior.coords)[[22, 23]]
    with np.load(ROOT / "0134-fixed/study.npz", allow_pickle=False) as a:
        q = ViewSet(a)
        up = q.vertical()
        pairs = {k: {i: p for i, p in zip(KEYS, row) if p} for k, row in POINTS.items()}
        picks = [
            (491, 192),
            (732, 191),
            (677, 216),
            (606, 282),
            (606, 310),
            (576, 284),
            (641, 283),
            (576, 178),
            (639, 178),
            (564, 123),
            (614, 123),
            (496, 97),
            (684, 98),
            None,
            None,
            (378, 99),
            None,
            (397, 266),
            (405, 36),
            (538, 33),
            (692, 379),
            None,
        ]
        assert len(pairs) == len(picks)
        for sample, pick in zip(pairs.values(), picks):
            if pick is not None:
                sample[1634] = pick
        pairs.update(
            {
                "press beam": {1557: (730, 258), 1634: (290, 278), 1325: (660, 249), 1711: (29, 357)},
                "portal crown": {1557: (735, 233), 1634: (288, 245), 1325: (662, 231), 1711: (29, 318)},
                "crossway": {1557: (863, 202), 1634: (388, 187), 1711: (147, 223), 1788: (139, 240)},
            }
        )
        p = {k: q.meet(s)[0] for k, s in pairs.items()}
        right = p["corner NE"] - p["corner SE"]
        planar = right - up * (right @ up)
        scale = np.linalg.norm(ne - sw) / np.linalg.norm(planar)
        u = unit(np.cross(planar, up))
        dx, dy = unit(ne - sw)
        east = u * dy + unit(planar) * dx
        align = q.align(
            east, up, (p["corner NE"] + p["corner SE"]) * 0.5, np.r_[(sw + ne) / 2, 19.242], scale
        )
        cloud = align(a["xyz"])
        good = (a["length"] >= 3) & (a["error"] < 1.9)
        x, y, z = cloud.T
        grade = (x > 158.8) & (x < 188) & (y > 436) & (y < 523) & (z > -3) & (z < 0.66) & good
        stats = np.quantile(z[grade], [0.05, 0.25, 0.5, 0.75, 0.95])
        shift = stats[2] - 0.079
        q.pos[:, 2] -= shift
        cloud[:, 2] -= shift
        check = {k: q.meet(s) for k, s in pairs.items()}
        return (
            q,
            check,
            cloud,
            good,
            dict(
                width_m=round(float(np.linalg.norm(ne - sw)), 4),
                samples=int(sum(grade)),
                initial_roof=19.242,
                grade_prior_window=[-3, 0.66],
                quantiles_before=stats.round(4).tolist(),
                local_shift_m=round(-shift, 4),
                picks=pairs,
            ),
        )


if __name__ == "__main__":
    q, ref, cloud, g, params = measure()
    x, y, z = cloud.T
    rows = {}
    for name, (a, b, c, d) in {
        "front": (115, 156, 476, 510),
        "round end": (137, 157, 436, 458),
        "south": (66, 125, 437, 454),
        "west": (52, 69, 446, 488),
    }.items():
        layer = z[g & (x > a) & (x < b) & (y > c) & (y < d)]
        counts, edges = np.histogram(layer, np.arange(-4, 34, 0.5))
        rows[name] = dict(
            bounds=[a, b, c, d],
            samples=len(layer),
            quantiles=np.quantile(layer, [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]).round(3).tolist(),
            histogram_bottom_m_count=[
                [float(edges[i]), int(counts[i])] for i in np.argsort(counts)[-7:] if counts[i] > 0
            ],
        )
    print(params["local_shift_m"])
    result = {}
    for name, (point, errors) in ref.items():
        valid = max(errors.values()) < 6
        result[name] = dict(
            estimate=point.round(3).tolist(),
            max_image_disagreement_px=round(max(errors.values()), 3),
            accepted=bool(valid),
        )
        print(name, result[name]["estimate"], result[name]["max_image_disagreement_px"], valid)
    out = dict(
        source="Private local capture 0134 / November 2024, 20 images. Manual marks at width=1000. No embedded navigation or image data.",
        scale="Width of east face mapped by w362975664. Median near-grade subset of the street sets relative height. Camera gravity from horizontal axes.",
        caveat="The spread of ground points and disagreement of lateral marks are not independent accuracy estimates. Inspect rejected correspondences, including roof plant and zebra crossing.",
        calibration=params,
        marks=result,
        elevation=rows,
    )
    Path("data/metadata/xinbo-study.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    )
