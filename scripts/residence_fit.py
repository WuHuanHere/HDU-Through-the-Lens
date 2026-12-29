"""A separate long-baseline reading of the 1280 × 720 library photo.

This check changes one camera, never the footprint or height of a building.
The foreground-only fit is kept for comparison. Far silhouettes are not GCPs.
"""

import numpy as np
from lodging import EAVE_RISE, FLOOR, FLOORS, STAIR_RISE, TOWER
from registration import describe, library_points, project, solve_camera
from site_data import fitted, read


def solve(library, targets=None, parapet=None):
    size = (1280, 720)
    points = library_points(library["params"].values(), front=library.get("front", 517.25))
    revised = targets is not None
    if targets is None:
        targets = {f.name: (f, t) for f, t in fitted(list(read())) if t["building_type"] == "dorm"}

    def corner(name, west, dz=0):
        f, t = targets["宿舍" + name]
        x0, y0, x1, y1 = f.g.bounds
        x, y = min(
            f.g.exterior.coords, key=lambda q: (q[0] - (x0 if west else x1)) ** 2 + (q[1] - y0) ** 2
        )
        return (x, y, ((parapet or FLOORS * FLOOR) if f.uid == TOWER else t["height_m"]) + dz)

    # Eaves along the front row and the west end of the first visible return.
    # Keep both ends of no. 32 out of the solver, including its reported storey count.
    stair_height = STAIR_RISE
    if revised:
        from wenyi import CROWN

        stair_height += CROWN
    marks = [
        ("4S west stair", corner("4南", True), (62, 363), 1),
        ("4S east eave", corner("4南", False), (310, 363), 0),
        ("3 west stair", corner("3", True), (350, 362), 1),
        ("2 east eave", corner("2", False), (954, 368), 1),
        ("4S west ridge", corner("4南", True, stair_height), (62, 346), 0),
        ("3 west ridge", corner("3", True, stair_height), (350, 346), 0),
        ("2 upper roof", corner("2", False, EAVE_RISE), (949, 357), 0),
        ("32 west parapet", corner("32", True), (923, 245), 0),
        ("32 east parapet", corner("32", False), (1096, 245), 0),
        ("30 west end", corner("30", True), (1046, 333), 0),
    ]
    points.extend(marks)
    pose = solve_camera(
        points,
        [-1, 422, 33, 0.04, -0.14, 26, 0, 0.06],
        ([-18, 336, 15, -0.15, -0.46, 16, -0.045, -0.21], [19, 455, 71, 0.19, 0.04, 65, 0.045, 0.21]),
        size,
        lambda p: [p[-1] * 42, p[-2] * 70],
    )
    q = describe(points, pose, size, "library25")
    # Same camera and horizontal footprint for both hypotheses. Model selection only.
    compare = []
    for levels in (int(targets["宿舍32"][0]["building:levels"]), FLOORS):
        xyz = np.asarray([corner("32", side) for side in (True, False)])
        xyz[:, 2] = levels * FLOOR
        pred = project(xyz, pose, size)
        delta = pred - np.array([[923, 245], [1096, 245]])
        compare.append(
            dict(
                levels=levels,
                nominal_m=round(levels * FLOOR, 2),
                delta_xy_px=np.round(delta, 3).tolist(),
                mean_abs_vertical_px=round(float(abs(delta[:, 1]).mean()), 3),
                approximate_roof_line_only=True,
            )
        )
    print("TOWER", compare)
    print("WENYI", q["camera"][0], round(q["review_median"], 2), round(q["review_max"], 2))
    return dict(
        since=15,
        source_id="w512991387, w512991386, w512991385",
        units="m",
        warning="Long-baseline alternative camera for library25. Estimated eaves, roof silhouettes and optical shift. The western and eastern blocks are partly occluded.",
        params={"tower_rise": stair_height, "pitch_rise": EAVE_RISE},
        tower_choices=compare,
        cameras={"Wenyi25": q},
    )
