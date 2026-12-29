"""Newer study plates, paired material checks and shot index for the research book.
Only rendered pixels are embedded. Evidence photos are referenced locally or by link.
"""

import json
from html import escape
from pathlib import Path

from feature import edit


def metadata(v, section):
    return json.loads(Path(f"data/metadata/{v}-explore-{section}.json").read_text())


def plates(v, photos):
    photos["exam"] = {"article": "https://zhaosheng.hdu.edu.cn/art.php?aid=1765"}
    photos["materials"] = {"article": "https://polyhaven.com/textures"}
    growth = metadata(v, "green")
    counts = [r["counts"] for r in growth["regions"]]
    trees, shrubs, tufts = [sum(c.get(k, 0) for c in counts) for k in ("trees", "shrubs", "tufts")]
    sport = metadata(v, "athletics")
    return [
        (
            "面层与雨水",
            "materials",
            "两组近景分别固定镜头位置与焦距。干燥时能看见石粒、沥青黏结料和局部裂缝。雨后只有低洼处形成平缓的倒影，周围的黏结料和裸露碎石仍保留粗糙度。",
            "Poly Haven 扫描提供表面起伏与底色。局部磨耗依道路边界和轮迹估计。裂纹、水洼、雨篦和路缘石接缝均为环境设计，没有逐段测量。",
            [
                ("晴天路面", "surface/sun/RoadLight", "东区过楼通道，低机位"),
                ("雨后路面", "surface/after/RoadLight", "同一条路的水膜与浅洼"),
                ("晴天近景", "surface/sun/AsphaltEdge", "石材接缝、路肩与铸铁雨篦"),
                ("雨后近景", "surface/after/AsphaltEdge", "比较雨篦与沥青的不同反光"),
            ],
        ),
        (
            "林缘与地被",
            "6",
            f"依据 0056、0057、0203 等片段中的树冠层次，保留原有空地和通行净空，分区增补 {trees} 株乔木、{shrubs} 丛灌木和 {tufts} 簇草本。校门、林缘、球场外和过楼通道的植株共享实体枝叶。",
            f"共检查新增的 {growth['anchors']:,} 处根部落点。这里是模型实例数。位置、物种、季相、密度和树高均有推断。枝叶可能交错，不能据此推算实际绿化率。",
            [
                ("树冠", "surface/sun/GroveSouth", "从东南组团外侧看砖墙与树冠比例"),
                ("水边", "surface/sun/GroveBank", "支流沿线"),
                ("俯视", "surface/sun/GroveHigh", "林地和硬质铺地的边界"),
                ("低处", "surface/sun/RoadHead", "过楼通道两旁的细叶草和灌木"),
            ],
        ),
        (
            "信仁楼 · 过楼与轮架",
            "8",
            "以实拍中可辨的高低体量、白色竖线和檐口转折确定开间。内院、低翼、车棚与南北通道分开建模。",
            "从斜视角核对立面和楼体开口。建筑背面的管线、玻璃后方的帘布、车位与器材数量均为近似。",
            [
                ("正门", "qa/OneDoor", "入口退进与竖向砖垛"),
                ("内院", "qa/OneCourt", "内向的几个立面"),
                ("通道", "qa/OneDriveN", "从过楼处向外看"),
                ("近处", "qa/OneWheel", "自行车与停车位置"),
            ],
        ),
        (
            "中轴 · 浅渠花园",
            "6",
            "按南北轴线和两侧通道校准花园。分开制作浅水、出水口、转折处石材和独立种植池。水面波纹由两条原生动画曲线控制。",
            "池底设备、出水量和水位依场景尺度推断。花坛形状参照不同年代照片，水面反射随视角实时重算。",
            [
                ("全景", "qa/GardenAerial", "花园与中轴关系"),
                ("近水", "qa/Jet", "喷口与池沿"),
                ("回望", "qa/RillReturn", "反向核对通行宽度"),
                ("树下", "qa/ShadeWalk", "阴影中的步行区"),
            ],
        ),
        (
            "信义楼 · 内外两侧",
            "8",
            "用影像中可辨的立面、连廊和屋顶设备交叉核对。门洞和转角从道路方向延伸到院落内侧，车棚与支架为可编辑几何。",
            "格栅密度、门禁、阳台和机房依透视推断。不同片段共享的控制点可能传播同一尺度误差。",
            [
                ("门厅", "qa/XinyiHall", "退进的门厅"),
                ("过楼", "qa/UnderNorth", "从北向通道看另一侧"),
                ("题名", "qa/SecondDisk", "楼牌轮廓与厚度"),
                ("侧面", "qa/SecondWest", "西侧开口与檐口"),
            ],
        ),
        (
            "信礼楼 · 弧阶与竖窗",
            "8",
            "将朝广场的入口、南北端面、弧阶、凹口和屋顶分别与本地片段对照。标牌、砖缝与窗洞在同一套立面上有实际厚度。",
            "蓝色题名按字形近似。远景中能核对主要比例，门窗分格与内院遮挡部位仍有估计。",
            [
                ("入口", "qa/ThirdWest", "信礼楼西门"),
                ("题名", "qa/ThirdSign", "信礼楼圆牌"),
                ("阶梯", "qa/Crescent", "弧形阶梯及平台"),
                ("反向", "qa/ThirdEast", "东侧立面"),
            ],
        ),
        (
            "信智楼 · 遮阳格栅",
            "0",
            "校方前沿中心实拍给出格栅与题字墙的比例。航拍补充了悬挑、内院、北侧设备层与交接关系。另有可切换的花期方案。",
            "花期方案只表达不同季节的种植变化。花盘数量、花坛内容和精确拍摄月份待核实。室外标识保留可辨笔势。",
            [
                ("东面", "qa/Xinzhi", "从入口前看整体"),
                ("内部", "qa/FourthCourt", "回望内院"),
                ("格栅", "qa/BladeDetail", "斜看叶片厚度"),
                ("花期", "bloom/SunflowerStudy", "可选花期，切换作用于整个场景"),
            ],
        ),
        (
            "信诚楼 · 一段弧廊",
            "8",
            "利用不同角度的片段对齐门厅曲率、南侧楼梯与上部连桥。两条地图车行线保留在楼体下方。",
            "推断部分包括底层出入口、背侧门窗、设备位置与屋顶构造。弧面边界和远处檐口仍有偏差。",
            [
                ("弧面", "qa/CrescentWest", "西侧门厅和弧形台阶"),
                ("穿行", "qa/SixUnder", "低处的过楼空间"),
                ("两翼", "qa/WingNorth", "北侧立面与转角"),
                ("上空", "qa/SixRoof", "屋面及开口"),
            ],
        ),
        (
            "九至十二教 · 开敞楼梯",
            "exam",
            "按地图中六个轮廓和五条楼梯轴线构造力行、笃学、求新与守正楼及附属体量。0056、0057 的侧向影像可看见高女儿墙、顶部方井、折返梯和方孔墙。",
            "校方资料用于核对楼名与部分楼层。远摄影像和 3D-GloBFP 只帮助判断高度范围。楼牌字体、踏步数、顶层、连廊和背墙仍有推断。",
            [
                ("全貌", "registration/LabsStudy", "按西南远景机位复现"),
                ("楼梯", "qa/EastGallery", "折返梯段与下方洞口"),
                ("通道", "qa/EastGateBack", "从另一面检查通道"),
                ("立面", "qa/EastNumber", "守正楼题名"),
            ],
        ),
        (
            "两座田径场",
            "18",
            "校方旧照片和本地 0203 片段能看见西侧红色主席台、浅拱屋顶和相连的后翼。分层内圈、球门网、转弯处座席和内部走道依场地轮廓生成。",
            f"西、东两场的白线到内沿最小间距分别约 {sport['fields'][0]['margin']:.2f} 米和 {sport['fields'][1]['margin']:.2f} 米。数值来自模型。体育设施尺寸、座次、灯位、风雨球场内部布局均为估计。",
            [
                ("西场", "qa/WestTouchline", "球门、跑道和后翼"),
                ("看台", "qa/WestAisle", "走道与座席"),
                ("东场", "qa/EastPost", "由南端沿直道看"),
                ("风雨球场", "qa/RainHall", "屋盖和场内布置"),
            ],
        ),
    ]


def storyboard(v, jpeg):
    shots = metadata(v, "feature")["shots"]
    assert [x["name"] for x in shots] == [x["name"] for x in edit()]
    cells = []
    for row in shots:
        frame = (row["first"] + row["last"]) // 2
        start = row["first"] - shots[0]["first"]
        cells.append(
            f'<div id="take-{frame}"><img loading="lazy" decoding="async" src="{jpeg("story/" + str(frame))}" alt="{escape(row["name"])}"><small>{start // 24:02d}″{start % 24:02d}f　{row["lens"]} mm</small><strong>{escape(row["section"])}</strong><small>工程第 {frame} 帧</small></div>'
        )
    return f"""<div class="callout" id="story"><div class="tag">HDU THROUGH THE LENS　/　24 FPS</div><h2>从晨光到熄灯</h2>
    <p>每格取自该段中帧。下方时间标记为镜头起点的秒数与帧数，另列焦距和 Blender 时间轴位置。这里使用小样，正式序列独立渲染。</p>
    <div class="shots">{"".join(cells)}</div></div>"""
