"""Fast FPV / drone edit for edition 66.

The positions are deliberately drawn from the saved campus coordinates. Each
shot has a wide establishing move, a low pass, or an orbit. A small roll is
applied around the camera's optical axis for a restrained FPV feel.
"""

FPS = 24
FIRST = 52001
BEAT = 24

# name, title, weather, beats, lens, f-stop, entry, entry-target, exit, exit-target, roll
SHOTS = [
    ("GateDive", "南门 · 俯冲入场", "after", 5, 24, 5.6, (-34, -92, 26), (2, -25, 10), (-8, -42, 5), (3, 12, 12), -0.10),
    ("GateOrbit", "门塔 · 环绕校徽", "after", 4, 36, 4.5, (43, 6, 23), (34, 5, 18), (15, 29, 17), (34, 5, 18), 0.16),
    ("SpineRush", "中轴 · 穿越门架", "sun", 5, 27, 5.6, (12, -40, 8), (3, 65, 12), (4, 119, 6), (2, 222, 10), -0.08),
    ("StudyLawn", "图书馆前 · 学习草地", "sun", 4, 40, 4.0, (45, 484, 17), (3, 515, 9), (-33, 502, 12), (3, 528, 16), 0.08),
    ("LibraryOrbit", "图书馆 · 环弧立面", "sun", 4, 32, 4.5, (55, 505, 25), (3, 530, 20), (-39, 540, 25), (3, 530, 17), 0.18),
    ("BrickPass", "教学区 · 红砖掠过", "sun", 4, 34, 3.5, (-18, 128, 8), (-52, 145, 10), (-18, 180, 8), (-55, 170, 10), -0.10),
    ("RillLow", "浅渠 · 水岸低飞", "sun", 4, 28, 4.0, (-31, 225, 2.8), (-14, 241, 3), (31, 261, 4.5), (4, 275, 8), 0.08),
    ("ForumSpiral", "问鼎广场 · 盘旋上升", "after", 4, 42, 5.6, (75, 270, 12), (3, 320, 9), (10, 250, 28), (3, 320, 9), -0.22),
    ("EastHall", "东区 · 楼梯与楼牌", "sun", 4, 32, 4.0, (322, 342, 5), (299, 365, 13), (282, 383, 7), (299, 365, 16), 0.12),
    ("EastOrbit", "九至十二教 · 组团环绕", "sun", 5, 50, 4.5, (347, 330, 32), (299, 365, 13), (250, 391, 24), (299, 365, 14), 0.25),
    ("CorridorTrees", "生活区 · 林荫长廊", "sun", 4, 30, 3.5, (-85, 790, 6.5), (-45, 775, 6), (-10, 790, 6.5), (-40, 775, 6), -0.09),
    ("ResidenceOrbit", "宿舍区 · 树列回旋", "sun", 4, 45, 4.8, (-60, 850, 24), (-30, 820, 8), (15, 850, 22), (-25, 820, 8), 0.18),
    ("StudentLife", "文一苑 · 课间人群", "sun", 4, 29, 4.0, (-110, 622, 4), (-74, 641, 10), (22, 640, 6), (-21, 680, 12), -0.12),
    ("CampusWide", "校园 · 横向展开", "sun", 5, 24, 6.3, (203, 525, 30), (0, 330, 7), (-195, 528, 28), (-110, 440, 9), 0.16),
    ("GymDive", "体育馆 · 屋檐下冲", "sun", 4, 25, 5.6, (-150, 560, 25), (-220, 530, 12), (-335, 545, 10), (-285, 530, 14), -0.11),
    ("TrackOrbit", "田径场 · 环场飞行", "sun", 6, 35, 5.6, (-230, 650, 20), (-295, 742, 4), (-350, 808, 19), (-245, 747, 5), 0.23),
    ("RunwayLow", "跑道 · 颗粒掠影", "sun", 3, 27, 3.2, (-330, 700, 7), (-305, 747, 2), (-260, 770, 3.8), (-230, 748, 3), -0.08),
    ("LakeSweep", "月雅湖 · 水面横移", "dusk", 5, 35, 4.5, (160, 79, 34), (29, 14, 10), (78, 43, 4), (16, 12, 9), 0.20),
    ("LakeRise", "湖面 · 拉升回望", "dusk", 4, 45, 5.6, (71, 36, 4), (25, 8, 9), (154, 69, 46), (31, 5, 12), -0.16),
    ("BlueLine", "蓝调 · 校园天际线", "blue", 4, 38, 4.5, (120, 40, 18), (3, 4, 13), (30, 296, 22), (3, 320, 11), 0.12),
    ("NightRun", "夜色 · 追光穿行", "night", 4, 26, 4.0, (-22, -59, 4), (3, 11, 11), (20, 282, 6), (3, 320, 11), -0.10),
    ("FinalRise", "杭电 · 向光而行", "dawn", 6, 32, 5.6, (19, 276, 7), (3, 320, 11), (-10, -38, 46), (3, 13, 11), 0.06),
]

TOTAL = sum(row[3] * BEAT for row in SHOTS)
LAST = FIRST + TOTAL - 1
assert TOTAL == 24 * 24 * 4 and len(SHOTS) == 22


def edit():
    first = FIRST
    for name, title, weather, beats, lens, fstop, p, u, q, v, roll in SHOTS:
        last = first + beats * BEAT - 1
        yield dict(
            name="D" + name,
            section=title,
            weather=weather,
            first=first,
            last=last,
            lens=lens,
            fstop=fstop,
            entry=p,
            start_target=u,
            exit=q,
            end_target=v,
            roll=roll,
        )
        first = last + 1


def samples():
    for shot in edit():
        yield shot["first"]
        yield (shot["first"] + shot["last"]) // 2
        yield shot["last"]


if __name__ == "__main__":
    import json
    import sys

    print(json.dumps(dict(fps=FPS, frame_start=FIRST, frame_end=LAST, edit=list(edit())), ensure_ascii=False, indent=2))
