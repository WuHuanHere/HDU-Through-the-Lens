"""76 campus index. Keys refer to saved cameras, never new map coordinates.

The fixed cameras span the south gate, the east and west teaching wings, the
reading garden, sports and both residential sites. Keep all old URL fragments.
Only StepsWalk uses the separately tested entry point in front of the steps.
"""

SECTIONS = {
    "南门与月雅湖": "ArrivalWalk Gateway Truss Cover Lake Tower LakeCover HillPath LanTing",
    "校园中轴": "GardenBank RillReturn Square Bronze Crossings FromNorth",
    "一至四教": "OnePool OneShade Windows UnderSouth XinyiHall ThirdSouth ThirdWest Xinzhi FourthHigh",
    "六至八教": "SixEast CrescentWest Through RoundEnd Xinyuan XinyuanRear",
    "东教学区": "EastGate EastGateBack EastSchool EastNine EastTen EastBack EastNumber EastLine",
    "图书馆与读书园": (
        "StudySeat GardenReaders Library WinterLibrary StepsWalk QuietDoor LibraryType "
        "StudySouth ShallowArc BronzeHand GlassEye EyeReturn UnderPorch BetweenClasses NorthNotch"
    ),
    "学生活动与服务": "Youth WestPortal Postal ClinicBoard",
    "运动场馆": "Gym ArenaStairs Swim TrackBend WestPress Field EastPost RainHall",
    "文一苑": "Residence BlueLane Wing4 Tower32 CanteenBack Meihua WenyiOne",
    "藤廊": "VineGate VineInside VineSouth VineEast VineNorthEast VinePlatform VineScript VineRows",
    "东侧研究生区": "GReverse GStreet GCluster",
}
GROUPS = {k: name for name, members in SECTIONS.items() for k in members.split()}
ADDITIONS = {
    "LakeCover": "月雅湖 · 高处看门塔",
    "HillPath": "逸凡坡 · 山径",
    "LanTing": "逸凡坡 · 兰亭",
    "RillReturn": "中轴花园 · 回望",
    "Crossings": "问鼎广场 · 俯看水岸",
    "OnePool": "信仁楼 · 临水",
    "OneShade": "信仁楼 · 树下",
    "XinyiHall": "信义楼 · 东门",
    "ThirdWest": "信礼楼 · 西侧",
    "FourthHigh": "信智楼 · 屋顶与内院",
    "CrescentWest": "信诚楼 · 弧墙",
    "Through": "信博楼 · 桥下",
    "RoundEnd": "信博楼 · 弧形端部",
    "Xinyuan": "信远楼 · 南面",
    "XinyuanRear": "信远楼 · 背面",
    "EastGateBack": "东教学区 · 回望连廊",
    "EastSchool": "东教学区 · 俯看水渠",
    "EastTen": "笃学楼 · 十教",
    "EastNumber": "守正楼 · 十二教",
    "NorthNotch": "图书馆 · 背面",
    "Youth": "学生活动中心",
    "WestPortal": "学生活动中心 · 西门廊",
    "Postal": "信达楼 · 东侧",
    "ArenaStairs": "体育馆 · 台阶",
    "WestPress": "西田径场 · 看台",
    "EastPost": "东田径场 · 球门",
    "RainHall": "风雨球场",
    "BlueLane": "文一苑 · 沿街",
    "Wing4": "文一苑 · 宿舍侧廊",
    "Tower32": "文一苑 · 高层宿舍",
    "Meihua": "文一苑 · B1",
    "WenyiOne": "文一苑 · B17",
    "GStreet": "东侧研究生区 · 道路",
    "GCluster": "东侧研究生区 · 楼群",
}


def catalogue(old):
    assert not old.keys() & ADDITIONS.keys()
    names = {**old, **ADDITIONS, "UnderSouth": "信义楼 · 南廊"}
    assert sum(len(v.split()) for v in SECTIONS.values()) == len(GROUPS)
    assert names.keys() == GROUPS.keys() and len(set(names.values())) == len(names)
    assert next(iter(GROUPS)) == "ArrivalWalk"
    return {key: names[key] for key in GROUPS}
