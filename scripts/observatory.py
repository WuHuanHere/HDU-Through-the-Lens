"""Offline re-projection appendix. The local-only comparison does not embed school photographs."""

import json
from html import escape
from pathlib import Path

# Reuse the same 86 identifiers and captions as the optional viewport panel.
labels = Path(__file__).resolve().parents[1] / "data/metadata/calibrated-views.json"
names = {
    key: title
    for section in json.loads(labels.read_text(encoding="utf-8")).values()
    for key, title in section.items()
}
comments = {
    "LabsStudy": "画面右上方的十教和十二教并非主角。远处棕红方井可作相对高度检查。右端建筑部分被遮挡。",
    "StairStudy": "看守正楼外侧折梯、方洞和十教檐口。由三角交会点与 OSM 平面共同估计。测点只在原图宽度 1000 像素下比较。",
    "ParapetStudy": "近似重复的 0057 视角。高校建筑的墙厚和背面遮挡区是推断。检验点不参与相机求解，形体仍参考了同组图。",
    "SixStudy": "分开处理西北低段、中央白框和三条长翼。门口弧度、踏步与栏杆为推断。",
    "ArcadeStudy": "塔楼、屋顶与窗口节奏也参考了同组帧。圆牌能分辨外形，无法从航拍确认字形。",
    "SixRoofStudy": "南院与北院连桥按底层通行处理。连桥高度不确定。用台阶校核院内道路。",
    "SixFinStudy": "南端有六排窗和突出的白色玻璃梯间。短翼按 0064 和 0059 对读，屋顶比主体低一层。",
    "SixSideStudy": "东侧转角仅占图内很小部分。远处白色高点和第二段顶沿对应关系不确定，保留较大误差。",
    "SunflowerStudy": "17 毫米广角起算，取石墙、楼体角点对照。字形、字幅和三道窗也参考了本图，不能独立验证。季节性花木与活动道具不同。",
    "XinzhiStudy": "将 0197 的东立面相对尺度和 0070 南侧墙线比对，参考 3D-GloBFP 主体东缘。底图两个对象的平面包络分别修正，西廊可通行。",
    "PortalStudy": "西向上行的两条路线落在同一平台。阶数、上部支承与院内楼梯为推断。",
    "FinRoofStudy": "0064 按单帧解算。参考屋顶顶光井、扇列和斜板的相对位置，未将推断设备作为清册。",
    "RustStudy": "利用二教的局部重建检查四教南面。点位和高度依赖假设的南墙平面。两帧交点差异不能代表坐标精度。",
    "XinliStudy": "西翼从 0197 的二十个机位转为米制。七个弧阶和七个直阶的高度通过入口门槛反推，非实测。",
    "GableStudy": "按 0140 东墙剖面区分近地层与六排窗。两翼长度与底图有差异，保持两端转角并调整开间。",
    "LanternStudy": "0064 的两套自由三维求解出现严重变形。此处单独按全帧透视拟合，未用错误点云。",
    "XinyiStudy": "0070 的 17 个视点另作相对解。南北两面转移尺度，西面约束横向位置。未在全校共用这个比例。",
    "ShellStudy": "白色车身、悬空轮拱、小光伏板和排水管只记录 2024 年影像可见的外形。不推定用途或现状。",
    "WestCourtStudy": "一层短跨接两翼，保持步行空间。西梯旁树冠后的步道走势为推断。",
    "PlateStudy": "阶梯、退台高度和屋顶构件按多视图关系估计，后墙设备及开间不确定。",
    "SolarStudy": "南楼可数六跨。屋顶机组、影壁孔洞、成组空调和局部布线为推断，非维护记录。",
    "PairStudy": "0059 与 0053 独立于 0070 解算，检查靠中轴的附楼与 1 教之间的空隙。",
    "GatewallStudy": "地图东南角未包括这段梯间。以两段影像、岸边步道和另一侧教学楼交叉核对，保留原面积差异。",
    "ChimneyStudy": "三座红色梯间上方的白色水平线随视角重合。背面的各层开口与雨棚采用同组模数。",
    "XinyiEastStudy": "圆牌位置对照 0053，义字参考同类蓝牌的笔画比例重绘。小字与实际字体未经确认。",
    "RillStudy": "四个本机画面以同一次相对重建的眼高为先验，用 OSM 过水桥和池岸校准位置。草地近端的边界仍有偏差。",
    "LawnStudy": "草地两道斜路保留地图拐点，弧岸和交替花色按 0056 侧视补足。字景按 2024 年活动期处理，不能视为常设设施。",
    "TopiaryStudy": "中间的两枚紫红花盘与两侧大灌木处于路径之间。遮挡的南部和植物品种仍为估计。",
    "StepsStudy": "从轴线偏西的高点向北。水阶按照片推断，留检像点用过的画面也参与设计，不具有测量约束效力。",
    "XinrenStudy": "0140 把东西两翼和近处的弧形墙放在同一画面。主翼落位依据地图东北端两点，屋面轮廓、外梯和曲墙用多帧比对。",
    "SpanStudy": "0140 第 565 帧。桥柱顶按原 4K 画面读点，桥面有两个梯段。栏杆间隔和高度为估计，复核点未加入相机拟合。",
    "NorthStudy": "0140 第 932 帧，比较面向东北的两座楼梯与退台。北端圆牌据斜视位置补画，同组照片也用于建模。",
    "PoolStudy": "0056 第 103 帧，从西南方看校内广场和一教西门。根据该帧重建蓝白牌、玻璃顶棚与沿水楼梯。临时横幅与行人身份不保留。",
    "BladeStudy": "另用裙房南边约 31.05 米定标，比较西面高低翼墙和梯窗。门窗颜色、屋顶设备和底部遮挡处为推断。",
    "AnnexStudy": "0056 第 1352 帧，对照南侧窄条高窗、检修屋面与层间排水。栏片和机位数量为近似。",
    "XinboStudy": "本机 0134 的 1634 帧。仅用北楼东墙宽定标。保留两翼的原转角，比较弧形端部和后楼屋顶。工作室的圆标细节不可辨，未还原临时横幅。",
    "WellStudy": "同一组第 1788 帧。天井两侧廊道按斜视影像补齐，阴影下的出入口和底层有推断。圆牌与挑台分别放在门上方及入口外侧。",
    "WingStudy": "同组 1248 帧。南翼层高及低层弧面参考 0207，四周轮廓沿用地图。屋顶设备和中楼光棚尺寸为推断。",
    "ClinicFront": "2021 年图 29。用六处窗角和翼墙拟合。空调机位、两牌间距及短窗节奏由同图估计。正面双牌分开各按外墙相切方向固定，绿牌英文为暂译。",
    "FanStudy": "本机 0214 第 274 帧。用旗杆顶端、门塔和柱脚等结构估计相机。旗面随风变动。台阶和草坡的端点有遮挡。",
    "RampStudy": "本机 0214 第 14 帧。东侧矩形洞口、折返坡道和灯柱的轮廓可辨。后方屋面参考 0207，接缝及护栏高度仍为近似。",
    "PorticoStudy": "本机 0214 第 430 帧。西翼两根圆柱下方通行，左端门廊和上部砌体按不同半径处理。草阶、远处景石与设备缺少细节。",
    "PostStudy": "校方 2021 年指引图 28。按门洞、门框、坡道和牌匾估计整体比例，中文字的笔画从同张照片重绘。右侧门墩底部被绿化遮挡，未取点。场地判断含推断。",
    "ClinicStudy": "本机 0203 第 14 帧。圆弧形西南立面以及校医院门牌还参考了校方 2021 年图 29。蓝牌上的楼名有据，绿色牌的英文为暂译。",
    "NorthRack": "本机 0207 第 14 帧。东翼平屋顶与设备格架，位置沿用地图端点。两张屋顶图均与体块建模同源。",
    "PlumStudy": "本机 0203 第 14 帧右缘。题字用五个字形分离调位，竖向排烟管和后楼设备按相邻多帧归纳。左边商标未绘。",
    "DiningStudy": "本机 0203 第 376 帧左缘。近檐宽度和地图相符，绝对位置和局部解算横差约 7 米。维持地图，侧廊开间按透视推估，未臆写小字。",
    "CoachStudy": "本机 0203 第 159 帧左侧。六个角点调相机，另看八个字的光学中心、柱脚与檐口。手写笔形按马善政楷体近似，字宽、斜度和留白独立调整。",
    "FacultyStudy": "同一段 0203 第 449 帧。缩窄门厅扇面，补上它与车库之间漏掉的直墙和一排窗。以一致的七个点分别拟合两版，九个复查点中位数从 28.7 像素降至 2.9 像素。门檐末端和弧面起点仍有误差。",
    "Wenyi32": "0203 靠右区域。以楼顶与几条楼板边校正相机，再检查两侧楼梯、黄白分色线和余下阳台。下部遮挡，等间距只能支持大致的楼层范围。",
    "Wenyi4S": "本机 0203 的第 14 帧左缘原尺寸裁切。用首末两台外机、檐口和楼梯间校正镜头。近排七组双窗、下层淡黄墙带、顶层白色和屋面排架可辨。东端退进和树下楼层还有推断。",
    "Wenyi2": "同一组影像的第 449 帧右缘原尺寸裁切。不同于 4 南，此处下方有店面，窗间浅黄色墙带更宽。店名、雨棚颜色及店内设施没有可靠尺寸。镜头边缘仍保留径向畸变。",
    "StacksFront": "用两翼的地图宽度给 42 帧相对模型定标。画面中的屋檐、门洞和圆窗用于解相机，三个字的位置与落地窗带另作检查。弧面厚度、窗帘和门厅内部推断。",
    "StacksEast": "朝西看侧立面。注意九排长窗、每层一对小风口和内退的蓝色栏杆。屋顶设备细节有简化，远处建筑和人物不参与这次校正。",
    "StacksRear": "北侧两翼的边缘、顶部退进和下方细窗在绕行中均可见。先固定进深、层距及开间，检查背面三列窗上方的窄缝。部分点参与形体判断，不是独立测量。",
    "ForumSouth": "以 OSM 池岸限制尺度，联合拟合三个机位及三根石柱。此图最接近正视，可对照各道圆弧的半径，后方立柱下端受遮挡。",
    "ForumNorth": "绕到北面，固定同一组三柱、铜环和台阶。近处的岛角偏差更大，可见池岸有倒角及花池，边缘读点不确定。",
    "ForumEast": "柱顶和近侧基座参与拟合，远处池岸拐角只作检查。此视角的外岸误差明显，保留地图中的实有边界形状。",
    "Stone03": "用第 02、06 张航拍估计全宽和前脸位置，参考 03 的高宽比。再固定石体与图书馆解出地面照片机位。树形和种植有变化。背部、厚度和石面起伏均为推断。标记点参与了形状设计，不能视为独立精度评估。",
    "Wenyi25": "沿用图书馆正面照片，增加 4 南、3、2 号楼的三个近檐约束，另解相机和竖向移轴。32 号楼两端保留作模型选择，同机位下按 21 层的屋顶竖向平均差为 18.2 像素，按 18 层为 2.6 像素。西侧水平仍差约 18 像素。两种假设均按每层 3.25 米估计。",
    "Gateway02": "南面下弦取 74.6 米。两侧柱列、塔顶和校名旁的方孔在同一空间中建模。草木遮挡西端，近端柱脚及网架背线的读点有不确定性。",
    "Gateway06": "共同求解两侧支撑、塔宽与红色网架的弧度。圆花坛、三柱和图书馆参与近远关系的检查。两翼楼顶、树阵、车道和天际线仍有明显差别。",
    "Entry23": "宽画幅保留竖向裁切参数。实拍时圆孔未装新校徽，西侧有临时棚。模型统一采用 2026 年安装后的状态。",
    "Gateway04": "从湖岸检查横向深度、吊杆位置、端部挑出与窗格。雪景中的落叶植被、拍摄时的圆孔和当前有叶模型不同。塔后阶梯、地形和水岸关系为估计。",
    "Gateway17": "形状和位置锁定后再单独拟合这张竖幅的镜头。用圆心与各层平台的投影检查比例。没有重建 2007 年景观或模拟日落时刻。",
    "Library25": "两翼宽度取自地图轮廓，用作尺度约束。上部窗带、圆洞和裙房分别检查。校方报道提及十二楼。模型保留弧面入口和凹廊，立面后的阅览空间未作室内复原。",
    "Library26": "与正面照片共同约束弧度和尺度。地面近景有明显透视收缩。移轴、相机内置矫正、裁切与读点都可能造成偏差。",
    "Library15": "先固定楼体参数，再用这张照片的塔顶、门楣和四个窗角拟合相机。圆窗和其余十四处窄窗用于检查。早期门厅与现状可能不同。",
    "Arena26": "屋檐、索塔与主阶梯采用同一套比例。扶手落点、圆柱、柱脚和索塔根部留作检查。阶梯遮挡柱脚，照片中的可见下端和几何底面有差异。右侧玻璃竖井按此图补入。",
    "Arena07": "早期相机照片用于共同求解。原图 4932 × 3335，读点图幅另见上方。右侧新增的玻璃构筑物不会随着拍摄角度消失。立面分格、栏杆节奏和屋面连接仍为近似。",
}
review_74 = {
    "Library25": "两跑台阶之间的平台、后退的玻璃门厅和方柱的位置据斜拍修订。实拍中的檐口背后是天空，模型可见更多远楼和屋顶。机位、裁切和远景高度尚不能单凭主楼的正面轮廓确定。前场的自行车数量也偏少。",
    "Library26": "按另一组斜拍重估灯杆的位置后，旧版挡住题字的前景灯杆移出此视角。实际支架的间距、安装高度和灯盘角度仍有误差。",
    "StacksFront": "用同一次拍摄的其他角度检查圆窗。外圈半径和里面两段斜面的尺寸均受尺度假设影响。石缝按墙面展开，雨痕和帘子开合为美术设定。",
    "LabsStudy": "新补的东南林带在楼群后方。近景屋面、连桥与台阶沿用上版。屋顶设备的形状、排列与照片仍有不同。",
    "ParapetStudy": "近处是信礼楼一侧。补入林带后成片的树冠较接近实拍，屋角斜向延伸的道路被树叶挡得更多。单株树位、树种和路缘没有测绘依据。",
    "StairStudy": "近景屋顶、楼梯与后面的教研楼群来自同一座校园。两楼之间补入了林带，实拍中路面露出的范围更大。两张相邻的斜拍不能独立验证每株树的位置。",
    "Gateway04": "冬季照片中可见积雪岸线、系链和远处的图书馆。当前相机从塔身求解，模型近岸未对齐，树叶和塔后的楼群也有明显差别。请只用这张图判断门塔侧面。",
    "Gateway17": "这是 2007 年秋的日落。现在的树冠和楼群不能与当年的剪影逐项对应。当前仅用塔体圆心和层间关系作对照，本机位的检查点偏差占画幅宽度的比例最大。",
}
review_72 = {
    "Library25": "圆窗、弧形檐口和成排长窗的相对高度接近。实拍门厅更深暗，入口两侧停放的自行车也更密。当前玻璃与内墙只表达进深。",
    "Library26": "从这个位置看，模型中灯杆挡住了一部分题字。灯位和树位的依据弱于楼体轮廓，保留实景比较中的遮挡。",
    "StacksEast": "侧墙的竖向分缝比实拍浅，通风口后面的空间和屋顶绿化仍有简化。",
    "StacksRear": "两翼的退台和凹槽仍可辨认，窗后亮暗、屋面女儿墙和远景楼群有差别。",
    "Wenyi4S": "这一排以白墙和淡黄窗带为主。檐口支架和外机保留重复结构，整齐程度高于照片。下方树木的颜色按片中季节设定。",
    "Wenyi2": "入口两旁的树冠和楼下店面被遮挡的比例与照片不同。商铺部分不作经营现状判断。",
    "Gateway02": "校门立柱与红色网架的位置接近。右侧翼墙、道路铺色和远方的建筑层次仍有差异。",
    "Arena26": "正面台阶和索塔是主要对照物。实拍更强的侧光让台阶级差更明显，门口两侧的植被疏密也不同。",
    "NorthRack": "屋面格架的投影偏差较大。照片中的格架有遮挡，檐口外挑及树木覆盖会影响轮廓读点。",
    "ClinicFront": "门前的车道边缘、绿地和树冠遮挡与低机位照片差异较大，此处只核对门窗和双牌。",
    "ForumEast": "从东北面斜看，三根柱子的位置有较强约束，右侧水池转角及台阶、后景车辆位置的可信度更低。",
    "WingStudy": "照片中的树冠盖住了更多草地。近处开敞的铺地范围与树木位置为估算。",
    "StairStudy": "连桥、外梯和转角塔楼可相互对照。实拍背景的树冠覆盖更密，模型的近景屋面设备和立面阴影有差别。",
    "SixSideStudy": "六教墙面只露出小片。与实拍相比，中轴两侧林带更稀，图书馆前广场遮挡更少。当前用白昼光色，并未重现照片里的亮窗时刻。",
    "SunflowerStudy": "本机对照保留台阶的常规状态。实拍活动立牌和临时布置没有常驻在模型中。浏览版可以从 HDU 面板查看花台。",
    "SolarStudy": "南翼多排玻璃、窗框和层间横带可见。模型屋面更亮，屋顶机组与管线仍较简化。实拍近檐遮住了部分底层。",
    "XLDoorStudy": "长轴与水池轮廓便于对照，阴影和广场地面明暗受拍摄时段影响较大。广场上的临时蓝色牌面未复刻。",
}
styles = """
.compare{position:relative;width:100%;overflow:hidden;background:#263235;isolation:isolate}
.compare img,.compare svg{position:absolute;inset:0;width:100%;height:100%;object-fit:fill;display:block}
.compare .reference{clip-path:inset(0 calc(100% - var(--split,50%)) 0 0)}
.compare .divider{position:absolute;bottom:0;top:0;left:var(--split,50%);border-left:2px solid #fff9e7;box-shadow:1px 0 4px #111}
.compare svg{display:none}
input.dots:checked~.compare svg{display:block}
input.refslider{display:block;opacity:1;position:relative;width:100%;height:23px;accent-color:#904631;margin:12px 0 4px}
article.studies h2{margin:.42em 0}article.studies section{padding:26px 0}
.studies code{font:13px/1.25 monospace;color:#93412d} .studies small{display:block}
.studies section label{margin-bottom:8px}
.legend{display:flex;justify-content:space-between;font-size:13px;color:#424946}
.stats{display:flex;gap:22px;padding:6px 0 11px}
.stats strong{font-size:22px;font-variant-numeric:tabular-nums;display:block;font-weight:500}
.stats span{font-size:12px;color:#505452}
.studies figcaption{display:block}
"""


def overlay(p, actual):
    w, h = p["dimensions"]
    parts = [f'<svg viewBox="0 0 {w} {h}" aria-label="各检查点投影偏差">']
    for obs, q in zip(p["observations"], actual["observations"], strict=True):
        if obs["role"] != "review":
            continue
        x, y = obs["uv"]
        u, v = q["blender_uv"]
        tooltip = escape(f"{obs['point']}　{q['error_px']:.1f} px")
        parts.append(
            f'<g><title>{tooltip}</title><path d="M{x} {y}L{u} {v}" stroke="#202a2d" stroke-width="3"/><circle cx="{x}" cy="{y}" r="5" fill="#fdc667" stroke="#101f27" stroke-width="1.5"/><circle cx="{u}" cy="{v}" r="4.5" fill="#0d5964" stroke="#e1ffff" stroke-width="2"/></g>'
        )
    return "".join(parts) + "</svg>"


def observation_table(reference, actual):
    rows = []
    for src, sample in zip(reference["observations"], actual["observations"], strict=True):
        assert src["point"] == sample["point"] and src["role"] == sample["role"]
        if sample["role"] != "review":
            continue
        x, y = src["uv"]
        u, v = sample["blender_uv"]
        delta = sample["depth_delta_m"]
        surface = escape(sample["first_surface"] or "未命中")
        depth = "—" if delta is None else f"{delta:+.2f}"
        flag = ' class="early"' if delta is None or delta < -2.5 else ""
        rows.append(
            f'<tr{flag}><th scope="row">{escape(src["point"])}</th>'
            f"<td>{x:.1f}, {y:.1f}</td><td>{u:.1f}, {v:.1f}</td>"
            f'<td>{sample["error_px"]:.2f}</td><td>{surface}</td><td>{depth}</td></tr>'
        )
    assert len(rows) == reference["review_count"]
    return (
        '<details class="measure"><summary>逐点查看投影与遮挡</summary>'
        '<div tabindex="0"><table><thead><tr><th>复核点</th><th>实拍 px</th>'
        '<th>投影 px</th><th>偏差 px</th><th>射线首先遇到</th><th>深度差 m</th>'
        '</tr></thead><tbody>' + "".join(rows) + "</tbody></table></div></details>"
    )


def reference_path(camera):
    """Resolve a local original, including detail crops derived from the same frame."""
    ref = camera["reference"]
    if ref.startswith("Local "):
        key = ref.split(" ", 1)[1]
        if camera.get("crop_4k"):
            return Path("references/survey/study") / (key + "-detail.jpg")
        return Path("references/survey") / ("motion" if "_" in key else "frames") / (key + ".jpg")
    if ref.startswith("Guide "):
        return Path("references/guide21", ref[6:] + ".jpg")
    if ref.startswith("HDU "):
        return Path("references/observations", str(int(ref[4:])) + ".jpg")
    return Path("references/field", ref + ".jpg")


def block(v, photos, jpeg, local=False, show_rays=False):
    path = Path(f"data/metadata/{v}-explore-reproject.json")
    if not path.exists():
        return ""
    actual = json.loads(path.read_text())
    meta = {q["id"]: q for q in json.loads(Path("data/metadata/field.json").read_text())}
    from studies import models

    reg = models(int(v.removeprefix("xiasha")))
    rows = []
    camera_links = []
    for name, q in actual.items():
        camera_links.append(f'<a href="#cam-{name}">{escape(names.get(name, name))}</a>')
        p = next(r["cameras"][name] for r in reg.values() if name in r["cameras"])
        ref = p["reference"]
        original = reference_path(p)
        if ref.startswith("Local "):
            key = ref.split(" ", 1)[1]
            date = "2024 年 10 月" if key.startswith("00") else "2024 年 11 月"
            desc = f"本机视频 {key} · {date} · 原始画面未随报告分发"
            href = ""
        elif ref.startswith("Guide "):
            href = "https://m.thepaper.cn/baijiahao_14362504"
            desc = "杭州电子科技大学 · 2021 年 9 月 4 日发布 · 迎新指引"
        elif ref.startswith("HDU "):
            index = str(int(ref[4:]))
            when = {
                "3": "现有原件 EXIF 记 2026-09-10，时间与画面光线不符，拍摄日待核",
                "2": "原件标注 2026-09-30 修改，拍摄日不详",
                "6": "原件标注 2026-09-30 修改，拍摄日不详",
                "4": "2012-04-11 文件日期，拍摄日不详",
                "17": "2007-10-20 拍摄",
            }.get(index, "2012-12-13 拍摄")
            desc = "杭州电子科技大学图库 · " + when + " · 2017 年发布"
            if index == "0":
                desc = "杭州电子科技大学 · 2025 年 10 月发布，原件 EXIF 日期存疑，拍摄日未核"
            href = photos[index]["article"]
        else:
            entry = meta[ref]
            desc = " · ".join(
                (
                    entry["author"],
                    entry["date"].replace(" (published)", " 发布"),
                    "CC BY-SA 4.0" if "CC BY-SA" in entry["license"] else "校方报道",
                )
            )
            href = entry["article"]
        w, h = p["dimensions"]
        layer = control = ""
        if local and not original.exists():
            raise FileNotFoundError(original)
        if local:
            layer = f'<img loading="lazy" decoding="async" class="reference" alt="{escape(desc)}" src="../{original.as_posix()}"><span class="divider"></span>'
            control = f"""<input class="refslider" aria-label="调整{escape(name)}照片分界" type="range" value="50" oninput="this.parentNode.style.setProperty('--split',this.value+'%')"><div class="legend"><span>实拍在左</span><span>拖动分界</span><span>模型在右</span></div>"""
        text = comments.get(name, "镜头姿态与楼体尺寸含估计。")
        if name == "Wenyi25" and "StacksFront" in actual:
            tall, short = reg["residence"]["tower_choices"]
            text = (
                f"以修订后的图书馆和宿舍近檐约束相机，再检查 32 号楼。每层均假定 3.25 米。21 层的屋顶竖向平均差为 {tall['mean_abs_vertical_px']:.1f} 像素，"
                f"18 层为 {short['mean_abs_vertical_px']:.1f} 像素。前版采用较窄、较矮的图书馆，结果分别为 18.2 和 2.6 像素。该选择对前景尺寸和焦距敏感，层高仍待核实。"
            )
        if name == "Wenyi25" and "Wenyi4S" in actual:
            text += (
                " 第 24 版以两组高分辨率局部调整近排檐高。18 和 21 层的区分度再次下降，维持 18 层暂定。"
            )
        if name == "Wenyi25" and "Wenyi32" in actual:
            text += " 本版另按底层较高、标准层约 3.14 米的方案出图，候选数值保留作对照。"
        if name == "Library15" or name == "Library26":
            text += " 背面及侧翼不能据此作精度判断。"
        if v.removesuffix("-explore") == "xiasha72" and name in review_72:
            text += " " + review_72[name]
        if v.removesuffix("-explore") == "xiasha74" and name in review_74:
            text += " " + review_74[name]
        link = (
            f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">查看实拍来源 ↗</a>'
            if href
            else ""
        )
        rows.append(f'''<section id="cam-{name}"><figure>
        <input id="dots-{name}" class="dots" type="checkbox"><label for="dots-{name}">叠加检查点</label>
        <div class="compare" style="aspect-ratio:{w}/{h}"><img loading="lazy" decoding="async" src="{jpeg("registration/" + name)}" alt="{escape(name)} 实渲">{layer}{overlay(p, q)}</div>
        {control}<figcaption>金色为实拍读点，蓝色为 Blender 投影。悬停查看像素距离。</figcaption></figure>
        <aside><code>{escape(name)}　/　{w} × {h}</code><h2>{escape(names.get(name, name))}</h2>
        <div class="stats"><span><strong>{p["review_count"]}</strong>检查点</span><span><strong>{q["review_median_px"]:.1f}</strong>中位差 px</span><span><strong>{q["review_max_px"]:.1f}</strong>最大差 px</span></div>
        <p>{escape(text)}</p>{link}
        <small>{escape(desc)}</small><a class="return" href="#camera-index">返回机位索引 ↑</a></aside>
        {observation_table(p, q) if show_rays else ""}</section>''')
    lead = (
        "此页仅供本地研究。图像文件仍在独立的参考目录中，请勿随页面转发。"
        if local
        else "本页只内嵌三维渲染图和校准数字。公开实拍通过来源链接查看，本机资料仅标出机位和时间。"
    )
    return f"""<article class="studies" id="calibration"><div class="tag">VIEW STUDIES　/　同角度核对</div>
    <h2>从照片返回三维现场</h2><p>{lead}每个机位在 Blender 中都有同名相机。先以一部分特征拟合针孔相机，再将其余点投回图上。误差按给定图幅计，不能换算成现场测量精度。遮挡、图像年代和近似形状都会影响对照。</p>
    <div id="camera-index"><details><summary>按地点跳转到 {len(rows)} 个机位</summary><nav>{"".join(camera_links)}</nav></details></div>
    {"".join(rows)}</article>"""
