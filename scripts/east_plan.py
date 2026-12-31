"""Retain the six mapped outlines. Split the common blocks above ground.

The real teaching wings have rows of dark sash, high open parapets, two
large rooftop shafts and cut-outs. Stair centre lines come from extent.
The exact landings and number of risers are hypotheses, not survey data.
"""

from shapely import box, union_all

GROUP = "30j · 九至十二教 | East"
NAMES = {
    "w502268399": ("力行楼", 9),
    "w502268398": ("笃学楼", 10),
    "w502268397": ("求新楼", 11),
    "w502268396": ("守正楼", 12),
    "w512993538": ("东组团 · 北侧公共翼", 0),
    "w514960926": ("求新楼 · 折角附楼", -1),
}
REF = (
    "0056 / 0057 / 0207; Che et al. 3D-GloBFP X 2434 rows 1145273,74,78,79,80,81; "
    "private winter photo record nine12-library-reference-20261231 (facade, corridor, courtyard edges)."
)
LO = 0.105
D = 4.452
H = 26.065
LEVELS = (LO, D, 8.79, 13.135, 17.462, 21.796, H)
GATE = box(293.882, 363.851, 305.373, 381.795)
SKY = 5.168
STAIRS = tuple("w149337839" + str(k) for k in range(2, 7))
AXES = ("w331501389", "w331501390", "w331501411", "w502268400", "w502268401", "w649471474")
LANDING = box(313.593, 298.927, 320.358, 304.162)
COURT = box(193.708, 347.017, 218.318, 354.916)
HIGH = {9: 29.545, 10: 29.868, 11: 30.027, 12: 29.839, 0: 26.826, -1: 15.592}
# bottom edge centre, ascending direction, length, landing beyond the
# flight. End two merge into the eastern and western side stairwells.
RUNS = (
    ((286.038, 335.713), (0, 1), 17.477, 12.744, 6.526),
    ((207.669, 342.918), (1, 0), 12.795, 2.084, 4.449),
    ((318.486, 335.906), (0, 1), 10.609, 2.229, 5.674),
    ((282.336, 305.497), (0, -1), 14.105, 5.292, 5.107),
    ((309.382, 301.647), (1, 0), 9.11, 1.85, 3.878),
)
STEPS = union_all(
    [
        box(281.812, 333.331, 290.588, 366.456),
        box(205.919, 339.98, 222.817, 345.827),
        box(314.689, 333.956, 322.111, 349.108),
        box(278.97, 284.873, 285.928, 307.876),
        box(306.774, 298.881, 320.755, 307.745),
    ]
)


def revise(f, t):
    if f.uid not in NAMES:
        return
    label, n = NAMES[f.uid]
    t.update(
        label=label + (f"（{n} 教）" if n > 0 else ""),
        storeys=6 if n >= 0 else 3,
        building_type="school" if n >= 0 else "annex",
        height_m=HIGH[n],
        reference=REF,
        height_basis="High band at roof. Upper lift overrun excluded. Six tiers estimated from openings. Low polygonal annex uses a weak independent 15.5 m estimate."
        if n
        else "25.46 m independent estimate and upper windows between the two lift overruns. Passage below, exact height inferred.",
        status="保留原轮廓。按远摄估计高侧墙、深窗、低裙楼和侧楼梯。背面开间、门位、室内连接、铭牌与屋面设施均有推断。",
    )


def ground(solids):
    return solids.difference(GATE).difference(LANDING).difference(COURT)


def plaza(paths):
    paths.extend(
        [
            STEPS,
            COURT,
            box(191.234, 341.791, 220.807, 349.41),
            box(284.025, 352.184, 293.821, 366.252),
            box(304.781, 351.929, 312.436, 366.118),
        ]
    )


def generate_paths(network):
    lines = {k: list(g.coords) for k, g, w in network if k in AXES + STAIRS}
    assert set(lines) == set(AXES + STAIRS)
    for key, (base, direction, length, extra, width) in zip(STAIRS, RUNS):
        from shapely import LineString, Point

        lane = LineString(lines[key])
        assert lane.distance(Point(base)) < 2.75
        assert (
            lane.distance(Point(base[0] + direction[0] * length, base[1] + direction[1] * length))
            < 1.18
        )
    return dict(traces=lines, flights=[list(step_rows(i)) for i in range(5)])


def step_rows(index):
    (x, y), (u, v), length, extra, width = RUNS[index]
    # 28 treads with a level intermediate rest. The long northern
    # flight also has rests at the quarter positions.
    pauses = (7, 14, 21) if index in (0, 3) else (14,)
    pitch = (length - len(pauses) * 1.144) / 28
    d = 0.0
    for i in range(1, 29):
        span = pitch + 1.144 * (i in pauses)
        z = LO + (D - LO) * i / 28
        yield (x + u * (d + span / 2), y + v * (d + span / 2), u, v, z, width, span)
        d += span
    yield (x + u * (d + extra / 2), y + v * (d + extra / 2), u, v, D, width, extra)


def exclusion():
    return union_all(
        [
            STEPS.buffer(2.477),
            GATE.buffer(1.54),
            COURT.buffer(3.432),
            box(290.77, 333, 307.611, 384.311),
        ]
    )
