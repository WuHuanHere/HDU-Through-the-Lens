"""Perspective studies for the sixth teaching building.
Camera fits are local. They do not alter the site CRS or the road anchors.
"""

import json
from pathlib import Path

import numpy as np
import xincheng_plan as P
from registration import describe, solve_camera
from xincheng_plan import LEVELS as L
from xincheng_plan import MN, MS, MW, NORTH, NS, NW, SN, SOUTH, SPINE, STEP, SW, H

HIGH = H + 0.297
LOW = P.TOP + 0.617
WEST = {
    "NW": (NW, NORTH, LOW),
    "north low south": (NW, NS, LOW),
    "north high north": (STEP, NORTH, HIGH),
    "north high south": (STEP, NS, HIGH),
    "north return": (P.NE, P.NN, HIGH),
    "return corner": (SPINE, NS, HIGH),
    "middle NW": (MW, MN, HIGH),
    "middle SW": (MW, MS, HIGH),
    "middle NE": (SPINE, MN, HIGH),
    "middle SE": (SPINE, MS, HIGH),
    "west join north": (MW, MN, P.FRONT - 0.38),
    "west join south": (MW, MS, P.FRONT - 0.38),
    "curve N": (*P.contour(1, P.ALPHA), P.FRONT + 0.817),
    "curve S": (*P.contour(-1, P.ALPHA), P.FRONT + 0.817),
    "portal N": (P.RIM, P.CY + 3.07, 9.979),
    "portal S": (P.RIM, P.CY - 3.07, 9.979),
    "portal base": (P.RIM, P.CY + 3.07, P.LO),
    "badge": (NW - 0.216, NORTH - 5.241, 18.069),
    "landing": (NW, NORTH - 12.116 + 2.658, P.TOP + 0.36),
    "low exit": (STEP, (NORTH + NS) * 0.5, P.TOP + 0.084),
    "south NW": (SW, SN, HIGH),
    "south SW": (SW, SOUTH, HIGH),
    "south NE": (SPINE, SN, HIGH),
    "south rear": (P.SX, SOUTH, HIGH),
    "turn": (P.EAST, P.END, HIGH),
    "tank corner": (P.FOYER, P.END, HIGH),
    "bridge south": (-126.737, SN, 5.563),
    "bridge foot": (SPINE, MN, L[1]),
    "east turret": (P.EYE, 450.372, L[-2] + 0.295),
    "stairs": (SPINE - 1.921, MN + 10.141, P.LO),
}
SOUTH_VIEW = {
    "blade head": (-66.572, 396.658, 29.638),
    "blade head left": (-72.918, 396.658, 29.638),
    "blade joint": (-66.572, 396.658, H + 0.331),
    "blade back": (-66.572, 406.29, 29.638),
    "blade shoe": (-66.572, 396.658, P.LO),
    "blade light": (-72.918, 396.658, H + 0.331),
    "tip": (P.FOYER, P.FOOT, HIGH),
    "tip back": (P.FOYER, P.END, HIGH),
    "fourth sill": (P.FOYER, P.FOOT, L[3]),
    "right return": (P.EYE, 450.372, L[-2] + 0.295),
    "right head": (-55.987, 446.931, 25.39),
    "edge plate": (P.RECESS, 475.568, L[-2] + 0.295),
    "north edge": (P.RECESS, 487.606, L[-2] + 0.295),
}


def solve(debug=False):
    data = json.loads(Path("data/metadata/xincheng-study.json").read_text())
    out = {}
    for i, name, pose in [
        (14, "SixStudy", [-282, 545, 93, 2.289, -0.35, 26.443, -0.018]),
        (305, "ArcadeStudy", [-272, 543, 102, 2.29, -0.353, 26.443, -0.02]),
        (597, "SixRoofStudy", [-231, 504, 104, 2.27, -0.344, 26.45, -0.014]),
        (1199, "SixFinStudy", [-4.19, 112.11, 60.98, -0.0035, -0.126, 26.44, 0.004]),
        (512, "SixSideStudy", [2.49, 300.38, 23.194, 0, -0.083, 26.44, 0.0]),
    ]:
        west = i not in (1199, 512)
        if west:
            fixed = (
                "NW",
                "north low south",
                "middle NW",
                "middle SW",
                "middle NE",
                "south NE",
                "south NW",
                "south SW",
                "south rear",
                "tank corner",
                "middle SE",
                "west join south",
            )
            sig = np.array([11, 11, 7, 0.074, 0.065, 0.76, 0.033])
        else:
            fixed = (
                "blade head",
                "blade shoe",
                "blade joint",
                "tip",
                "tip back",
                "north edge",
                "right return",
            )
            sig = (
                np.array([4.26, 7, 4, 0.021, 0.022, 0.47, 0.014])
                if i == 1199
                else np.array([14, 24, 14, 0.114, 0.095, 1.095, 0.04])
            )
        pts = []
        for key, xyz in (WEST if west else SOUTH_VIEW).items():
            m = data["west" if west else "south"][key]
            if str(i) in m:
                pts.append((key, xyz, m[str(i)], key in fixed))
        start = np.array(pose)

        def prior(p, a=start, sig=sig):
            return 2.21 * (p - a) / sig

        size = (1000, 563)
        cam = solve_camera(pts, start, (start - 3.2 * sig, start + 3.2 * sig), size, prior)
        seq = "0064" if west else "0059" if i == 1199 else "0025"
        test = describe(pts, cam, size, f"Local {seq}_{i:04}")
        out[name] = test
        if debug:
            print(
                name,
                test["fit_count"],
                test["review_count"],
                np.round([test["fit_median"], test["review_median"], test["review_max"]], 2),
                cam.round(2),
            )
            print(
                [(p["point"], round(p["error_px"])) for p in test["observations"] if p["error_px"] > 8]
            )
    return {
        "xincheng": dict(
            since=58,
            source_id=P.OWNER,
            warning="Estimated proportions from 0064, 0059 and 0025. Independent perspective solves, not common control. The stair wall remains less certain. Review landmarks also informed the dimensions.",
            cameras=out,
        )
    }


if __name__ == "__main__":
    solve(True)
