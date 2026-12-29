"""Optional repeat of the 0203 south-entrance detail study.

The three observations per feature were read on 3840-wide video frames.
Keep the source images and reconstruction private. The build uses rounded
dimensions in library_porch.py and does not load this survey or any pictures.
"""

import hashlib
import json
import subprocess

import numpy as np
from library_survey import ROOT, aligned

SHOT = ROOT / "0203-a/study.npz"
PHOTOS = ROOT.parent / "study"
FIT = [14, 449, 667]
CHECK = [304, 521]
UNSEEN = [86, 231, 739]
WIDTH = 3840
# Centres of the pot bases, jamb bottoms, outer cheek and fixed details.
# Coordinates in the 1100 x 516 or 1300 x 550 inspection windows.
STAIRS = {
    "pot_W": [(266, 321), (472, 287), (508, 211), (430, 333), (493, 260)],
    "pot_w": [(389, 322), (580, 302), (596, 242), (548, 341), (596, 284)],
    "pot_e": [(748, 325), (918, 363), (884, 347), (907, 366), (922, 359)],
    "pot_E": [(875, 326), (1043, 387), (993, 386), (1033, 378), (1041, 390)],
    "door_w": [(519, 169), (752, 180), (799, 146), (698, 196), (781, 168)],
    "door_e": [(623, 169), (854, 194), (883, 175), (802, 202), (878, 187)],
    "apron_w": [(155, 475), (324, 411), (341, 306), (298, 477), (338, 374)],
    "wall_w": [(175, 355), (375, 307), (411, 216), (334, 360), (395, 270)],
    "return_w": [(226, 330), (428, 287), (466, 202), (385, 337), (450, 259)],
    # Unclear boundaries due to people, overlapping stone courses and shadow.
    # Keep these for diagnosis. They do not determine a column or sill.
    "pier_w": [(407, 296), (601, 294), (621, 235), (569, 302), (619, 269)],
    "top_e": [(903, 205), (1076, 268), (1017, 265), (1065, 256), (1071, 267)],
}
# Same series, 576 wide windows around the circular opening.
OCULUS = {
    "top": [(288, 49), (287, 61), (265, 46), (271, 64), (292, 56)],
    "bottom": [(288, 328), (289, 337), (272, 315), (271, 344), (296, 330)],
    "rail_w": [(226, 277), (232, 285), (227, 263), (208, 292), (243, 277)],
    "rail_e": [(352, 278), (346, 290), (327, 275), (332, 295), (354, 285)],
    "post": [(288, 258), (289, 268), (273, 250), (271, 274), (296, 262)],
    "sill_w": [(208, 231), (227, 240), (236, 221), (194, 246), (243, 233)],
    "sill_e": [(369, 232), (378, 244), (350, 232), (355, 247), (380, 241)],
    "pane": [(289, 181), (302, 192), (274, 173), (276, 195), (301, 186)],
}


def offset(n, eye=False):
    if eye:
        return np.array([1620, 558] if n == 14 else [1640, 550])
    return np.array([1350, 1632] if n == 14 else [1200, 1610])


def photo(n):
    return PHOTOS / f"0203_{n:04}.jpg"


def digest(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def points(q):
    for k, marks in {**STAIRS, **OCULUS}.items():
        uv = {
            n: pos + offset(n, k in OCULUS)
            for n, pos in zip(FIT + CHECK, marks, strict=True)
        }
        p, err = q.meet({n: uv[n] for n in FIT}, WIDTH)
        residuals = [
            float(np.linalg.norm(q.project(n, p, WIDTH) - uv[n])) for n in CHECK
        ]
        yield (
            k,
            {
                "xyz": p.round(3).tolist(),
                "fit_max_px": round(float(max(err.values())), 2),
                "check_px": np.round(residuals, 2).tolist(),
                "accepted": bool(max(err.values()) <= 3.5 and max(residuals) <= 5),
            },
        )


def lanterns(q):
    # The centres of the four trusses are the useful repeatable features.
    # Do not triangulate moving people or the foliage hiding the bases.
    data = {
        "west_outer": {
            449: (657, 1894),
            957: (1011, 1479),
            1102: (1155, 1408),
            667: (765, 1685),
        },
        "west_inner": {
            449: (1148, 1769),
            957: (1363, 1489),
            1102: (1461, 1439),
            667: (1205, 1633),
        },
        "east_outer": {
            1392: (1046, 2134),
            1537: (966, 2000),
            1609: (1023, 1918),
            1464: (917, 2092),
        },
        "east_inner": {
            1392: (1504, 1926),
            1537: (1449, 1854),
            1609: (1500, 1807),
            1464: (1399, 1904),
        },
    }
    result = {}
    for name, points_2d in data.items():
        n, last = points_2d.popitem()
        p, e = q.meet(points_2d, WIDTH)
        delta = np.linalg.norm(q.project(n, p, WIDTH) - last)
        if max(e.values()) > 3.5 or delta > 5:
            raise ValueError((name, e, delta))
        result[name] = {
            "fit": list(points_2d),
            "check": n,
            "xyz": p.round(3).tolist(),
            "fit_max_px": round(float(max(e.values())), 3),
            "check_px": round(float(delta), 3),
        }
    return result


def rim(q):
    # No pose or projected centre adjustment. Compare the two candidate
    # stone radii on the other frames in this sequence.
    results = {}
    for r in (4.467, 4.705):
        residuals = []
        for n in CHECK:
            for k, sign in [("top", 1), ("bottom", -1)]:
                pos = [3, 527.96, 48.59 + r * sign]
                uv = offset(n, True) + OCULUS[k][(FIT + CHECK).index(n)]
                residuals.append(np.linalg.norm(q.project(n, pos, WIDTH) - uv))
        results[str(r)] = {
            "check_px": np.round(residuals, 3).tolist(),
            "median_px": round(float(np.median(residuals)), 3),
        }
    return results


def throat(q):
    """Compare a uniform bore with a two-part splay at fixed camera poses.

    Manually identified left, right and upper limits of the dark opening.
    Intersect the projected ranges along each image axis. This approximation
    ignores occlusion by small fittings and discrete joints. Inspect from
    additional views withheld while choosing the profile.
    """
    marks = {
        14: (192, 386, 88),
        449: (213, 386, 100),
        667: (222, 361, 85),
        304: (181, 370, 104),
        521: (229, 392, 95),
        86: (173, 367, 95),
        231: (223, 416, 99),
        739: (250, 376, 78),
    }
    a = np.linspace(0, 2 * np.pi, 384, endpoint=False)

    def opening(n, d, r):
        x = np.cos(a) * r
        y = 528.26 - 3.84 * (x / 22.43) ** 2 + d
        z = np.sin(a) * r
        xyz = np.column_stack((x + 3, y, z + 48.59))
        u, v = (q.project(n, xyz, WIDTH) - offset(n, True)).T
        return [u.min(), u.max(), v.min()]

    def project(section):
        errors = {}
        for n, observation in marks.items():
            runs = np.array([opening(n, d, r) for d, r in section])
            ends = np.where([True, False, True], runs.max(axis=0), runs.min(axis=0))
            errors[n] = ends - observation

        def rms(ids):
            return round(
                float(np.sqrt(np.mean(np.square([errors[n] for n in ids])))), 3
            )

        return {
            "setback_radius_m": section,
            "xy_errors_px": {str(n): d.round(3).tolist() for n, d in errors.items()},
            "development_rms_px": rms(FIT + CHECK),
            "additional_rms_px": rms(UNSEEN),
        }

    return {
        "note": "Projected crop extents at fixed poses, ordered left, right, top. "
        "Approximate silhouettes. Additional views in the same orbit excluded "
        "from choosing the recess profile. No independent survey.",
        "additional": UNSEEN,
        "straight_pilot": project([(-0.295, 3.952), (1.594, 3.80)]),
        "splayed": project([(-0.254, 3.952), (0.472, 3.4), (1.449, 3.34)]),
    }


def nosings(q):
    # Median across a clear band reduces occlusion and small paving joints.
    # The fall from each bright metal lip to the face below is a clearer
    # landmark than absolute brightness, which includes paving reflections.
    gray = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-i",
            str(photo(14)),
            "-vf",
            "crop=1100:516:1350:1632",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    im = np.frombuffer(gray, dtype=np.uint8).reshape(516, 1100)
    result = {}
    for name, lo, hi, bottom, top in [
        ("outer", 510, 580, 441, 330),
        ("inner", 500, 590, 301, 204),
    ]:
        profile = -np.diff(np.median(im[:, lo:hi], axis=1))
        # Count dominant maxima above a local threshold independently of
        # either model's number of risers. Merge flat-topped responses.
        peaks = []
        for i in range(bottom + 2, top - 3, -1):
            if profile[i] < np.max(profile[i - 5 : i + 6]):
                continue
            if profile[i] - np.min(profile[i - 3 : i + 4]) < 9:
                continue
            if not peaks or peaks[-1] - i > 5:
                peaks.append(i)
        # Sensitivity to assumed step height, with a common street datum.
        # The median at the foot of the apron is above distant forecourt
        # paving in this relative reconstruction. Do not move the campus.
        pitches = []
        for rise in [0.158, 0.165, 0.171]:
            base = 0.4 + (len(result["outer"]["rows"]) * rise if result else 0.0)
            ys = [
                q.intersect(
                    14, offset(14) + [(lo + hi) / 2, v], 2, base + (j + 1) * rise, WIDTH
                )[1]
                for j, v in enumerate(peaks)
            ]
            pitches.append(round(float(np.median(np.diff(ys))), 3))
        result[name] = {
            "rows": peaks,
            "median_run_m_if_rises_158_165_171_mm": pitches,
        }
    return result


def study():
    q, _, _, stats = aligned()
    obs = dict(points(q))
    ok = {k: np.array(r["xyz"]) for k, r in obs.items() if r["accepted"]}
    door = (ok["door_w"] + ok["door_e"]) * 0.5
    pots = np.median([ok["pot_" + key] for key in "WweE"], axis=0)
    return {
        "scope": "Local 0203. Relative only. Same camera and OSM scale as library-orbit.json. "
        "Check frames excluded from ray intersections. Same reconstruction and series, "
        "not external controls. Count visible nosings, not surveyed risers.",
        "input_sha256": {
            p.name: digest(p)
            for p in [
                SHOT,
                *(
                    photo(i)
                    for i in FIT + CHECK + UNSEEN + [957, 1102, 1392, 1464, 1537, 1609]
                ),
            ]
        },
        "width": WIDTH,
        "reconstruction": stats,
        "fit_frames": FIT,
        "check_frames": CHECK,
        "marks": obs,
        "lamp_trusses": lanterns(q),
        "rim_model_comparison": rim(q),
        "reveal": throat(q),
        "nosings": nosings(q),
        "dimensions_m": {
            "door_width": round(float(np.linalg.norm(ok["door_e"] - ok["door_w"])), 3),
            "pot_to_door_depth": round(float(door[1] - pots[1]), 3),
            "pot_to_door_rise": round(float(door[2] - pots[2]), 3),
            "apron_bend_to_wall": round(float(ok["wall_w"][1] - ok["apron_w"][1]), 3),
            "oculus_post_above_ring_base": round(
                float(ok["post"][2] - ok["bottom"][2]), 3
            ),
        },
    }


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, ensure_ascii=False))
