"""Photograph the campus on a new clock. Zero-based edit, inclusive stage frames."""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, radians, sin
from pathlib import Path

from wind_edit76 import FIRST, FPS, LAST, SHOTS, TOTAL
from wind_edit76 import Take as Wind
from wind_edit76 import timeline as wind

BASE = Path("scenes/xiasha76-wind.blend")
SHA = "20289394f1771aac5c10c45d0fc69189b3f2afe7133b46e9a5fd1bc9c702c93f"
SCENE = Path("scenes/xiasha76-daybreak-b.blend")
OUT = Path("output/xiasha76-daybreak")
TITLE = "HDU Through the Lens · 向光跑去"
FILM = OUT / "HDU Through the Lens - 向光跑去.mp4"
LABEL = "向光跑去 · 22 镜"
# Photograph the pickups on the original campus clock, even where the edit overlaps.
# First column is the incoming frame, from the transient map of the final recording.
CUTS = (
    (0, "D01", 56004),
    (97, "H02", 56109),
    (181, "D03", 56198),
    (301, "D04", 56346),
    (385, "D05", 56443),
    (457, "W06", 56517),
    (553, "H07", 56617),
    (637, "D09", 56841),
    (685, "D08", 56731),
    (769, "W10", 56817),
    (877, "H10", 56925),
    (961, "W11", 56961),
    (1105, "D12", 57105),
    (1153, "D13", 57153),
    (1345, "D14", 57348),
    (1405, "H15", 57419),
    (1489, "W16", 57513),
    (1591, "D17", 57585),
    (1825, "D18", 57825),
    (1969, "D19", 57969),
    (2065, "H20", 58065),
    (2161, "H21", 58161),
)
# lens, f-stop, frame note
OPTICS = {
    "H02": (38, 4, "门塔校徽 · 抬升横移"),
    "H07": (26, 5.6, "三省问天 · 水轴转向东翼"),
    "H10": (47, 2.5, "同窗 · 从桌前移焦至图书馆"),
    "H15": (19, 6.3, "藤廊寄梦 · 一拍一跨"),
    "H20": (31, 4, "问鼎入夜 · 回旋放慢"),
    "H21": (30, 5.6, "长虹揽月 · 退行收束"),
}


@dataclass(frozen=True)
class Take(Wind):
    key: str

    @property
    def camera(self):
        return self.key + (" Pages" if self.key == "H10" else self.origin["name"][3:])

    @property
    def section(self):
        return OPTICS[self.key][2] if self.key in OPTICS else self.origin["section"]

    @property
    def light(self):
        return self.origin["weather"]


@lru_cache(None)
def timeline():
    runs = []
    for (lo, key, first), hi in zip(CUTS, [r[0] for r in CUTS[1:]] + [TOTAL]):
        n = int(key[1:])
        t = Take(n, lo, hi, first, key)
        assert t.size > 0 and FIRST <= first <= t.last <= LAST
        if key.startswith("D"):
            assert (
                t.origin["name"] == t.camera
                and t.origin["first"] <= first <= t.last <= t.origin["last"]
            )
        elif key.startswith("W"):
            w = wind()[n - 1]
            assert t.camera == w.camera and w.first <= first <= t.last <= w.last
        else:
            assert key in OPTICS and all(
                s["weather"] == t.light
                for s in SHOTS
                if s["first"] <= t.last and s["last"] >= first
            )
        runs.append(t)
    assert len({t.key for t in runs}) == len(runs) and runs[0].start == 0
    return tuple(runs)


def pickups():
    return tuple(t for t in timeline() if t.key in OPTICS)


def frames():
    for t in timeline():
        for index in range(t.start, t.stop):
            yield index, t, t.native_frame(index)


# w855691224, original spine of the actual 23-bay Wenyi arcade in this campus.
# Verify both ends and every intermediate bay against the .blend on read.
WEST = (-70.48711402663453, 780.0288694847977)
EAST = (-8.598101402450927, 779.119610982433)
PITCH = 2.691117024674401
BAYS = 23
BAY_IN = 14.66
STEP = 12


def station(bay):
    return tuple(a + (b - a) * (bay / BAYS) for a, b in zip(WEST, EAST, strict=True))


def pose(t, frame):
    u = (frame - t.first) / (t.size - 1)
    if t.key == "H02":
        v = u + 0.055 * sin(pi * u) / pi
        a = radians(-122 + 32 * v)
        r = 24.5 - 3.5 * v
        return (
            (34.5 + r * cos(a), 3.45 + r * sin(a), 18.2 + 5.7 * v),
            (31.95 + 2.78 * v, 3.45, 22.12 - 0.54 * v),
            radians(0.65 + 0.85 * sin(pi * u)),
        )
    if t.key == "H07":
        v = u - 0.04 * sin(pi * u) / pi
        a = radians(-120.5 + 58.5 * v)
        r = 39.7 - 1.2 * sin(pi * v)
        return (
            (2.52 + r * cos(a), 320 + r * sin(a), 9.2 + 13.3 * v),
            (1.35 + 1.17 * v, 320, 10.3 + 0.38 * v),
            radians(-1.6 - 1.45 * sin(pi * u)),
        )
    if t.key == "H10":
        return (
            (10.61 + 1.06 * u, 467.69 + 1.17 * u, 1.18 + 0.24 * u),
            (10.44 + 0.53 * u, 472.07, 1.38 + 0.28 * u),
            radians(-0.18 - 0.22 * u),
        )
    if t.key == "H15":
        x, y = station(BAY_IN + (frame - t.first) / STEP)
        return (
            (x, y - 0.026 * sin(2 * pi * u), 1.575 + 0.146 * sin(pi * u) + 0.034 * u),
            (x + 16, y - 0.242, 1.705 + 0.11 * sin(pi * u)),
            radians(0.49 * cos(pi * u)),
        )
    if t.key == "H20":
        v = u + 0.18 * sin(pi * u) / pi
        a = radians(-64 - 35 * v)
        r = 42.1 - 1.8 * v
        return (
            (2.52 + r * cos(a), 320 + r * sin(a), 12.6 - 4.4 * v),
            (2.52, 320, 10.85 - 0.45 * v),
            radians(1.55 - 1.32 * u),
        )
    if t.key == "H21":
        v = 1 - (1 - u) ** 2 * (1 - 0.35 * u)
        return (
            (3.2 - 15.4 * v, -60 - 40 * v, 6.15 + 14.0 * v * (0.34 + 0.66 * v)),
            (6.15 - 2 * v, 10 + 5 * v, 12.25 - 0.75 * v),
            radians(-0.62 * (1 - u) ** 2),
        )
    raise KeyError(t.key)


def focus(t, frame, nominal):
    if t.key != "H10":
        return nominal
    # Pull in dioptres from the two near shoulders to the library entrance.
    u = (frame - t.first) / (t.size - 1)
    v = max(0, min(1, (u - 0.26) / 0.55))
    w = (1 - cos(pi * v)) / 2
    return 1 / ((1 - w) / (nominal - 0.59) + w / 43)


def cues():
    source = {t.key: t for t in timeline()}
    indices = {
        name: source[key].start
        for key, name in [
            ("H02", "校徽"),
            ("D03", "红桁架"),
            ("D05", "信义楼"),
            ("H07", "三省问天"),
            ("D08", "穿廊"),
            ("W10", "林下自习"),
            ("H10", "同窗"),
            ("W11", "图书馆"),
            ("D12", "门楣"),
            ("D13", "校内四季"),
            ("H15", "藤廊"),
            ("D17", "入弯"),
            ("D18", "月雅湖"),
            ("D19", "蓝调"),
            ("H20", "广场灯火"),
            ("H21", "夜归"),
        ]
    }
    for name, key, frame in (
        ("穿柱", "D13", 57237),
        ("蹬地", "D17", 57693),
        ("越肩", "D17", 57723),
    ):
        indices[name] = source[key].film_index(frame)
    return indices


if __name__ == "__main__":
    for t in timeline():
        print(t.camera, t.start / FPS, t.stop / FPS, t.first, t.last, t.light)
