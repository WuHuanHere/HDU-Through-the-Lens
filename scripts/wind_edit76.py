"""Wind at Xiasha. Score-time, 24 fps source-time, and four new camera takes.

All 21 cuts reference one Xiasha 76 stage. The output frame index is zero
based. Keep each source span consecutive, including the runners' launch.
Do not move people, alter shot geometry, warp footage, or stretch the music.
"""

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import axis_edit
from campus_edit import FIRST, FPS, LAST, TOTAL

SCENE = Path("scenes/xiasha76-wind.blend")
BASE = Path("scenes/xiasha76.blend")
SHA = "bbf41081a44db55b035e9c2e1915126af1d0106639af7a625c74e9e8bb0c68cc"
SCORE = Path("output/xiasha76-wind/风起下沙.wav")
MIX = SCORE.with_name("风起下沙-放映混音.wav")
SCORE_SHA = "bf0fe0014499f6be0c4eb2ee63f5bb00e779d9dd53eb5d2886e191a397c46b00"
LABEL = "风起下沙 · 21 镜"
TITLE = "HDU Through the Lens · 风起下沙"
FILM = SCORE.with_name("HDU Through the Lens - 风起下沙.mp4")
SHOTS = tuple(axis_edit.edit())
# Eighth-note ticks, 6 frames each. The runner passes on the 72 s arrival.
TICKS = (
    0,
    20,
    32,
    48,
    64,
    80,
    96,
    112,
    126,
    136,
    160,
    184,
    192,
    224,
    232,
    248,
    265,
    304,
    328,
    344,
    360,
    384,
)
TRIM_IN = {7: 12, 9: 6}
# Shot -> (time on the source stage, sinusoidal speed variation, initial bias).
# These are four newly photographed moves. They occupy sunny intervals
# on the original scene clock and retain the original cloud and actor times.
FRESH = {
    6: (56517, -0.085, 0.045),
    10: (56817, 0.135, 0.115),
    11: (56961, -0.09, -0.04),
    16: (57513, 0.025, -0.18),
}
EVENTS = {
    "门塔": (2, 56121),
    "信义楼": (5, 56433),
    "三省问天": (7, 56613),
    "林下自习": (10, 56817),
    "图书馆": (11, 56961),
    "门楣": (12, 57105),
    "校内四季": (13, 57153),
    "穿柱": (13, 57237),
    "藤廊": (15, 57417),
    "蹬地": (17, 57693),
    "越肩": (17, 57723),
    "月雅湖": (18, 57825),
    "夜归": (21, 58161),
}


@dataclass(frozen=True)
class Take:
    number: int
    start: int
    stop: int
    first: int

    @property
    def size(self):
        return self.stop - self.start

    @property
    def last(self):
        return self.first + self.size - 1

    @property
    def origin(self):
        return SHOTS[self.number - 1]

    @property
    def camera(self):
        return ("W" if self.number in FRESH else "D") + self.origin["name"][1:]

    def film_index(self, frame):
        if not self.first <= frame <= self.last:
            raise ValueError((self.number, frame))
        return self.start + frame - self.first

    def native_frame(self, index):
        if not self.start <= index < self.stop:
            raise ValueError((self.number, index))
        return self.first + index - self.start


@lru_cache(None)
def timeline():
    assert FPS == 24 and TOTAL == 2304 and LAST == FIRST + TOTAL - 1
    assert len(SHOTS) == len(TICKS) - 1 == 21
    takes = []
    for n, shot in enumerate(SHOTS, 1):
        lo, hi = TICKS[n - 1] * 6, TICKS[n] * 6
        first = shot["first"] + TRIM_IN.get(n, 0)
        if n in FRESH:
            first = FRESH[n][0]
        take = Take(n, lo, hi, first)
        assert take.size > 0 and FIRST <= first <= take.last <= LAST
        if n in FRESH:
            assert all(
                s["weather"] == shot["weather"] == "sun"
                for s in SHOTS
                if s["first"] <= take.last and s["last"] >= first
            )
        else:
            assert first >= shot["first"] and take.last <= shot["last"]
        takes.append(take)
    assert takes[0].start == 0 and takes[-1].stop == TOTAL
    assert sum(t.size for t in takes if t.number in FRESH) == 486
    return tuple(takes)


def cues():
    return {
        key: timeline()[n - 1].film_index(frame) for key, (n, frame) in EVENTS.items()
    }


def source_time(take, frame):
    """Same optical rails, smooth reparameterisation with true shutter handles."""
    if take.number not in FRESH:
        return frame
    _, a, b = FRESH[take.number]
    u = (frame - take.first) / (take.size - 1)
    v = (
        u
        + a * math.sin(2 * math.pi * u) / (2 * math.pi)
        + b * math.sin(math.pi * u) / math.pi
    )
    return take.origin["first"] + v * (take.origin["last"] - take.origin["first"])


def pose(take, frame):
    return axis_edit.pose(take.origin, source_time(take, frame))


def frames():
    for t in timeline():
        for index in range(t.start, t.stop):
            yield index, t, t.native_frame(index)


if __name__ == "__main__":
    for t in timeline():
        print(t.camera, t.start / FPS, t.stop / FPS, t.first, t.last)
    print({k: v / FPS for k, v in cues().items()})
