"""Model-space check poses for No. 3. No images or point clouds used in
a normal build. All image coordinates include the whole video frame.
"""

import json
from pathlib import Path

import numpy as np
from registration import describe, solve_camera
from xinli_plan import CROWN, HIGH, OWNER

W = {
    "n fin": (40.453, 297.371, 36.047),
    "s fin": (40.748, 256.098, 35.849),
    "n fin back": (48.849, 297.371, 36.047),
    "s fin back": (49.304, 256.098, 35.849),
    "s glass w": (39.514, 252.391, 38.413),
    "s glass e": (49.304, 256.098, 38.413),
    "n glass n": (39.291, 297.371, 38.413),
    "n glass e": (48.849, 297.371, 38.413),
    "n glass w": (39.291, 293.682, 38.413),
    "s upper balcony": (39.109, 252.391, 33.062),
    "n upper balcony": (38.887, 293.682, 33.062),
    "s front": (41.051, 237.51, HIGH),
    "disk": (40.856, 242.686, 22.736),
    "s wall corner": (41.051, 247.666, HIGH),
    "awning far": (45.719, 280.487, 8.083),
    "awning n": (41.333, 280.487, 8.083),
    "awning s": (41.333, 270.659, 8.083),
    "sill": (45.754, 279.413, 10.743),
    "foot S": (44.914, 271.69, 2.634),
    "foot N": (44.914, 279.411, 2.634),
    "s base": (40.748, 256.098, 2.676),
    "n corner": (55.387, 298.876, 35.791),
    "n point": (125.44, 298.058, CROWN),
    "n balcony": (60.227, 299.185, 16.818),
    "n balcony2": (60.227, 299.185, 12.098),
}
E = {
    "lower SW": (41.051, 237.51, HIGH),
    "lower SE": (126.481, 238.277, HIGH),
    "SW slot": (57.862, 237.51, HIGH),
    "main SW": (61.305, 235.128, HIGH),
    "main mid": (82.241, 235.128, HIGH),
    "main mid2": (85.614, 235.128, HIGH),
    "main SE": (106.446, 235.128, HIGH),
    "low wing west": (109.875, 238.277, HIGH),
    "low wing east": (126.481, 251.67, HIGH),
    "wing rear SE": (130.488, 251.67, HIGH),
    "wing rear NE": (130.488, 261.276, HIGH),
    "east disk": (126.676, 243.629, 23.192),
    "central plant": (74.418, 251.434, 36.038),
    "north blade": (39.291, 293.682, 38.413),
    "south blade": (39.514, 252.391, 38.413),
    "west blade end": (49.304, 252.391, 38.413),
    "dish east": (95.63, 255.611, 33.084),
    "dish west": (89.391, 255.611, 33.084),
    "stairs": (124.069, 251.377, 36.016),
}
N = {
    **{
        k: W[k]
        for k in ["n fin", "s fin", "n glass n", "s glass w", "s front", "disk", "awning n", "awning s"]
    },
    "s corner": (41.051, 247.666, HIGH),
    "n upper": (55.387, 298.876, 35.791),
    "n end": (130.488, 261.276, HIGH),
    "n south side": (126.481, 238.277, HIGH),
    "n front": (125.44, 298.058, CROWN),
    "n plant": (116.784, 294.742, 31.352),
    "n eastern plant": (124.069, 251.377, 36.016),
    "n plat": (55.142, 297.112, 22.28),
    "n side": (125.44, 297.439, 22.28),
    "n south roof": (60.843, 260.527, HIGH),
}


def solve(debug=False):
    src = json.loads(Path("data/metadata/xinli-study.json").read_text())
    cams = {}
    size = (1000, 563)
    for tag, seq, points, ids, labels, fixed in [
        (
            "west",
            "0197",
            W,
            [824, 959, 1093, 1296],
            ["XLDoorStudy", "XinliStudy", "FinStudy", "ArcStudy"],
            "s front|n fin|s fin|n glass n|s glass w|sill|foot N|awning n|awning s",
        ),
        (
            "east",
            "0140",
            E,
            [14, 320, 565, 932, 1116],
            ["ReturnStudy", "SlotStudy", "DishStudy", "SlabStudy", "GableStudy"],
            "lower SW|lower SE|main SE|wing rear SE|north blade|south blade|east disk|low wing east",
        ),
        (
            "north",
            "0064",
            N,
            [14, 305, 597, 888],
            ["FrontageStudy", "SweepStudy", "NorthHallStudy", "LanternStudy"],
            "n fin|s fin|s front|disk|n end|n south side|n glass n|s glass w|n front|awning n|awning s",
        ),
    ]:
        values = src[tag]
        for i, name in zip(ids, labels):
            key = str(i)
            data = []
            for k, v in points.items():
                if tag == "north":
                    obs = values[k]
                else:
                    if k not in values["marks"]:
                        continue
                    obs = values["marks"][k]["uv"]
                if key in obs:
                    data.append((k, v, obs[key], k in fixed.split("|")))
            if tag == "north":
                initial = np.r_[-204.0, 475.0, 119.0, 2.251, -0.345, 26.43, 0.0]
                bounds = (
                    [-559, 310, 41, 1.7, -0.782, 22, -0.055],
                    [-25, 812, 245, 2.9, -0.1, 32, 0.055],
                )

                def prior(p):
                    return [(p[5] - 26.462) * 1.186, p[6] * 64]
            else:
                initial = np.r_[values["poses"][key], 0.0]
                # Independent local reconstructions meet at the façade. Permit
                # a bounded offset without changing either one in the archive.
                uncertainty = (
                    np.array([4.41, 5.843, 2.78, 0.043, 0.043, 0.947, 0.022])
                    if tag == "east"
                    else np.array([1.478, 1.031, 0.92, 0.025, 0.018, 0.473, 0.023])
                )
                bounds = (initial - 3.47 * uncertainty, initial + 3.47 * uncertainty)

                def prior(p, i0=initial, w=uncertainty):
                    return (p - i0) / w

            pose = solve_camera(data, initial, bounds, size, prior)
            s = describe(data, pose, size, f"Local {seq}_{i:04}")
            if debug:
                print(
                    name,
                    s["fit_count"],
                    s["review_count"],
                    np.round([s["fit_median"], s["review_median"], s["review_max"]], 2),
                    pose.round(2),
                )
            cams[name] = s
    return dict(
        xinli=dict(
            since=52,
            source_id=OWNER,
            warning="Both 0197 and 0140 informed the model. Independent perspective solves for 0064. Not survey registration.",
            cameras=cams,
        )
    )


if __name__ == "__main__":
    solve(True)
