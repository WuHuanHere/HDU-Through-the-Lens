"""Independent training session on the fitted western oval.

The campus and the edit share one set of actors. Lanes and metre positions
are derived from the ring, never from view-dependent offsets. The drills,
practice lines, clothing and equipment are staging, not field observations.
"""

from math import pi, sin, cos
import numpy as np

from campus_edit import LAUNCH, LAST, FIRST
from mesh import Builder
from sprint_poses import COAST, FPS, KNOTS, sprint, travel
from student_kit import Character
from student_mesh import Figure, JOINTS, TEAM
import track_course as oval

GROUP = "38b · 训练 | Track practice"
# Athlete, lane, reaction offset in frames, time scale
SPRINTERS = ((0, 4, 0, 1.0), (1, 2, 2, 0.972), (2, 6, 1, 1.016), (3, 7, 4, 0.944))


def save_rig(kit, fig, poses, knots):
    at = fig.at
    lower = at("spine04")
    upper = 0.70 * at("spine02") + 0.30 * at("spine01")
    axes = {
        "hip": ("", np.zeros(3), lower),
        "lumbar": ("hip", lower, upper),
        "rib": ("lumbar", upper, at("neck01")),
        "neck": ("rib", at("neck01"), at("head")),
        "head": ("neck", at("head"), at("head", True)),
    }
    for side in (".L", ".R"):
        for name, parent, before, after in (
            ("thigh", "hip", "upperleg01", "lowerleg01"),
            ("shin", "thigh", "lowerleg01", "foot"),
            ("shoe", "shin", "foot", "foot"),
            ("arm", "rib", "upperarm01", "lowerarm01"),
            ("forearm", "arm", "lowerarm01", "wrist"),
            ("palm", "forearm", "wrist", "finger3-1"),
            ("fingers", "palm", "finger3-1", "finger3-2"),
            ("tips", "fingers", "finger3-2", "finger3-3"),
            ("thumb", "palm", "finger1-1", "finger1-2"),
        ):
            head = at(before + side)
            tail = at(after + side, name in ("shoe", "tips"))
            if name == "shoe":
                tail = head + 2.37 * (tail - head)
            axes[name + side] = (parent if parent in ("hip", "rib") else parent + side, head, tail)
    assert tuple(axes) == JOINTS
    kit.info["rig_joints"] = [(name, axes[name][0]) for name in JOINTS]
    kit.data["rig_rest"] = np.array([v[1:] for v in axes.values()], dtype="f")
    kit.data["rig_weights"] = fig.wt.astype("f")
    matrices = np.broadcast_to(np.eye(4), (len(poses), len(axes), 4, 4)).copy()
    for i, p in enumerate(poses):
        for j, key in enumerate(JOINTS):
            r, t = p.controls[key]
            matrices[i, j, :3, :3] = r
            matrices[i, j, :3, 3] = t
    kit.data["rig_matrices"] = matrices.astype("f")
    # Store a few independent skinned checks for the reopened Blender rig.
    for i in (-19, 0, 3, 8, 12, 22, 48):
        kit.data["contact" + str(i)] = poses[knots.index(i)].bake().astype("f")


def timetable(start, speed, knots, loop, period):
    # Duplicate only the timing of the steady gait, never the acceleration.
    stream = [(start + t / speed, k) for k, t in enumerate(knots)]
    assert knots[-1] == loop + period and (LAST + 2) > start
    while stream[-1][0] < LAST + 2:
        base = stream[-1][0]
        stream.extend((base + (t - loop) / speed, k) for k, t in enumerate(knots) if t > loop)
    return np.array(stream, dtype="d")


def trajectory(lane, start, speed):
    frames = np.arange(start, LAST + 4, 1)
    course = [oval.oval(lane, oval.ORIGIN + travel((f - start) * speed / FPS)) for f in frames]
    return np.column_stack((frames, course)).astype("f")


def starting_block(b, fig, pose, x, y):
    """Two textured slanted footrests fitted to the soles and a vented rail."""
    level = oval.GRADE
    s = pose.scale
    b.box(x, y - 0.488 * s, level, 0.041, 0.798 * s, 0.029, "railgrey")
    for i in range(16):
        b.box(x, y + (-0.855 + i * 0.048) * s, level + 0.029, 0.031, 0.018, 0.0008, "steel")
    for j in (-0.865, -0.13):
        b.box(x, y + j * s, level, 0.182, 0.049, 0.009, "railgrey")
        for sg in [-1, 1]:
            b.cyl(x + sg * 0.073, y + j * s, level + 0.009, 0.0032, 0.007, "steel", 8)
    for side, sg in [("L", -1), ("R", 1)]:
        centre, r = pose.feet[side]
        tip = x + centre[0]
        axis = r[:, 1]
        normal = r[:, 2]
        # Bottom face of the sole transformed into the inclined plate frame.
        bottom = centre + normal * (fig.sole[side][:, 2].min() - 0.0035)
        anchor = bottom + axis * ((0.039 - bottom[2]) / axis[2])
        foot = np.array((x, y, level)) + anchor
        high = foot - axis * 0.194 * s
        pts = []
        for depth in (-0.024, 0.0):
            for end in (foot, high):
                for off in (-0.065, 0.065):
                    pts.append(end + depth * normal + off * r[:, 0])
        for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (2, 6, 7, 3), (2, 0, 4, 6)):
            b.poly([pts[v] for v in f], "graphite" if f[0] == 4 else "railgrey")
        for j in range(1, 12):
            at = foot - axis * j * 0.0154 * s
            b.rod(at - 0.062 * r[:, 0], at + 0.062 * r[:, 0], 0.0017, "rubber", 6)
        for dx in (-0.049, 0.049):
            b.rod(
                (tip + dx, high[1] - 0.014, level + 0.014),
                high + dx * r[:, 0] - 0.022 * normal,
                0.009,
                "silver",
                8,
            )
            b.rod(
                (tip + dx, foot[1] - 0.033, level + 0.014),
                high + dx * r[:, 0] - 0.022 * normal,
                0.008,
                "railgrey",
                8,
            )
        b.box(
            tip, high[1] + 0.039, level + 0.002, 0.133, abs(foot[1] - high[1]) + 0.077, 0.014, "steel"
        )
        for j in (0, 1):
            b.cyl(tip + sg * 0.046, high[1] + 0.079 * j, level + 0.016, 0.008, 0.0073, "railgrey", 8)


def race(kit):
    oval.validate(kit.info["athletics"]["grounds"][0])
    kit.info["runners"] = []
    kit.info["sprint_group"] = GROUP
    with kit.mesh(
        GROUP, "起跑器 · 西场训练", blocks=True, basis="Staged from HDU sports references"
    ) as blocks:
        for n, lane, delay, rate in SPRINTERS:
            fig = Figure(TEAM[n])
            runner = Character(fig)
            rig = lane == oval.HERO
            # Between two 24 Hz poses the FK chain can swing the toe below
            # grade during the shutter. Resolve the drive and accelerated
            # stance at the capture's native 120 Hz, keeping the cut at 24.
            knots = KNOTS
            if rig:
                knots = tuple(k for k in KNOTS if k < 0) + tuple(
                    i / 5 for i in range((COAST + 12) * 5 + 1)
                )
            poses = [sprint(fig, k / FPS) for k in knots]
            name = f"短跑 · 第 {lane} 道"
            code = "runner" + str(lane)
            start = LAUNCH + delay
            if rig:
                save_rig(kit, fig, poses, knots)
                runner.write(kit, name, fig.coords)
            else:
                coords = np.stack([runner.shape(p) for p in poses])
                assert np.max(np.abs(coords[-1] - coords[-13])) < 0.0001
                runner.write(kit, name, coords[0])
                kit.data[code + "poses"] = coords[1:]
            kit.data[code + "time"] = timetable(start, rate, knots, COAST, 12)
            kit.data[code + "path"] = path = trajectory(lane, start, rate)
            kit.info["runners"].append(
                dict(code=code, lane=lane, rig=rig, start=start, rate=rate, mode="sprint")
            )
            x, y, a = path[0, 1:].tolist()
            kit.instance(
                GROUP,
                name,
                (x, y, oval.GRADE),
                1,
                a,
                athlete=code,
                lane=lane,
                drive=start,
                basis="Fictional students · MakeHuman CC0 · CMU 104_53 and 104_54 + independent starts",
            )
            starting_block(blocks, fig, poses[knots.index(0)], x, y)
            print("SPRINT", code, len(fig.coords), len(path), flush=True)
    import practice

    practice.build(kit, GROUP)
