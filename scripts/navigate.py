"""Opt-in Blender side panel. Run with --python after opening the explore blend.
Uses only Blender and the standard library. Does not write files.
The optional JSON catalogue gives inspection cameras the same names as the book.
"""

import json
import math
import re
from pathlib import Path

import bpy
from mathutils import Vector

MODES = {
    "FLIGHT": ("风起下沙  ·  96 秒", 56001, 58304),
    "FEATURE": ("湖面的一天  ·  64 秒", 48001, 49536),
    "FILM": ("早期剪辑  ·  32 秒", 1, 768),
    "NORTH": ("东线  ·  南门至文一苑", 1101, 24653),
    "WEST": ("西线  ·  南门至田径场", 26001, 47716),
}
GROUPS = [
    (
        "四季 · 学林街与图书馆",
        [
            ("WinterAvenue", "林荫大道"),
            ("SnowWake", "路缘融雪"),
            ("SnowBranch", "林间积雪"),
            ("WinterGarden", "读书园向北"),
            ("WinterLibrary", "馆前全景"),
        ],
    ),
    (
        "逐光 · 场边与水岸",
        [
            ("SunAtTheBend", "弯道看台"),
            ("TakeYourMarks", "起跑准备"),
            ("Forward", "蹬地加速"),
            ("Afterglow", "余晖"),
            ("Ripples", "塔影"),
            ("LightAcross", "湖面"),
            ("AcrossTime", "南门远眺"),
            ("BellLight", "暮色门塔"),
            ("SouthLights", "南门中轴"),
        ],
    ),
    (
        "飞行取景与近景",
        [
            ("StudySeat", "林下自习"),
            ("GardenReaders", "馆前读书园"),
            ("VineGate", "廊下斑驳"),
            ("VineRows", "文一苑树列"),
            ("StartBlock", "跑道颗粒"),
            ("TrackBend", "弯道"),
            ("FlightCover", "航拍封面"),
        ],
    ),
    (
        "起点与地标",
        [
            ("Gateway", "南门"),
            ("Tower", "月雅湖"),
            ("Square", "问鼎广场"),
            ("Library", "图书馆"),
            ("Gym", "体育馆"),
            ("Canopy", "文一苑"),
            ("Overview", "全景"),
            ("Postgrad", "研究生区"),
        ],
    ),
    (
        "南门与月雅湖",
        [
            ("Sail", "门塔"),
            ("ArrivalWalk", "南门人视"),
            ("CoverLow", "雨后封面机位"),
            ("Threshold", "校门内侧"),
            ("Monolith", "校名石"),
            ("Nameplate", "竖排校名"),
            ("LakeCover", "塔后俯瞰"),
            ("LakeCoverLow", "垂柳湖岸"),
            ("Parked", "自行车"),
            ("Axis", "中轴"),
            ("Interval", "课间"),
        ],
    ),
    (
        "路面与绿化",
        [
            ("AsphaltChip", "沥青骨料"),
            ("AsphaltEdge", "路缘与雨篦"),
            ("RoadHead", "林荫道"),
            ("RoadLight", "路面低机位"),
            ("GroveSouth", "东区树丛"),
            ("GroveHigh", "东区绿带"),
            ("GroveBank", "池岸绿篱"),
            ("Rill", "中轴 · 曲岸"),
            ("SouthTrees", "致远广场 · 树阵"),
            ("OverPool", "中轴 · 过水桥"),
            ("Hello", "草坪 · 2024 字景"),
        ],
    ),
    (
        "广场与山径",
        [
            ("Forum", "广场东南"),
            ("Mosaic", "广场南阶"),
            ("Basin", "环池"),
            ("Bronze", "铜鼓"),
            ("AlongBridge", "短桥"),
            ("Evening", "广场暮色"),
            ("StepsNorth", "广场北桥"),
            ("Ring", "铜环底部"),
            ("Crossings", "水岸俯瞰"),
            ("Carving", "立柱刻纹"),
            ("LanTing", "兰亭"),
            ("HillPath", "山径"),
            ("Slope", "逸凡坡"),
            ("GardenSteps", "四教石阶"),
        ],
    ),
    (
        "图书馆",
        [
            ("QuietDoor", "南廊扇阶"),
            ("Chiselled", "图书馆门楣"),
            ("Oculus", "圆窗"),
            ("Librarian", "书库东廊"),
            ("NorthNotch", "北立面"),
            ("RoofDeck", "设备平台"),
            ("RoofEast", "图书馆屋顶"),
            ("LibraryType", "图书馆题字"),
        ],
    ),
    (
        "一至四教",
        [
            ("OnePool", "一教 · 临水双塔"),
            ("OneDoor", "信仁楼西门"),
            ("OneCourt", "一教 · 东院"),
            ("OneShade", "信仁楼 · 树下"),
            ("OneHall", "一教门厅"),
            ("OneBridge", "一教 · 步桥"),
            ("OneBoard", "信仁楼圆牌"),
            ("XinyiHall", "二教 · 信义楼"),
            ("UnderSouth", "二教 · 南廊"),
            ("SecondBoard", "信义楼 · 入口牌"),
            ("SecondSashes", "二教上悬窗"),
            ("SecondLights", "二教南窗带"),
            ("SecondRoof", "信义楼 · 台顶"),
            ("CellWall", "信义楼 · 花墙"),
            ("IndoorPlate", "二教题名"),
            ("BikeAisle", "二教南院"),
            ("ThirdWest", "信礼楼"),
            ("ThirdNorth", "信礼楼 · 北侧"),
            ("ThirdLobby", "三教门厅"),
            ("West", "信智楼"),
            ("LandingFour", "四教北梯"),
            ("HallType", "四教题字"),
            ("LetterLine", "四教手书"),
            ("RearWalk", "四教西廊"),
            ("SunflowerStudy", "四教花台"),
            ("DawnBloom", "花圃近景"),
        ],
    ),
    (
        "六至八教",
        [
            ("CrescentWest", "六教弧墙"),
            ("SixLane", "六教南院"),
            ("SixEast", "六教东廊"),
            ("SixDisk", "信诚楼圆牌"),
            ("NoSeven", "信博楼圆牌"),
            ("Through", "七教桥下"),
            ("BookShop", "图文工作室"),
            ("Xinyuan", "信远楼"),
            ("Depot", "八教车库"),
            ("CoachScript", "车库题字"),
            ("XinyuanCourt", "门廊与天井"),
        ],
    ),
    (
        "东区教研楼",
        [
            ("EastGallery", "守正楼外廊"),
            ("EastNumber", "守正楼题名"),
            ("EastGate", "十一、十二教之间"),
            ("EastTen", "笃学楼题名"),
            ("EastNine", "力行楼外梯"),
            ("EastBack", "求新楼北面"),
            ("EastEnd", "力行楼题名"),
            ("EastEleven", "求新楼题名"),
        ],
    ),
    (
        "运动场馆",
        [
            ("Field", "田径场"),
            ("WestPress", "西看台"),
            ("WestPost", "西北场球门"),
            ("EastPost", "东田径场"),
            ("RainHall", "风雨球场"),
            ("ArenaType", "体育馆校名"),
            ("Swim", "游泳馆"),
            ("SwimInside", "池边"),
        ],
    ),
    (
        "学生活动与服务",
        [
            ("Youth", "学生活动中心"),
            ("Parade", "五四广场"),
            ("GrassStand", "草阶回望"),
            ("WestPortal", "学活西门廊"),
            ("FanSteps", "学活正门"),
            ("Postal", "信达楼东"),
            ("Hospital", "校医院"),
            ("MailReturn", "收发大厅回望"),
            ("PostType", "信达楼牌匾"),
        ],
    ),
    (
        "文一苑与研究生区",
        [
            ("Vines", "藤廊"),
            ("House4", "宿舍 4 南"),
            ("Rank2", "宿舍 2"),
            ("FlatEast", "东排宿舍"),
            ("Tower32", "宿舍 32"),
            ("Wenyi32", "高层阳台"),
            ("HighStair", "西侧楼梯"),
            ("Meihua", "文一苑 B1"),
            ("WenyiOne", "文一苑 B17"),
            ("Portico", "东门廊"),
            ("Balcony", "阳台"),
            ("NorthStreet", "南排侧面"),
            ("Drying", "窗台"),
            ("Overtile", "坡瓦与排架"),
            ("HighReturn", "高层阳台"),
            ("Wing4", "侧廊"),
            ("BlueLane", "生活区街道"),
            ("GCluster", "研究生公寓"),
            ("GStreet", "独立生活区"),
            ("Towers", "A1 / A2"),
        ],
    ),
    (
        "校外街道与远景",
        [
            ("SeatLane", "金沙东路"),
            ("Jinsha", "金沙东路"),
            ("MorningCycle", "花坛与单车"),
            ("LeafStreet", "学林街"),
            ("SlowLane", "慢行道"),
            ("Autumn", "学林秋色"),
            ("Crosswalk", "过街"),
            ("Shopside", "店前廊道"),
            ("UrbanNorth", "北向天际线"),
            ("HorizonWest", "校园以西"),
            ("HorizonSouth", "校园以南"),
            ("UrbanEast", "校园以东"),
            ("Broadcast", "向西北看"),
            ("EastQuarter", "东区远眺"),
            ("District", "大区鸟瞰"),
        ],
    ),
]
VIEWS = [view for _, items in GROUPS for view in items]
# The fixed snow studies on Xuelin Street remain usable, away from the 76 flight.
AXIS_VIEWS = (
    "四季 · 校内中轴与图书馆",
    [
        ("XinyiHall", "信义楼 · 东门"),
        ("Square", "问鼎广场"),
        ("Bronze", "三省问天 · 铜环"),
        ("GardenReaders", "馆前读书园"),
        ("WinterGarden", "读书园向北"),
        ("WinterLibrary", "图书馆全景"),
    ],
)
STREET_VIEWS = (
    "学林街 · 沿街雪景",
    [(k, title) for k, title in GROUPS[0][1] if k in {"WinterAvenue", "SnowWake", "SnowBranch"}],
)
# Stations sampled directly from the saved 65 walk. Older paths are different.
EAST_STOPS = [
    ("湖畔", 2144),
    ("一教旁", 5274),
    ("三教旁", 7360),
    ("广场东", 8403),
    ("图书馆前", 11533),
    ("图书馆后", 14663),
    ("信达楼", 16749),
    ("学活旁", 18836),
    ("餐厅旁", 20922),
    ("文一苑", 24052),
]
SKIES = ["清晨", "晴天", "阴天", "雨天", "雨后", "黄昏", "蓝调", "夜间"]
YEAR_STOPS = [("新绿", 25), ("盛夏", 67), ("秋色", 121), ("冬雪", 185)]
AXIS_STOPS = (
    ("春花 · 教学区", 8),
    ("夏 · 铜环", 60),
    ("穿过三省问天", 84),
    ("秋 · 读书园", 127),
    ("初雪 · 林梢", 161),
    ("冬 · 图书馆", 185),
)
# D17 begins on beat 133. The starter leaves on beat 142, 9 x 12 frames later.
RACE_STOPS = [("预备", 100), ("蹬地", 108), ("加速", 123), ("越肩", 142)]

# Independent ground-level studies, separate from the registered photo views.
# No image names, geotags or dependencies on the photographer's files.
PERGOLA = (
    "藤廊 · 现场参考（估计机位）",
    [
        ("VineNorthEast", "东北 · 林荫路"),
        ("VineEast", "东侧 · 台阶与弯廊"),
        ("VineInside", "廊下 · 白柱与石凳"),
        ("VinePlatform", "平台 · 桌席与高树"),
        ("VineSouth", "南望西北 · 木步道"),
        ("VineScript", "题刻 · 藤廊寄梦"),
    ],
)
SOUTH_HALL = (
    "图书馆 · 南廊与东南林地（创作机位）",
    [
        ("StudySouth", "书库 · 南望"),
        ("ShallowArc", "扇阶 · 双跑"),
        ("BronzeHand", "题字 · 金属折边"),
        ("GlassEye", "圆窗 · 分格与栏杆"),
        ("EyeReturn", "斜看 · 收口与楔石"),
        ("UnderPorch", "廊下 · 立柱和入口"),
        ("BetweenClasses", "课间 · 等候与交谈"),
        ("EastLine", "东南 · 教学楼与树冠"),
    ],
)


def reference_groups():
    # Static text only. Do not import the generator or look for private images.
    # A pasted Text Editor script may have no backing file.
    source = globals().get("__file__")
    if source:
        path = Path(source).resolve().parent.parent / "data/metadata/calibrated-views.json"
        try:
            listing = json.loads(path.read_text(encoding="utf-8"))
            return [("配准 · " + name, list(items.items())) for name, items in listing.items()]
        except (OSError, ValueError, AttributeError, TypeError):
            pass
    # Still allow typing an ID in a standalone scene without the caption file.
    keys = sorted(
        o.name for o in bpy.context.scene.objects
        if o.type == "CAMERA" and "photo_size" in o and not (o.get("wenyi_view") or o.get("library_view"))
    )
    return [("配准机位", [(key, key) for key in keys])] if keys else []


def search_views(scene, term, references):
    shown = set()
    groups = GROUPS
    studies = [PERGOLA] if scene.get("wenyi_bays") else []
    if scene.get("edition", 0) >= 74:
        studies.append(SOUTH_HALL)
    if scene.get("edition") == 76:
        groups = [AXIS_VIEWS, *GROUPS[1:]]
        studies.append(STREET_VIEWS)
    for n, (group, items) in enumerate(groups + studies + references):
        matches = []
        for key, title in items:
            if term and (key in shown or term not in (group + " " + key + " " + title).casefold()):
                continue
            if key in scene.objects:
                matches.append((key, title))
                shown.add(key)
        if matches:
            yield n, group, matches


REFERENCES = []


def viewpoints(ctx):
    if ctx.screen:
        for a in ctx.screen.areas:
            if a.type == "VIEW_3D":
                yield a.spaces.active


def set_view(ctx, cam):
    for space in viewpoints(ctx):
        view_from_camera(space, cam)


def view_from_camera(space, cam):
    frame_view(
        space,
        cam.matrix_world.translation,
        cam.matrix_world.to_quaternion(),
        cam.data.lens * 2,
    )


def frame_view(space, origin, quat, lens):
    v = space.region_3d
    v.view_perspective = "PERSP"
    v.view_rotation = quat
    v.view_distance = 0.45
    v.view_location = origin + quat @ Vector((0, 0, -0.45))
    space.lens = lens
    space.clip_start = 0.06
    space.clip_end = 6500


# Cross from the offline spherical viewer into the matching free viewport.
# Parse only a camera ID, a native frame and three angles. Never use eval,
# the OS clipboard, file paths or coordinates supplied by the web page.
NATIVE_TIMES = {
    1001,
    1002,
    1005,
    1006,
    1007,
    1008,
    56768,
    57178,
    57220,
    57274,
    57338,
    57464,
    57685,
    57693,
    57697,
    57708,
}


def visit(scene, code):
    if scene.get("edition") != 72 or len(code) > 96:
        return None
    match = re.fullmatch(
        r"HDU72 ([A-Za-z0-9]{1,32}) ([0-9]{4,5}) ([0-9]{1,3}(?:\.[0-9]{1,4})?) "
        r"(-?[0-9]{1,2}(?:\.[0-9]{1,4})?) ([0-9]{1,3}(?:\.[0-9]{1,4})?)",
        code.strip(),
    )
    if not match:
        return None
    name, native, bearing, pitch, field = match.groups()
    frame = int(native)
    yaw, tilt, fov = map(float, (bearing, pitch, field))
    if not (0 <= yaw < 360 and -89.5 <= tilt <= 89.5 and 33 <= fov <= 114):
        return None
    if frame not in NATIVE_TIMES or not any(name == key for key, _ in VIEWS):
        return None
    cam = scene.objects.get(name)
    if not cam or cam.type != "CAMERA":
        return None
    a, b = map(math.radians, (yaw, tilt))
    forward = Vector(
        (math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))
    )
    # Free perspective uses 36 mm on the longer dimension, with a 2x zoom factor.
    return (
        cam,
        frame,
        forward.to_track_quat("-Z", "Y"),
        36 / math.tan(math.radians(fov) / 2),
    )


class HDU_OT_visit(bpy.types.Operator):
    bl_idname = "hdu.visit"
    bl_label = "回到全景位置"
    bl_description = (
        "在自由视口还原全景位置、朝向和视角。仅在选择同步时跳到已有的天气、季节或动作帧"
    )
    code: bpy.props.StringProperty(options={"SKIP_SAVE"})
    sync_time: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})

    def execute(self, ctx):
        match = visit(ctx.scene, self.code)
        if not match:
            self.report({"WARNING"}, "请使用与校园版本对应的完整全景视角")
            return {"CANCELLED"}
        cam, frame, quat, lens = match
        if self.sync_time:
            ctx.scene.use_preview_range = False
            ctx.scene.frame_set(frame)
        for space in viewpoints(ctx):
            frame_view(space, cam.matrix_world.translation, quat, lens)
        return {"FINISHED"}


def free_view(scene, code):
    """Read only six bounded numbers in the local Xiasha frame, by user paste."""
    edition = scene.get("edition")
    if (
        edition not in (73, 74, 76)
        or scene.get("revision") != f"xiasha{edition}-explore"
        or len(code) > 88
    ):
        return None
    pattern = f"HDU{edition}" + r"(?: -?[0-9]{1,4}(?:\.[0-9]{1,4})?){6}"
    if not re.fullmatch(pattern, code.strip()):
        return None
    x, y, z, bearing, tilt, field = map(float, code.split()[1:])
    if not (
        -480 <= x < 2260 and -120 <= y < 1004 and 0.68 <= z <= 350
        and 0 <= bearing < 360 and -84 <= tilt <= 84 and 31 <= field <= 175
    ):
        return None
    yaw, pitch = map(math.radians, (bearing, tilt))
    fwd = Vector((
        math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)
    ))
    return Vector((x, y, z)), fwd.to_track_quat("-Z", "Y"), 36 / math.tan(math.radians(field)/2)


class HDU_OT_roam(bpy.types.Operator):
    bl_idname = "hdu.roam"
    bl_label = "恢复三维漫游视角"
    bl_description = "沿用网页的观察位置、朝向与长边视野。保持当前相机、帧和天气"
    code: bpy.props.StringProperty(options={"SKIP_SAVE"})

    def execute(self, ctx):
        view = free_view(ctx.scene, self.code)
        if not view:
            self.report({"WARNING"}, "请在对应的漫游版粘贴完整视角")
            return {"CANCELLED"}
        for space in viewpoints(ctx):
            frame_view(space, *view)
        return {"FINISHED"}


class HDU_OT_bookmark(bpy.types.Operator):
    bl_idname = "hdu.bookmark"
    bl_label = "选择校园视角"
    bl_description = "只改变视口。按 Shift 加波浪键进入行走导航，或用 F3 搜索 Walk Navigation"
    view: bpy.props.StringProperty()

    @classmethod
    def description(cls, ctx, props):
        obj = ctx.scene.objects.get(props.view) if props.view else None
        if obj is not None and obj.get("wenyi_view"):
            return props.view + " · 由现场照片推断的自由观察位置，保持原有帧、天气和摄影机"
        if obj is not None and "photo_size" in obj:
            return (props.view + " · 从对照相机的位置和朝向开始自由观察。"
                    "画幅和移轴以报告为准，时间线与渲染相机保持不变")
        return props.view + " · " + cls.bl_description

    def execute(self, ctx):
        cam = ctx.scene.objects.get(self.view)
        if not cam or cam.type != "CAMERA":
            self.report({"ERROR"}, "找不到视角")
            return {"CANCELLED"}
        set_view(ctx, cam)
        return {"FINISHED"}


class HDU_OT_take(bpy.types.Operator):
    bl_idname = "hdu.take"
    bl_label = "切换播放范围"
    bl_description = "设置预览范围和相机，空格播放。离开时可切回剪辑"
    mode: bpy.props.StringProperty()

    def execute(self, ctx):
        s = ctx.scene
        if self.mode == "FLIGHT" and not s.get("flight_start"):
            self.report({"WARNING"}, "请打开含飞行剪辑的场景")
            return {"CANCELLED"}
        if self.mode == "FEATURE" and not s.get("feature_start"):
            self.report({"WARNING"}, "请打开含主片的场景")
            return {"CANCELLED"}
        _, first, last = MODES[self.mode]
        if self.mode == "FLIGHT":
            first, last = s["flight_start"], s["flight_end"]
        if self.mode == "WEST" and "west_end" not in s:
            self.report({"WARNING"}, "请打开 explore 版本")
            return {"CANCELLED"}
        focus_range(ctx, first, last)
        return {"FINISHED"}


def focus_range(ctx, first, last, frame=None):
    s = ctx.scene
    s.use_preview_range = True
    s.frame_preview_start = 1
    s.frame_preview_end = last
    s.frame_preview_start = first
    s.frame_set(first if frame is None else frame)
    for space in viewpoints(ctx):
        space.region_3d.view_perspective = "CAMERA"


def frame_location(scene, code):
    """Accept only existing scene frames with their own live camera marker."""
    if scene.get("edition", 0) < 72 or not re.fullmatch(r"[1-9][0-9]{3,4}", code):
        return None
    frame = int(code)
    for mode, key, name in (
        ("NORTH", "walk", "Long walk"),
        ("WEST", "west", "West walk"),
        ("FLIGHT", "flight", None),
    ):
        _, a, b = MODES[mode]
        if not a <= frame <= b:
            continue
        if (scene.get(key + "_start"), scene.get(key + "_end")) != (a, b):
            return None
        marks = [m for m in scene.timeline_markers if m.camera and m.frame <= frame]
        if not marks:
            return None
        marker = max(marks, key=lambda m: m.frame)
        cam = marker.camera
        if name:
            if marker.frame != a or cam.name != name:
                return None
        elif not (
            cam.get("flight") and marker.frame == cam.get("cut_in")
            and marker.frame <= frame <= cam.get("cut_out", 0)
        ):
            return None
        return mode, a, b, frame, cam
    return None


class HDU_OT_at_frame(bpy.types.Operator):
    bl_idname = "hdu.at_frame"
    bl_label = "回到校园中的这一帧"
    bl_description = "按逐镜报告的帧号定位，恢复对应路线的播放范围。自由观察可从该位置转身"
    frame: bpy.props.IntProperty(options={"SKIP_SAVE"})
    free_view: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE"})

    def execute(self, ctx):
        location = frame_location(ctx.scene, str(self.frame))
        if not location:
            self.report({"WARNING"}, "请核对工程版本、帧号与相机标记")
            return {"CANCELLED"}
        _, start, end, frame, cam = location
        focus_range(ctx, start, end, frame)
        if self.free_view:
            set_view(ctx, cam)
        return {"FINISHED"}


class HDU_OT_shot(bpy.types.Operator):
    bl_idname = "hdu.shot"
    bl_label = "循环预览一镜"
    bl_description = "从该镜第一帧起预览，按空格播放。点主片恢复完整范围"
    camera: bpy.props.StringProperty()

    def execute(self, ctx):
        s = ctx.scene
        cam = s.objects.get(self.camera)
        if not cam or cam.type != "CAMERA" or not cam.get("section"):
            return {"CANCELLED"}
        a, b = cam["cut_in"], cam["cut_out"]
        if not any(m.frame == a and m.camera == cam for m in s.timeline_markers):
            self.report({"WARNING"}, "镜头标记已调整，请在时间轴定位")
            return {"CANCELLED"}
        focus_range(ctx, a, b)
        return {"FINISHED"}


class HDU_OT_walk(bpy.types.Operator):
    bl_idname = "hdu.walk"
    bl_label = "自由行走"
    bl_description = "从当前视点离开相机并进入 Blender 行走导航，不修改摄像机关键帧。WASD 移动，Tab 切换重力，Esc 取消"

    def invoke(self, ctx, event):
        if not ctx.area or ctx.area.type != "VIEW_3D":
            return {"CANCELLED"}
        space = ctx.space_data
        if space.region_3d.view_perspective == "CAMERA":
            obj = space.camera or ctx.scene.camera
            if not obj or obj.type != "CAMERA":
                return {"CANCELLED"}
            view_from_camera(space, obj)
        win_region = next(reg for reg in ctx.area.regions if reg.type == "WINDOW")
        with ctx.temp_override(region=win_region):
            result = bpy.ops.view3d.walk("INVOKE_DEFAULT")
        return {"FINISHED"} if "RUNNING_MODAL" in result else result


class HDU_OT_time(bpy.types.Operator):
    bl_idname = "hdu.time"
    bl_label = "切换环境"
    bl_description = "跳到原生气象关键帧。渲染预览中可见，漫游播放时恢复自身光照"
    frame: bpy.props.IntProperty()

    @classmethod
    def description(cls, ctx, props):
        if ctx.scene.get("flight_start", 10**9) <= props.frame <= ctx.scene.get("flight_end", 0):
            f = props.frame - ctx.scene["flight_start"]
            fps = ctx.scene.render.fps
            return (f"场景第 {props.frame} 帧 · 剪辑第 {f + 1} 帧 · {f / fps:.3f} 秒\n"
                    "保留当前自由视角，或回到相机查看这一帧")
        return cls.bl_description

    def execute(self, ctx):
        s = ctx.scene
        s.use_preview_range = False
        s.frame_set(self.frame)
        return {"FINISHED"}


class HDU_OT_seek(bpy.types.Operator):
    bl_idname = "hdu.seek"
    bl_label = "从地标处继续漫游"
    frame: bpy.props.IntProperty()

    def execute(self, ctx):
        mode = "WEST" if self.frame >= MODES["WEST"][1] else "NORTH"
        _, a, b = MODES[mode]
        if not a <= self.frame <= b or (mode == "WEST" and "west_end" not in ctx.scene):
            return {"CANCELLED"}
        bpy.ops.hdu.take(mode=mode)
        ctx.scene.frame_set(self.frame)
        return {"FINISHED"}


class HDU_OT_canopy(bpy.types.Operator):
    bl_idname = "hdu.canopy"
    bl_label = "树木视口精度"
    bl_description = "仅调整树木灌木在实体视口中的显示，保持最终渲染几何"
    bl_options = {"UNDO"}
    light: bpy.props.BoolProperty(default=True)

    def execute(self, ctx):
        hits = 0
        for c in ctx.scene.collection.children:
            if not c.name.startswith(("52 ·", "53 ·", "54 ·")):
                continue
            for ob in c.objects:
                ob.display_type = "BOUNDS" if self.light else "TEXTURED"
                hits += 1
        self.report({"INFO"}, f"已切换 {hits} 个植被实例")
        return {"FINISHED"}


class HDU_OT_season(bpy.types.Operator):
    bl_idname = "hdu.season"
    bl_label = "树冠叶色"
    bl_options = {"UNDO"}
    autumn: bpy.props.BoolProperty(default=True)

    def execute(self, ctx):
        for m in bpy.data.materials:
            if not m.node_tree:
                continue
            n = m.node_tree.nodes.get("Autumn")
            if n:
                n.outputs[0].default_value = float(self.autumn)
                m.diffuse_color = m["fall_rgb" if self.autumn else "summer_rgb"]
        ctx.scene["autumn"] = self.autumn
        return {"FINISHED"}


def select_beds(scene, bloom):
    """Global state only. These switches do not follow cameras or the timeline."""
    for key in ("default", "bloom"):
        col = scene.collection.children[scene["planting_" + key]]
        col.hide_render = col.hide_viewport = (key == "bloom") != bloom
    scene["sunflowers"] = bloom


class HDU_OT_flowering(bpy.types.Operator):
    bl_idname = "hdu.flowering"
    bl_label = "四教花台"
    bl_description = "统一切换整个场景中的种植布置，与摄影机无关"
    bl_options = {"UNDO"}
    blooming: bpy.props.BoolProperty(default=True)

    def execute(self, ctx):
        select_beds(ctx.scene, self.blooming)
        return {"FINISHED"}


# Preferences stay under user control. Changes affect only the in-memory
# scene. The final denoiser, sampling and resolution are left alone.
_PREVIEWS = {}
_PREVIEW_KEYS = (
    "device",
    "use_preview_denoising",
    "preview_denoiser",
    "preview_denoising_upscale_quality",
)


class HDU_OT_view_quality(bpy.types.Operator):
    bl_idname = "hdu.view_quality"
    bl_label = "切换 Cycles 视口预览"
    bl_description = "使用 Blender 自带的 DLSS 光线重建，限渲染视口。再按一次恢复原设置。需在偏好设置中启用兼容的 NVIDIA GPU"

    def execute(self, ctx):
        s = ctx.scene
        c = s.cycles
        if s.session_uid in _PREVIEWS:
            for key, val in _PREVIEWS.pop(s.session_uid).items():
                setattr(c, key, val)
            return {"FINISHED"}
        prefs = ctx.preferences.addons["cycles"].preferences
        supported = getattr(prefs, "has_dlss_gpu_devices", lambda: False)
        if (
            s.render.engine != "CYCLES"
            or not supported()
            or not all(hasattr(c, k) for k in _PREVIEW_KEYS)
        ):
            self.report(
                {"WARNING"}, "需使用 Cycles，在偏好设置的系统页启用支持 DLSS 的 OptiX 或 CUDA 设备"
            )
            return {"CANCELLED"}
        saved = {key: getattr(c, key) for key in _PREVIEW_KEYS}
        try:
            c.device = "GPU"
            c.use_preview_denoising = True
            c.preview_denoiser = "DLSS"
            c.preview_denoising_upscale_quality = "QUALITY"
        except (TypeError, AttributeError):
            for key, val in saved.items():
                setattr(c, key, val)
            self.report({"WARNING"}, "当前 Blender 构建无法设置 DLSS 预览")
            return {"CANCELLED"}
        _PREVIEWS[s.session_uid] = saved
        self.report({"INFO"}, "已开启 DLSS 光线重建。切到渲染视口查看，F12 仍使用 Cycles 正式设置")
        return {"FINISHED"}


class HDU_PT_navigation(bpy.types.Panel):
    bl_idname = "HDU_PT_navigation"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "HDU"
    bl_label = "漫游杭电"

    @classmethod
    def poll(cls, ctx):
        return ctx.scene and "walk_end" in ctx.scene

    def draw(self, ctx):
        layout = self.layout
        s = ctx.scene
        for key, (title, a, b) in MODES.items():
            if key == "FLIGHT" and not s.get("flight_start"):
                continue
            if key == "FLIGHT" and s.get("edition", 0) >= 70:
                title = "逐光  ·  96 秒"
            if key == "FEATURE" and not s.get("feature_start"):
                continue
            if key != "WEST" or "west_end" in s:
                layout.operator("hdu.take", text=title, icon="CAMERA_DATA").mode = key
        if s.get("feature_start"):
            header, body = layout.panel("HDU_shot_list", default_closed=True)
            header.label(text="单镜循环 · 飞行与漫游", icon="SEQUENCE")
            if body:
                for m in sorted(
                    s.timeline_markers,
                    key=lambda m: (not (m.camera and m.camera.get("flight")), m.frame),
                ):
                    cam = m.camera
                    if cam and cam.get("section"):
                        key = cam.name.split()[0]
                        active = (
                            s.use_preview_range
                            and s.frame_preview_start == cam["cut_in"]
                            and s.frame_preview_end == cam["cut_out"]
                        )
                        body.operator(
                            "hdu.shot", text=key + "   " + cam["section"], depress=active
                        ).camera = cam.name
        if "west_end" in s:
            header, body = layout.panel("HDU_stops", default_closed=True)
            header.label(text="从中途出发", icon="TRACKING")
            if body:
                if s.get("edition", 0) >= 65:
                    body.label(text="东线")
                    g = body.grid_flow(columns=2, align=True)
                    for title, frame in EAST_STOPS:
                        g.operator("hdu.seek", text=title).frame = frame
                body.label(text="西线")
                g = body.grid_flow(columns=2, align=True)
                for m in sorted(s.timeline_markers, key=lambda m: m.frame):
                    if 26001 < m.frame <= s["west_end"] and not m.camera:
                        g.operator("hdu.seek", text=m.name).frame = m.frame
        layout.separator()
        if hasattr(s.cycles, "preview_denoising_upscale_quality"):
            layout.operator(
                "hdu.view_quality",
                text="恢复视口设置" if s.session_uid in _PREVIEWS else "DLSS 视口预览",
                icon="SHADING_RENDERED",
            )
        layout.label(text="光照样板  ·  渲染预览可见")
        grid = layout.grid_flow(columns=2, align=True)
        for i, key in enumerate(SKIES):
            grid.operator("hdu.time", text=key).frame = 1001 + i
        if "year_span" in s:
            layout.label(text="四季与起跑  ·  选时刻再选自由视角")
            grid = layout.grid_flow(columns=2, align=True)
            stops = AXIS_STOPS if s.get("edition") == 76 else YEAR_STOPS
            for key, delta in stops:
                frame = s["year_span"][0] + delta
                grid.operator("hdu.time", text=key, depress=s.frame_current == frame).frame = frame
            race = s.objects.get("D17 Sprint")
            if race:
                grid = layout.grid_flow(columns=2, align=True)
                for key, delta in RACE_STOPS:
                    frame = race["cut_in"] + delta
                    grid.operator("hdu.time", text=key, depress=s.frame_current == frame).frame = frame
        row = layout.row(align=True)
        row.operator("hdu.canopy", text="树木边界框").light = True
        row.operator("hdu.canopy", text="完整植被").light = False
        if ctx.scene.get("edition", 0) >= 26:
            row = layout.row(align=True)
            row.operator("hdu.season", text="行道树 · 盛夏").autumn = False
            row.operator("hdu.season", text="深秋").autumn = True
        if "planting_bloom" in s:
            row = layout.row(align=True)
            row.operator(
                "hdu.flowering", text="四教 · 低花带", depress=not s["sunflowers"]
            ).blooming = False
            row.operator("hdu.flowering", text="向日葵", depress=bool(s["sunflowers"])).blooming = True
        layout.separator()
        layout.operator("hdu.walk", text="从此处自由行走", icon="VIEW_PERSPECTIVE")
        layout.prop(
            ctx.window_manager, "hdu_find_view", text="", icon="VIEWZOOM", placeholder="机位、帧号或网页视角"
        )
        code = ctx.window_manager.hdu_find_view.strip()
        if s.get("edition", 0) >= 72 and re.fullmatch(r"[0-9]{4,5}", code):
            loc = frame_location(s, code)
            if not loc:
                layout.label(text="未找到该帧，请核对漫游版与路线", icon="INFO")
                return
            mode, _, _, frame, cam = loc
            label = {"NORTH": "东线", "WEST": "西线", "FLIGHT": "逐光"}[mode]
            layout.label(text=f"{label} · {frame} 帧")
            if cam.get("section"):
                layout.label(text=cam["section"])
            for flag, title in ((False, "从该帧恢复相机"), (True, "在此帧自由观察")):
                op = layout.operator("hdu.at_frame", text=title)
                op.frame, op.free_view = frame, flag
            layout.label(text="按空格播放，或从此处自由行走")
            return
        if code.startswith(("HDU73 ", "HDU74 ", "HDU76 ")):
            if free_view(s, code) is None:
                layout.label(text=f"请在 {code[3:5]} 漫游版粘贴完整视角", icon="INFO")
                return
            layout.operator("hdu.roam", text="恢复三维漫游视角").code = code
            layout.label(text="保留当前帧。画幅变化时以长边为准")
            return
        if code.startswith("HDU72 "):
            match = visit(s, code)
            if not match:
                layout.label(text="请粘贴完整的第 72 版视角", icon="INFO")
                return
            cam, frame, _, _ = match
            layout.label(text="全景 · " + cam.name)
            for flag, title in ((False, "只恢复视角"), (True, f"同时跳到第 {frame} 帧")):
                op = layout.operator("hdu.visit", text=title)
                op.code, op.sync_time = code, flag
            layout.label(text="静景同步到同光照的预览帧")
            return
        term = code.casefold()
        found = False
        for n, group, matches in search_views(s, term, REFERENCES):
            found = True
            if term:
                layout.label(text=group)
                sub = layout
            else:
                head, sub = layout.panel("HDU_view_" + str(n), default_closed=n != 0)
                head.label(text=group)
            if sub:
                grid = sub.grid_flow(columns=1 if n >= len(GROUPS) else 2, align=True)
                for key, title in matches:
                    grid.operator("hdu.bookmark", text=title).view = key
        if not found:
            layout.label(text="没有匹配的视角，试试「南门」")
        layout.label(text="几何含估算，仅供场景研究")


classes = [
    HDU_OT_bookmark,
    HDU_OT_visit,
    HDU_OT_roam,
    HDU_OT_at_frame,
    HDU_OT_take,
    HDU_OT_shot,
    HDU_OT_walk,
    HDU_OT_time,
    HDU_OT_seek,
    HDU_OT_canopy,
    HDU_OT_season,
    HDU_OT_flowering,
    HDU_OT_view_quality,
    HDU_PT_navigation,
]


def register():
    REFERENCES[:] = reference_groups()
    bpy.types.WindowManager.hdu_find_view = bpy.props.StringProperty(
        name="自由视角",
        description="搜索地标、分区、相机、帧号或网页视角。全景和三维漫游的视角限对应版本",
        options={"SKIP_SAVE", "TEXTEDIT_UPDATE"},
    )
    for c in classes:
        old = getattr(bpy.types, c.__name__, None)
        if old:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(c)


def unregister():
    del bpy.types.WindowManager.hdu_find_view
    for c in reversed(classes):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
