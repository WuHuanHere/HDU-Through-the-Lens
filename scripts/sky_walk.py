"""Sight lines in the existing 72 master. Every station is an actual camera.

The named variants stand on precisely the same spot and share their bearing.
Time is the scene frame, not an inferred date or a source photograph timestamp.
No images or pose information from the previous render are used here.
"""

from campus_edit import LAUNCH, edit
from pano_views import VIEWS, WEATHER

# Each variant is the same physical camera, plus the clock and light controls.
STILL = 215
PHASES = {**WEATHER, "passage": "晴天", "dapple": "晴天", "dusk": "黄昏"}

# The web renderer can light a still at 215 in RAM. For a native, unmodified
# editor the same profile is already keyed on a swatch or on the passage shot.
PREVIEWS = {
    name: i
    for i, name in enumerate(
        ("dawn", "sun", "cloud", "rain", "after", "dusk", "blue", "night"), start=1001
    )
}
for shot in edit():
    if shot["weather"] in ("passage", "dapple"):
        PREVIEWS[shot["weather"]] = (shot["first"] + shot["last"]) // 2

CHAPTERS = {
    "WinterAvenue": [
        ("Spring", "春", "seasons", 57178),
        ("Summer", "夏", "seasons", 57220),
        ("Autumn", "秋", "seasons", 57274),
        ("Winter", "冬", "seasons", 57338),
    ],
    "WinterLibrary": [
        ("Sun", "晴天", "sun", STILL),
        ("Snow", "冬雪", "seasons", 57338),
    ],
    "TakeYourMarks": [
        ("Set", "预备", "sun", 57685),
        ("Push", "蹬地", "sun", LAUNCH),
        ("Drive", "离架", "sun", 57697),
        ("Go", "加速", "sun", 57708),
    ],
    "Ripples": [
        ("Dusk", "黄昏", "dusk", STILL),
        ("Blue", "蓝调", "blue", STILL),
        ("Night", "夜晚", "night", STILL),
    ],
}
PREFERRED = {
    "WinterAvenue": "Winter",
    "WinterLibrary": "Snow",
    "TakeYourMarks": "Set",
    "Ripples": "Blue",
}

# Keep the tour of the six classroom buildings and both parts of the living area.
# The old OneHall lens was inside an unlit passage. Visit the courtyard in
# daylight and return to the same passage when its installed lamps are lit.
REPLACE = {
    "OneHall": (
        "OneShade",
        "信仁楼",
        "sun",
        "教学区",
        "从一教内院的树下看楼梯与架空空间，转身看向道路一侧。",
    ),
    "RoadHead": (
        "EastGate",
        "东教学区",
        "passage",
        "教学区",
        "穿楼连廊与水渠。沿外墙看红砖和窗带，再转身找树列之间的道路。",
    ),
    "Vines": (
        "VineGate",
        "藤廊",
        "dapple",
        "生活区",
        "从长廊端部看藤架、长椅与斑驳的路面，两侧另有一列乔木。",
    ),
    "Tower": (
        "Ripples",
        "月雅湖暮色",
        "blue",
        "晨昏",
        "和主封面共用一个视点。朝着门塔切换黄昏、蓝调和夜晚，对照湖面反光与窗灯。",
    ),
}
INSERT = {
    "OneHall": [
        (
            "OneHall",
            "一教门厅",
            "blue",
            "教学区",
            "回到一教两端相通的门厅。天色转蓝，原有的顶灯亮起。门扇的开合程度与内墙细部为推断。",
        ),
    ],
    "Forum": [
        (
            "StudySeat",
            "林下自习",
            "sun",
            "中轴以西",
            "在书桌一角停下来。树荫下的座位、书本和人物由照片与场景设计共同补足。",
        ),
    ],
    "Library": [
        (
            "WinterLibrary",
            "图书馆上空",
            "seasons",
            "中轴以西",
            "从东南上空看图书馆，再回头看向南门。可以保持朝向切换晴天与冬雪。",
        ),
    ],
    "WestPress": [
        (
            "TakeYourMarks",
            "起跑线",
            "sun",
            "中轴以西",
            "贴近跑道，从预备到加速逐个切换。这个低位镜头约在地面上方半米。",
        ),
        (
            "WinterAvenue",
            "学林街四季",
            "seasons",
            "生活区",
            "停在行道树之间，切换同一位置的春夏秋冬。向下看路缘积雪，抬头看枝叶。",
        ),
    ],
}


def catalogue():
    stations = []
    for v in VIEWS:
        key = v[0]
        for camera, name, phase, area, note in (
            REPLACE.get(key, v),
            *INSERT.get(key, []),
        ):
            if camera in CHAPTERS:
                variants = [
                    {
                        "plate": camera + "-" + identifier,
                        "label": caption,
                        "light": light,
                        "frame": frame,
                    }
                    for identifier, caption, light, frame in CHAPTERS[camera]
                ]
                default = next(
                    i
                    for i, variant in enumerate(variants)
                    if variant["plate"] == camera + "-" + PREFERRED[camera]
                )
                assert variants[default]["light"] == phase
            else:
                variants = [
                    {
                        "plate": camera,
                        "label": PHASES[phase],
                        "light": phase,
                        "frame": STILL,
                    }
                ]
                default = 0
            for moment in variants:
                moment["native"] = (
                    PREVIEWS[moment["light"]]
                    if moment["frame"] == STILL
                    else moment["frame"]
                )
            stations.append(
                {
                    "key": camera,
                    "label": name,
                    "area": area,
                    "note": note,
                    "variants": variants,
                    "default": default,
                }
            )
    return stations


STATIONS = catalogue()
PLATES = {
    row["plate"]: {**row, "camera": station["key"]}
    for station in STATIONS
    for row in station["variants"]
}
assert len({s["key"] for s in STATIONS}) == len(STATIONS) == 27
assert sum(len(s["variants"]) for s in STATIONS) == len(PLATES) == 36
assert LAUNCH == 57693
