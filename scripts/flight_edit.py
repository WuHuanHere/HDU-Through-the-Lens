"""《风起下沙》. Editorial timings and paths shared by Blender, music and finishing.

Coordinates in local metres. Lens in mm. Circular arcs use azimuth in degrees
from +X towards +Y. Each move has independent eye and aim, plus two banks in
degrees. Values describe the digital model, never coordinates for a real flight.
"""

from math import cos, pi, radians, sin

FPS = 24
BPM = 120
FIRST = 56001
BEAT = 60 * FPS // BPM


def arc(x, y, r, a, b, z, h):
    return dict(origin=(x, y), radius=r, start=a, end=b, height=(z, h))


# duration in quarter notes, field of view, aperture, eye, aim, bank, speed ramp
# fmt: off
SHOTS = [
    ('Approach','长虹揽月 · 破晓','dawn',10,27,6.3,
     [(-26,-113,40),(-22,-76,13),(1,-45,5.3)], [(5,19,10),(7,9,10)],(-4,1),.26),
    ('Crest','门塔 · 校徽','dawn',6,35,5.6,
     arc(34.5,4,20,-145,-76,18.3,26), [(34.5,3.45,22.5)],(4,9),-.12),
    ('Through','南门 · 穿越桁架','sun',10,20,6.3,
     [(3.3,-32,3.2),(2.6,0,2.8),(4.9,29,3.65)],[(3,22,5),(3,48,2.5)],(-2,3),.15),
    ('Stone','中心花坛 · 校名石','sun',4,42,4.5,
     [(-.8,32.8,1.68),(4.9,34.2,1.43)],[(2.54,48.1,1.36)],(-1,1),-.18),
    ('Axis','致远广场 · 中轴','sun',8,25,8,
     [(13,76,20),(7,111,36),(2,167,49)], [(1.8,196,1.2),(2.5,320,4)],(6,-2),.19),
    ('Brick','信义楼 · 红砖','sun',6,33,5.6,
     [(-11.7,112.6,15.3),(-33.4,114.4,13.1),(-51.4,117.6,10.4)], [(-42,143,14),(-89,153,12)],(-4,-8),-.12),
    ('Water','浅渠 · 贴水','sun',6,22,6.3,
     [(-18.972,202.7,1.72),(-19.41,218.2,.47),(-19.29,233.43,1.31)], [(-19.1,224,.15),(-19.27,236,.09),(-15.38,256,3.48)],(-4,6),-.13),
    ('Question','问鼎广场 · 三省问天','sun',10,27,6.3,
     arc(2.52,320,31,-143,-30,6.8,24.5), [(2.52,320,8.71),(2.52,320,10.7)],(-8,-12),.16),
    ('East','东区 · 下穿连廊','sun',8,20,6.3,
     [(298.91,331.8,3.14),(299.02,361,2.34),(299.45,386.84,2.73)],[(299.62,365,3.14),(299.6,406,3.51)],(4,-5),.22),
    ('Wings','九至十二教 · 天井','sun',6,27,8,
     arc(299,325,72,-47,5,50,65),[(292,326,13),(281,323,13)],(-11,-5),-.12),
    ('Readers','图书馆前 · 林下自习','sun',10,32,4.8,
     [(-7.1,433.1,2.62),(-6.3,442.2,1.68),(-5.2,450.9,1.81)], [(-11.3,446,1.35),(-12.2,450.5,1.23),(-9,458,1.63)],(2,-2),-.23),
    ('Library','图书馆 · 书页','sun',10,24,7.1,
     arc(3,534,87,-123,-59,18.7,43.6),[(3,527,24.1),(3,527,26.3)],(-6,-3),.16),
    ('Inscription','图书馆 · 门楣','sun',4,56,5.6,
     [(8.6,504,11.2),(1.3,506.42,13.36)],[(3,528,14)],(2,0),-.22),
    ('Street','学林街 · 下课','sun',8,24,6.3,
     [(-126,618.2,3.27),(-89,618.72,2.93),(-53,618.81,3.66)], [(-83,621,5),(-21,620.28,6)],(4,-2),.16),
    ('Rooms','文一苑 · 住在校园','sun',8,30,7.1,
     arc(-26,808,47,-135,-63,35.6,22.7),[(-26,810,10),(-24,801,9)],(-5,-10),-.12),
    ('Arbor','文一苑 · 藤廊寄梦','sun',10,19,6.3,
     [(-66.34,779.99,1.57),(-45.2,779.61,1.84),(-20.8,779.29,1.67)], [(-47,779.64,1.81),(-9.7,779.12,1.76)],(2,-3),-.32),
    ('Arena','体育馆 · 悬索','sun',10,23,6.3,
     [(-185.7,552,34),(-200,528,18),(-225.7,524,4.65)], [(-291,531,10),(-281,529,13)],(9,-2),.16),
    ('Bend','田径场 · 入弯','sun',8,25,7.1,
     arc(-298.637,720.391,42.85,-97,-11,15.4,1.24), [(-270,689,3),(-256,704,2),(-256,739,.76)],(-12,-8),.18),
    ('Surface','跑道 · 起跑','sun',4,34,6.3,
     [(-255.517,731.3,.385),(-255.484,731.346,.362),(-255.467,731.431,.372),(-255.39,731.59,.471),(-255.31,732.86,.672)], [(-255.546,731.91,.0724),(-255.524,731.97,.0724),(-255.46,732.37,.0724),(-255.34,733.45,.118),(-255.23,735.85,.174)],(1.1,-1.2),.04),
    ('Sprint','田径场 · 冲线','sun',8,21,7.1,
     [(-255.2,737,.92),(-256.1,773,.85),(-257,812.82,16.38)], [(-255.9,757,1.06),(-277,840,3.26)],(-2,10),.27),
    ('Lake','月雅湖 · 追光','dusk',10,29,6.3,
     [(120.3,48.9,3.4),(119,34,1.45),(93,21.6,3.53)], [(17,6,7.7),(31,7,9.5)],(5,-6),-.16),
    ('Violet','蓝调 · 回望校园','blue',8,32,7.1,
     [(43,563,93),(9,522,78),(-19,480,80)], [(1,248,1),(3,209,8)],(-4,5),.1),
    ('Halo','三省问天 · 灯起','night',8,26,5.6,
     arc(2.52,320,34,-37,-125,13.2,4.32),[(2.52,320,9),(2.52,320,10.6)],(10,5),-.11),
    ('Return','南门 · 留一盏灯','night',12,29,6.3,
     [(4.18,-23,2.93),(-9.4,-65,6.08),(-13.1,-102,24.4)],[(8.2,8,10),(4.1,15,11.3)],(-3,0),-.14),
]
# fmt: on
TOTAL = sum(r[3] for r in SHOTS) * BEAT
LAST = FIRST + TOTAL - 1
assert TOTAL == 96 * FPS and len(SHOTS) == 24 and 60 * FPS == BEAT * BPM


def evaluate(path, t):
    if isinstance(path, dict):
        x, y = path["origin"]
        r = path["radius"]
        a = radians(path["start"] + (path["end"] - path["start"]) * t)
        z, h = path["height"]
        return x + r * cos(a), y + r * sin(a), z + (h - z) * t
    while len(path) > 1:
        path = [tuple(x + (y - x) * t for x, y in zip(p, q)) for p, q in zip(path, path[1:])]
    return tuple(path[0])


def pose(shot, frame):
    t = (frame - shot["first"]) / (shot["last"] - shot["first"])
    f = t - shot["ramp"] * sin(2 * pi * t) / (2 * pi)
    a, b = shot["bank"]
    roll = radians((a + (b - a) * f) * (0.33 + 0.67 * sin(pi * t)))
    here, target = evaluate(shot["eye"], f), evaluate(shot["aim"], f)
    if shot["name"] == "D11 Readers":
        # The aircraft settles to a walking pace on the reading-garden pass.
        # Blend out bob and sway as it banks away from the desks.
        dt = (frame - shot["first"]) / FPS
        gait = sin(pi * t) ** 2
        here = (
            here[0] + 0.015 * gait * sin(2 * pi * dt),
            here[1],
            here[2] + 0.012 * gait * cos(4 * pi * dt),
        )
    return here, target, roll


def edit():
    start = FIRST
    for i, (slug, section, weather, beats, lens, fstop, eye, aim, bank, ramp) in enumerate(SHOTS, 1):
        stop = start + beats * BEAT
        yield dict(
            name=f"D{i:02} {slug}",
            section=section,
            weather=weather,
            beats=beats,
            lens=lens,
            fstop=fstop,
            first=start,
            last=stop - 1,
            eye=eye,
            aim=aim,
            bank=bank,
            ramp=ramp,
            entry=evaluate(eye, 0),
            exit=evaluate(eye, 1),
            start_target=evaluate(aim, 0),
            end_target=evaluate(aim, 1),
        )
        start = stop


def samples():
    for s in edit():
        a, b = s["first"], s["last"]
        yield from (a, (a + b) // 2, b)


if __name__ == "__main__":
    import json
    import sys

    if "--samples" in sys.argv:
        print(*samples())
    else:
        print(
            json.dumps(
                dict(fps=FPS, bpm=BPM, frames=TOTAL, seconds=TOTAL / FPS, shots=list(edit())),
                ensure_ascii=False,
                indent=2,
            )
        )
