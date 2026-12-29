"""Allocation for the residence modelling pass. Derived metadata only, no OSM edits."""

EAST = {"宿舍" + str(i) for i in range(27, 32)}
TOWER = "w512991374"
FLOORS, FLOOR = 18, 3.25
STAIR_RISE, EAVE_RISE = 3.45, 1.88


def housing(f):
    if f.xy[0] > 1000:
        return "graduate"
    if f.name in ("A1", "A2"):
        return "new"
    if f.uid == TOWER:
        return "tower"
    if f.name in EAST:
        return "east"
    return "court"


def annotate(f, t):
    kind = housing(f)
    if kind == "tower":
        t.update(
            storeys=FLOORS,
            height_m=round(FLOORS * FLOOR, 2),
            height_basis="18 x assumed 3.25 m. 2017 second-hand report and 2025 image test. Conflicts with 21 OSM levels.",
            reference="library25 + Sohu n502317300 + 192645082",
            status="浅色平顶，层数冲突待核，两侧机房和背面推断",
        )
    elif kind == "court":
        seen = f.name in ("宿舍4南", "宿舍3", "宿舍2")
        t.update(
            reference="library25" if seen else "inferred by analogy to library25",
            status="可见坡檐、浅色墙，背侧、开间与设备推断"
            if seen
            else "分组推断，外墙、楼梯和屋面待逐栋核实",
        )
    elif kind == "east":
        t.update(reference="library25 east returns", status="东排浅色平顶，前后格栅及黄墙位置推断")
    elif kind == "graduate":
        t.update(status="独立片区，浅灰外墙与窗格为占位推断")
