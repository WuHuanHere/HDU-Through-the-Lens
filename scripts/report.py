"""Build one portable offline viewer from the diagnostic renders. External photos stay links."""

import base64
import csv
import json
import subprocess
import sys
from functools import lru_cache
from html import escape
from pathlib import Path

from observatory import block, styles

v = sys.argv[1]
out = Path("output") / f"HDU-review-{v}.html"
out.parent.mkdir(exist_ok=True)
folder = Path("renders") / v
photos = {row["index"]: row for row in csv.DictReader(open("data/metadata/photos.tsv"), delimiter="\t")}


@lru_cache(None)
def jpeg(stem):
    file = folder / (stem + ".png")
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            file,
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-c:v",
            "mjpeg",
            "-q:v",
            "3",
            "-",
        ]
    )
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode()


chapters = [
    (
        "南门",
        "2",
        "校方公开的跨度为 74.6 米。保留两座白柱门房、红色空间桁架、东侧砖塔和竖排校名。塔身按两张照片调整至约 27.4 米。",
        "塔顶圆饰单独建模，未证实有钟面。西端在参考图中被树遮住，桁架折向、支座和安保设施均为近似。",
        [
            ("航拍拟合", "Ref 02", "参照照片 02 的视角估算"),
            ("侧面", "reverse/GateSide", "东侧砖塔与桁架深度"),
            ("背面", "reverse/GateBack", "从校园向南看"),
            ("雨天", "rain/Gateway", "路面水膜与近景雨丝"),
        ],
    ),
    (
        "中轴与教学区",
        "6",
        "中轴按南门、两侧教研组团、问鼎广场和图书馆依次组织。朝南开间加了顶层遮阳、白框、窗台和排水管。",
        "实拍绿量更大。花坛扇面、楼顶格架、空调分布和建筑侧翼仍有差异。背景楼高不能作为实测值。",
        [
            ("航拍拟合", "Ref 06", "参照照片 06 的视角估算"),
            ("立面", "00282", "近看窗框、外机和檐口"),
            ("东侧组团", "reverse/Faculties", "教学楼之间的关系"),
            ("反向", "00588", "由北向南看问鼎广场"),
        ],
    ),
    (
        "问鼎广场",
        "19",
        "三柱、上部环轮、中心杆、铺石台基和水池分别有厚度。已切除覆盖池面的铺装，并补回四教东侧大台阶。",
        "柱面图案为几何节奏示意。石雕细刻、灯具位置和池边花器没有逐个复原。",
        [
            ("正面", "00324", "南侧远望三省问天"),
            ("斜上方", "reverse/DingNW", "检查水池切口与台阶"),
            ("东侧", "reverse/DingEast", "柱、环、杆的空间关系"),
        ],
    ),
    (
        "信智楼",
        "0",
        "参照 2025 年发布的外观，分别表达竖向红色遮阳、中部玻璃带和东侧台阶。",
        "裙房开口、台阶坡比、栏杆和屋顶构架细节仍需图纸。西侧视线由雕塑自然遮挡。",
        [
            ("广场望西", "West", "四教和东台阶"),
            ("地面视角", "reverse/Alley", "近距离从三柱背面望向四教"),
        ],
    ),
    (
        "图书馆",
        "15",
        "将下部双翼和上部塔楼分开，弧形主立面沿分段切线布窗。西线在近门处抬头。",
        "CNBH 中位约 24.3 米。模型主体参数 46.2 米，轮廓包含低裙楼。两者不可直接认定为同一栋楼的统一屋面高度。背面开窗和裙房屋顶细节待核。",
        [
            ("正面", "00372", "中轴上看内弧与圆窗"),
            ("人视", "explore/36300", "西线第 36300 帧"),
            ("北侧", "reverse/LibraryBack", "背面窗带与裙房"),
            ("东侧", "reverse/LibrarySide", "侧墙和双翼"),
        ],
    ),
    (
        "体育馆",
        "7",
        "体育馆与教学区共用路面。主馆采用多层回转体、外柱、上挑索塔和门厅台阶。",
        "参考图能辨认飞碟形外轮廓，索塔数量、开口方位与屋面分块仍是近似。",
        [
            ("东侧入口", "00420", "屋檐、外柱与门厅"),
            ("斜后方", "reverse/GymBack", "屋顶与背面"),
            ("侧上方", "reverse/GymSide", "屋顶索塔"),
        ],
    ),
    (
        "田径场",
        "18",
        "用跑道外包络拟合直段和弯道，重建阶梯看台与分色座椅。此前的实心看台遮住了座次。",
        "具体道数、座位数及灯架位置按比例构造。门架示意，未以标准比赛尺寸验收。",
        [
            ("场内", "00462", "近处球网和主席台"),
            ("航拍", "reverse/Stands", "弧形看台与跑道"),
            ("路旁", "explore/46410", "西线从树阵中看到运动场"),
        ],
    ),
    (
        "月雅湖",
        "10",
        "水面形状由水域边界生成，湖面比假定地面低约 0.33 米。双频扰动改变水面法线和高光。",
        "岸边水位、植栽密度、链栏位置和远景照明均含估计。水纹没有流体模拟。",
        [
            ("日间", "Lake", "湖面与校门的方位"),
            ("蓝调", "00642", "砖塔的背光与水面反射"),
            ("东岸", "reverse/LakeEast", "东侧植被和园路"),
        ],
    ),
    (
        "生活区与藤廊",
        "13",
        "使用藤廊的双列柱、尖顶、长椅和枝条。学生生活区按宿舍、连廊和食堂分别建模。",
        "藤蔓形态、寝室栏杆与外机均为示意。东侧研究生片区仅有七个独立轮廓，外观依据有限。",
        [
            ("藤廊", "00504", "观察日照下的顶架"),
            ("宿舍", "00546", "沿文一苑道路向北"),
            ("高层", "reverse/DormHigh", "高层宿舍及周边背景"),
            ("研究生区", "Postgrad", "东侧独立片区"),
        ],
    ),
]


if (folder / "qa/Nameplate.png").exists():
    chapters[0] = (
        "南门",
        "2",
        "南侧网架按校方公布的 74.6 米建模。两组柱距、桁架曲率、横深和塔身由四个角度共同估计，再用一张早期照片检查。",
        "校方形容帆高近 30 米。模型砖墙顶约 25.6 米，有数米差异。网架斜出的东北端、支座、塔内及底层门房细节含推断。校徽依照 2026 年安装后的状态。",
        [
            ("低空", "registration/Gateway02", "中轴低空实拍机位"),
            ("从门下看", "qa/Truss", "柱列与网架的连接"),
            ("塔侧", "qa/Sail", "从东南方向看门塔"),
            ("背面", "reverse/GateBack", "由校园向南反看"),
        ],
    )
    chapters[1][-1][0] = ("高空", "registration/Gateway06", "入口、花坛和中轴公共空间")
    photos["identity"] = {"article": "https://www.hdu.edu.cn/_t30/666/list.htm"}
    chapters.insert(
        1,
        (
            "匾额与校徽",
            "identity",
            "南门与体育馆逐字建立金属字，保留标准字原稿的各字比例与笔势。图书馆题字按三张实拍手绘近似轮廓，体育馆下排及入口小字用黑体。",
            "字形取舍和金属色泽可在独立物件上调整。校名、校徽专有权归学校，仅供本地场景研究，不属于通用资产包。",
            [
                ("体育馆", "qa/ArenaType", "弧墙上的双排金属字"),
                ("校名", "qa/Nameplate", "门塔上的竖排金属件"),
                ("图书馆", "qa/LibraryType", "手工笔画与金属折边"),
                ("校徽", "qa/Crest", "圆孔前的独立蓝白标识"),
            ],
        ),
    )
if (folder / "qa/House4.png").exists():
    photos["wenyi"] = {"article": "https://www.hdu.edu.cn/2025/0919/c720a285885/page.htm"}
    chapters.insert(
        2,
        (
            "文一苑 · 檐下与阳台",
            "wenyi",
            "从图书馆南侧向北看。靠南一排浅色墙体、淡黄细部和褐色坡檐从实拍辨认。东排 27 至 31 采用不同的平顶与色带。外挑栏杆、楼梯和钢架独立建模。",
            "近处可见 4 南、3、2 号楼。其他楼的开间、晾晒、设备、分色和背侧按组团推断。32 号楼暂取 18 层，原始地图标 21 层。见下方两种机位解。",
            [
                ("宿舍 4 南", "qa/House4", "屋檐、端部楼梯和浅色涂层"),
                ("阳台", "qa/Balcony", "栏杆与设备布置为推断"),
                ("东排", "qa/FlatEast", "平顶和侧墙水平色带"),
                ("高层", "qa/Tower32", "32 号楼顶部机房及阳台"),
            ],
        ),
    )
    chapters.insert(
        3,
        (
            "从匾额到屋脊",
            "0",
            (
                "校方照片 00 的石墙分缝用来估计透视。按可见笔势重新画出十个中文字，分别建成带折边的立体金属件。英文为无衬线近似。"
                if (folder / "qa/LetterLine.png").exists()
                else "四教东侧石墙上的校徽与两行立体字以校方照片为参照。中文选用马善政楷体的字形近似，英文用黑体。牌匾位置和墙体尺寸按画面比例估计。"
            ),
            "照片里的落款有遮挡，暂留空白。第二幅供检查宿舍连续屋顶，第三幅将图书馆与宿舍放回同一视野。",
            [
                ("四教", "qa/HallType", "前沿科学技术研究中心"),
                ("屋顶", "qa/WenyiRoof", "屋顶中部构件的形制与朝向为推断"),
                ("楼群", "registration/Wenyi25", "近远共同约束的画面"),
            ],
        ),
    )
if (folder / "qa/Depot.png").exists():
    photos["coach"] = {"article": "https://www.openstreetmap.org/way/502268389"}
    chapters.insert(
        3,
        (
            "信远楼 · 三个开间",
            "coach",
            "本地航拍 0203 中，白色主楼有四层和带红色腰线的弧形门廊，东边是两层的退台车库。按图书馆翼展估计主楼檐口约 18.6 米，车库上部约 10.1 米。保留 8 个独立的淡红色立体字。",
            "位置取自 OSM，门厅内缩与内院开口据相对影像补全。深度、背面、车身涂装及小字为推断。牌匾书体与实物存在差异，车牌和班次留空。下方对照记录取自同一时段的两张裁切，尺度和畸变含误差。",
            [
                ("入口", "qa/Faculty8", "门廊与外机"),
                ("停车位", "qa/Depot", "三跨车库"),
                ("文字", "qa/CoachScript", "八个独立构件"),
                ("屋面", "qa/XinyuanCourt", "内院真实开口"),
                ("背面", "qa/XinyuanRear", "未知部分按可见建筑推断"),
                ("阴天", "cloud/CoachRoof", "高低退台"),
            ],
        ),
    )
if (folder / "qa/Meihua.png").exists():
    photos["canteen"] = {"article": "https://intedu.hdu.edu.cn/12717/list.htm"}
    final = (
        "文一苑南侧的进门铺装连到学林街，东门廊回转到北侧。"
        if (folder / "qa/Serving.png").exists()
        else ""
    )
    chapters.insert(
        4,
        (
            "文一苑 · 两间食堂",
            "canteen",
            "校方指南把第三餐厅和教工餐厅列在 B1，第一餐厅和风味餐厅列在 B17。两栋都能数出三层。B1 的红色竖墙、“梅花·江南”字样与排烟立管见 0203。B17 有白色机房、浅色挂板及东侧挑檐。"
            + final,
            "门头按各字尺寸排列，细笔画和金属饰边是近似。西楼在多视图中的横向位置相差约 7.5 米，仍以原地图为准。楼层用途有变动可能，B9 的立面细节仍待核对。",
            [
                ("东楼", "qa/Meihua", "B1 南向"),
                ("牌匾", "qa/MeihuaType", "梅花·江南五个独立字形"),
                ("管线", "qa/ServiceWest", "西侧排风"),
                ("西楼", "qa/WenyiOne", "B17 清水色机房与东侧雨棚"),
                ("廊下", "qa/Portico", "过柱廊贴近门厅"),
                ("背面", "qa/CanteenBack", "从西北面回看屋顶"),
            ],
        ),
    )
if (folder / "qa/Postal.png").exists():
    photos["guide21"] = {"article": "https://m.thepaper.cn/baijiahao_14362504"}
    chapters.insert(
        4,
        (
            "信达楼 · 一楼两处门廊",
            "guide21",
            "西面的校医院门前是一段弧形砖墙，楼顶两端有透空格架。对照校方 2021 年的门牌，把“信达楼”三字按笔画重绘，保留蓝色英文栏和四角固定件。收发大厅的题字在门楣玻璃上。",
            "蓝牌位置由 0207 和两幅门廊照片推断。收发大厅的朝向、校医院英文、背面开窗和坡道尺寸仍需现场确认。字形相似度使用同一张图评价，原字体名称未知。坡道复现照片中的陡度，不能用来判断无障碍通行。",
            [
                ("东门", "qa/Postal", "门斗退入墙体"),
                ("字面", "qa/PostType", "信达楼的信字与楼字均为按图重绘"),
                ("反打", "qa/MailReturn", "由门内向外回看"),
                ("校医院", "qa/Hospital", "西南弧墙与浅色横带"),
                (
                    "门廊",
                    "qa/ClinicBoard" if (folder / "qa/ClinicBoard.png").exists() else "qa/ClinicWard",
                    "两牌并列",
                ),
                ("顶层", "qa/EastReturn", "东翼格架、机房与北侧退台"),
            ],
        ),
    )
if (folder / "qa/Youth.png").exists():
    photos["youth"] = {"article": "https://m.thepaper.cn/baijiahao_14362504"}
    chapters.insert(
        4,
        (
            "学生活动中心 · 下沉的五四广场",
            "youth",
            "沿校方指引第 25 至 27 图辨认门架和草阶。2024 年 11 月本机影像中，弧厅前有向内下沉的草阶，西边是独立框架。按两处地图转角的间距作相对尺度，推算下沉约 1.22 米。旗面随风循环。",
            "西门架约 28 米，剧院主檐约 15 米。按近地面点估计扇形广场坡面。后场、排烟、被遮挡的车道和悬挂结构有推断，景石字迹不可辨。",
            [
                ("南面", "qa/Parade", "门架、弧厅和旗杆"),
                ("正门", "qa/FanSteps", "从草阶看扇形入口"),
                ("向外", "qa/GrassStand", "从楼上反向看广场"),
                ("门廊", "qa/WestPortal", "西侧主入口"),
                ("屋顶", "qa/BlueRoof", "弧厅与外围结构"),
                ("北侧", "qa/ServiceNorth", "后场与设备"),
            ],
        ),
    )
if (folder / "qa/Stalls.png").exists():
    photos["transport"] = {"article": "https://www.hdu.edu.cn/2026/1009/c11821a301280/page.htm"}
    chapters.insert(
        5,
        (
            "学活周围 · 坡道和车位",
            "transport",
            "核查坡道回转、北侧柱脚以及落地关系。0214 片段可见车流和车位。车辆使用单独制作的车身、轮毂、灯具及玻璃，没有复用车牌和人物。",
            "车辆样式与停放位置属于环境补充。路边集散区由影像估计，不代表现行交通组织。附校方活动背景链接。",
            [
                ("回头坡", "qa/Turn", "坡道和平台"),
                ("坡下", "qa/Vault", "坡道下的通路"),
                ("草阶", "qa/Bentgrass", "低处看草阶和草尖"),
                ("停放", "qa/AcrossCourt", "观察泊位与入口的关系"),
                ("反向", "qa/Stalls", "回看场地"),
                ("校内", "qa/Sedan", "车身、车轮和窗面"),
            ],
        ),
    )
if (folder / "qa/NoSeven.png").exists():
    photos["seven"] = {"article": "https://zhaosheng.hdu.edu.cn/art.php?aid=1765"}
    chapters.insert(
        4,
        (
            "第七教研楼 · 信博楼",
            "seven",
            "校方考务指引使用北楼一至五层、中楼一至三层。对照本机 0134 的东墙、挑廊与内院，按地图东墙约 34.80 米定标。东侧约 20.06 米，阶梯间逾 24 米。蓝底楼牌中的博字按笔势补绘。",
            "考务使用范围不等于建筑实有层数。部分中楼和南翼沿用原图边界，背面门窗、格栅与屋面构造推断。三个对照角度出自同一片段。",
            [
                ("东墙", "qa/NoSeven", "圆形标记"),
                ("楼牌", "qa/Balustrade", "临栏板看门牌"),
                ("天井", "qa/Well", "北楼内院"),
                ("弧墙", "qa/RoundEnd", "南楼端部"),
                ("西入口", "qa/WestEntry", "架空穿堂"),
                ("西北", "qa/WestReturn", "教学翼背面"),
            ],
        ),
    )
if (folder / "qa/ShopWalk.png").exists():
    photos["press"] = {"article": "https://www.sohu.com/a/447623822_467438"}
    chapters.insert(
        5,
        (
            "七教的桥与图文工作室",
            "press",
            "对照 2024 年 11 月的画面及学生活动资料。门头的杭电两字取学校标准字轮廓，后五字用粗黑体近似，字面、底板、圆盘和格栅可分别编辑。上层连廊和地面通路使用同一座桥。",
            "圆盘内部图案不可辨，保留空白。门头反映影像中的状态，现有经营主体未核实。室内空间仅做进深暗示。",
            [
                ("正面", "qa/BookShop", "金属格栅前的七个字"),
                ("人视", "qa/ShopWalk", "从树池一侧仰望"),
                ("东侧", "qa/Press", "越过道路看入口"),
                ("楼间", "qa/BookSide", "弧墙转入庭院"),
                ("桥下", "qa/Through", "从地面穿过"),
                ("桥面", "qa/UpperSpan", "上层平台与入口"),
            ],
        ),
    )
if (folder / "qa/Jinsha.png").exists():
    photos["avenue"] = {"article": "https://www.hdu.edu.cn/news/2026/1021/c7517a301876/page.htm"}
    chapters.insert(
        5,
        (
            "金沙东路 · 环岛花境",
            "avenue",
            "本机 0134 的 2560 帧可分辨五瓣花坛、低矮分带及外缘。以信博楼定标后，花池半径约 10.45 米。按实际建模的环道内缘留出间隙，外沿取约 9.95 米。人行和骑行区域随原轴线变化。",
            "影像估计的花心与地图环岛中心相差约 1.95 米，采用地图中心。花色、株距、车位和树位均为推断，绿化按 2024 年形态，另附校方近期改造消息。",
            [
                ("俯看", "qa/Jinsha", "教学楼和道路关系"),
                ("环岛", "qa/Junction", "花瓣、镶边和分带"),
                ("骑行", "qa/MorningCycle", "步行道与自行车"),
                ("横穿", "qa/Sidepath", "七教东立面"),
                ("绿篱", "qa/Hedge", "叶片与路缘"),
                ("支路", "qa/ReturnLane", "回看学活路口"),
            ],
        ),
    )
if (folder / "qa/Broadcast.png").exists():
    photos["media"] = {"article": "https://www.lycg.com.cn/jzgc/info_247.aspx?cid=130&itemid=840"}
    chapters.insert(
        3,
        (
            "从校园看下沙",
            "media",
            "校界之外保留 1,347 个 OSM 建筑对象，含六处地下车站。浙传演播楼采用施工方的地上 22 层、总高 106.7 米。可见的黄色核心筒、双排圆窗与深色交叉支撑由本机 0203 三帧推断。地图文字标注在偏北的另一轮廓，两者关系待核。",
            "其余远景保留 64 项地图层数或高度标注，参考 3D-GloBFP、CNBH 和杭州 2019 至 2023 年时序栅格做分档。规则与不确定度见 SOURCES.md。未测楼层、基座、灯光和背面由建筑类型推断。",
            [
                ("西北", "qa/Broadcast", "向远景看演播楼"),
                ("背光侧", "qa/StudioTower", "施工资料有总高，外观为推断"),
                ("越过运动场", "qa/Beyond", "校园与周边的尺度差异"),
                ("文泽路", "qa/Wenze", "车站主体置于地下"),
                ("东侧", "qa/EastQuarter", "东区宿舍及其相邻地块"),
                ("黄昏", "blue/District", "与白天共用全景网格"),
            ],
        ),
    )
if (folder / "qa/UrbanNorth.png").exists():
    photos["sky"] = {"article": "https://doi.org/10.6084/m9.figshare.28906499.v3"}
    chapters.insert(
        4,
        (
            "远处的下沙",
            "sky",
            "校界外另有 668 个估算体块，用于补全四向背景。来自 3D-GloBFP 的候选范围中，852 对可与 OSM 数据对照的建筑中心相差中位数为 3.42 米。这是两套资料的差异。实际位置和高度仍有不确定性。",
            "这些体块单放在 13 号集合，无楼名，与校界相距至少 99 米。德胜快速路按 OSM 分向中心线布置，桥面、灯具、桥墩和外围树木为推断。城市范围仍有空白。原始依据与筛选见 data/metadata/horizon-29.json。",
            [
                ("北", "qa/UrbanNorth", "生活区、演播楼与远景"),
                ("西", "qa/HorizonWest", "西侧建筑分布"),
                ("南", "qa/HorizonSouth", "教学区向校外眺望"),
                ("东", "qa/UrbanEast", "东侧街区"),
            ],
        ),
    )
if (folder / "qa/SlowLane.png").exists():
    chapters.insert(
        3,
        (
            "学林街 · 两排树冠",
            "wenyi",
            "生活区与教学区之间的学林街有蓝色慢行面、深色树带和斑马线。本机 0203 西段连续六个树池在假设路面上的投影间距约 5.6 至 7.7 米，作为树列疏密的参考。页面链接为学校生活区报道，原始航拍仅在本机对照。",
            "东西方向和六个交叉口接入地图路网。断面宽度、过街位置、树种、灯具和东段补全为推断。场景侧栏可切换这批行道树的夏秋叶色。",
            [
                ("树冠", "cloud/Autumn", "生活区南侧，背后为宿舍"),
                ("慢行道", "qa/SlowLane", "分隔带与树池"),
                ("逆向", "qa/AutumnBack", "向东回看"),
                ("穿行", "qa/Shopside", "人行步道"),
                ("交叉口", "qa/Crosswalk", "步行高度"),
                ("雨后", "blue/LeafStreet", "同路面和树冠"),
            ],
        ),
    )
if (folder / "qa/Drying.png").exists():
    chapters.insert(
        3,
        (
            "文一苑 · 4K 影像里的两种窗带",
            "wenyi",
            "本机 0203 可见南排坡瓦、露天排架和深浅分色。宿舍 4 南设七组，两侧白框与窄窗成对。宿舍 2 设六组，低层店面上方有五排窗。宿舍 32 的中下部有杏黄色窗间墙，上部留白。",
            "下方有与两张原尺寸局部同机位的实渲和读点差值。白墙、浅黄和浅杏为相对色，影像没有色卡。背面、首层、屋顶设备和未拍到的楼栋仍属推断。",
            [
                ("楼间", "cloud/NorthStreet", "阴天对照，檐角与端部色带"),
                ("宿舍 2", "cloud/Rank2", "五层窗与店面"),
                ("窗台", "qa/Drying", "机架、护栏、晾衣和开扇"),
                ("排架", "qa/Overtile", "双坡山墙、横梁与斜撑"),
                ("侧面", "qa/Wing4", "侧向外挑小阳台"),
                ("高层", "cloud/Tower32", "白框和局部黄色墙面"),
            ],
        ),
    )
if (folder / "qa/NorthNotch.png").exists():
    chapters.insert(
        4,
        (
            "图书馆 · 从题字绕到北窗",
            "wenyi",
            "将本机视频的 42 个重叠视角作相对重建，用两翼总宽度定标。沿弧墙逐字放置图书馆三个字。东廊有蓝色栏杆，北面有两排并立的高墙和中间退进的采光面。",
            "宽约 45 米的塔楼和高约 57 米的南檐受多视角约束。西廊按东面及学校侧视照片推断。设备数量、背后管线与东侧下部通道仍有简化。",
            [
                ("门楣", "qa/Chiselled", "贴合弧墙的立体题字"),
                ("东廊", "qa/Librarian", "栏杆与检修廊"),
                ("北面", "qa/NorthNotch", "凹槽和窗列"),
                ("设备平台", "qa/RoofDeck", "北侧平台、机组及屋顶"),
            ],
        ),
    )
if (folder / "qa/LanTing.png").exists():
    chapters.insert(
        4,
        (
            "兰亭春晓",
            "16",
            "照片左下方可见林间小亭。以 OSM 亭榭轮廓为中心，建立攒尖屋面、翘角、木柱、坐凳和石基。沿地图小径将铺面、灌木和街具统一放在局部台地上。",
            "亭顶分面、檐下木构、花木种类和坡形含推断。台地相对高度暂取 4.32 米，尚无当地高程控制点。其余场地以相对平面为基准。",
            [
                ("兰亭", "qa/LanTing", "东侧步道近看屋檐"),
                ("上坡", "qa/HillPath", "西侧石径朝东"),
                ("亭下", "qa/Eaves", "屋顶背面与柱网"),
                ("全景", "reverse/LakeEast", "从东侧看湖岸与坡地"),
            ],
        ),
    )
    chapters.insert(
        5,
        (
            "问鼎 · 石刻与台阶",
            "19",
            "三处机位共同约束环池、石柱与台阶的尺度，台地由六处花坛分隔。铜环、柱面刻纹和器物纹样参考学校图库。"
            if (folder / "qa/Ring.png").exists()
            else "铜环下方的圆形装饰、朱砂色石柱、线刻和方形花台参考广场斜侧实拍。四座梯段和转角灌木组分开建模，台地细节在环绕视角下保持一致。",
            "纹样为手工几何简化，背面图案和踏步数量由可见面类推。四教入口、分层绿化、门前灯位和扶手仍是估计。",
            [
                ("东南", "qa/Forum", "立柱与种植台"),
                ("线刻", "qa/Carving", "器物与螺旋图案的近似"),
                ("四教", "qa/GardenSteps", "错层花台与台阶"),
                ("西北", "reverse/DingNW", "反向检查"),
            ],
        ),
    )
if (folder / "qa/Ring.png").exists():
    chapters.insert(
        6,
        (
            "问鼎 · 上岛与回望",
            "12",
            "沿八条地图中可识别的桥线重做桥面、桥边石墩和连接铺地。三根柱子共用半径约 4.6 米的圆，外阶半径约 14.2 米，柱顶离地约 19.7 米。",
            "实拍来自 2024 年 10 月和 11 月。尺寸由池岸比例估算。踏步数量、花钵、流水石带、夜间光色及照明强度含推断。",
            [
                ("全景", "qa/Crossings", "东西南北各两座短桥"),
                ("上阶", "qa/Mosaic", "曲线卵石带与弧形踏步"),
                ("环池", "qa/Basin", "从内圈朝东北看"),
                ("蓝调", "blue/StepsNorth", "天色变暗后的照明研究"),
            ],
        ),
    )
if (folder / "qa/Monolith.png").exists():
    chapters.insert(
        2,
        (
            "中心花坛 · 校名石",
            "3",
            "从两幅航拍中的轮廓和圆标估算石体的宽度和位置。地面照片用于描绘左肩、右上沿和红色中英文校名。石体以封闭的前后表面围成，外侧转折和石纹可环绕观察。",
            "正面宽约 8.1 米、露出高度约 2.1 米，厚度、石纹和花木推断。草坪外沿与地面照片仍有偏差。相机核对另见 Stone03。",
            [
                ("校名石", "qa/Monolith", "花丛后的正面轮廓"),
                ("斜看", "qa/RedInk", "随石面弯曲的红色字"),
                ("背面", "qa/ReverseRock", "朝向校门"),
                ("花坛", "qa/Parterre", "过厅外两片扇形绿地"),
            ],
        ),
    )
if (folder / "qa/LetterLine.png").exists():
    chapters.append(
        (
            "四教 · 墙上手书",
            "0",
            "根据原图可见的笔画中心、提按与字间空隙，在石墙投影平面上重构。十个字都是独立网格，安装在同一段东立面。",
            "中文为手工近似，未鉴定书写者和字体。金属厚度、固定点及反光属性为估计，画面中的临时展字及受遮挡的落款未制作。",
            [
                ("正视", "qa/LetterLine", "笔势和字距"),
                ("斜侧", "qa/LetterRake", "字面和折边厚度"),
                ("场景", "qa/HallType", "墙体和校徽"),
            ],
        )
    )
if (folder / "qa/Threshold.png").exists():
    chapters.insert(
        6,
        (
            "入校与课间",
            "6",
            "由校门走进广场，观察学生与入口、灯杆和共享单车的相对尺度。人物在铺装上连续运动，共享步态可在 Blender 中编辑。",
            "人物、服装、活动路线、车型、车辆停放密度均属艺术补充。运动仅模拟背景人群，未按个体或真实位置复刻。",
            [
                ("校门", "qa/Threshold", "穿过红色网架"),
                ("图书馆", "qa/Interval", "阶前空地"),
                ("课间", "qa/Between", "人物和台阶的相对尺度"),
                ("停放区", "qa/Parked", "前后轮、车架与车筐"),
            ],
        ),
    )
extra = (folder / "qa/SwimInside.png").exists()
if extra:
    chapters.append(
        (
            "游泳健身中心与新宿舍",
            "pool",
            "校方报道确认 2022 年游泳健身中心启用。旧池中心和长轴用作位置参考。两个泳池依二手资料取 50 × 25 米、25 × 23 米。A1、A2 依据施工方资料建地上 13 层设计体量。",
            "泳馆外墙、采光、楼层布局、池岸和屋架均为推断。未核实新宿舍的竣工状态或外立面。OSM 两个轮廓按层数折算的总面积明显偏小，未擅自扩大。",
            [
                ("看台后方", "qa/Swim", "田径场和泳池馆的相对布局"),
                ("室内结构", "qa/SwimInside", "推定的屋架、采光窗和泳道"),
                ("北侧高层", "qa/Towers", "仅作体量预览，实际进度待核"),
            ],
        )
    )
    photos["pool"] = {"article": "https://www.hdu.edu.cn/news/2022/0606/c7517a240011/page.htm"}


current = int(v.removeprefix("xiasha")) >= 65
if current:
    from field_notes import plates, storyboard

    chapters[2:2] = plates(v, photos)


def render_chapter(i, row):
    title, idx, summary, limit, views = row
    assert 1 <= len(views) <= 6, title
    controls = ""
    pictures = ""
    for j, (label, path, caption) in enumerate(views):
        checked = "checked" if j == 0 else ""
        controls += f'<input class="v{j}" type="radio" id="b{i}-{j}" name="c{i}" {checked}><label for="b{i}-{j}">{label}</label>'
        pictures += f'<img class="v{j}" loading="lazy" decoding="async" src="{jpeg(path)}" alt="{caption}"><figcaption class="v{j}">{caption}</figcaption>'
    link = escape(photos[idx]["article"], quote=True)
    description = {
        "exam": "查看校方楼名及考场资料",
        "materials": "查看 Poly Haven 材质目录",
        "seven": "查看校方考务指引",
        "press": "查看商业街相关报道",
        "transport": "查看校方活动报道",
        "avenue": "查看校方周边交通报道",
        "youth": "查看校方迎新指引",
        "wenyi": "查看生活区背景原图所在报道",
        "pool": "查看校方启用报道",
        "sky": "查看 3D-GloBFP 2020 数据说明",
        "coach": "查看信远楼地图轮廓",
        "canteen": "查看学校食堂楼层指南",
        "guide21": "查看校方迎新指南及门牌照片",
        "media": "查看演播楼建设方记录",
        "identity": "查看校名校标规范",
    }.get(idx) or (f"查看校方照片 {int(idx):02d}" if idx.isdigit() else "查看来源页面")
    return f'<section id="s{i}"><figure>{controls}{pictures}</figure><aside><div class="tag">FIELD NOTE　/　{i:02d}</div><h2>{title}</h2><p>{summary}</p><p>{limit}</p><a href="{link}" target="_blank" rel="noopener noreferrer">{description} ↗</a></aside></section>'


def strip(items):
    return "".join(
        f'<div><img src="{jpeg(k)}" alt="{tag}"><span>{tag}</span></div>' for k, tag in items
    )


html = Path("docs/report.html").read_text().replace("@HERO@", jpeg("after/CoverLow"))
html = html.replace("@NAV@", "".join(f'<a href="#s{i}">{r[0]}</a>' for i, r in enumerate(chapters, 1)))
html = html.replace("@CHAPTERS@", "".join(render_chapter(i, r) for i, r in enumerate(chapters, 1)))
html = html.replace(
    "@WEATHER@",
    strip(
        [
            (f"weather/{i:05d}", k)
            for i, k in enumerate(
                ["清晨", "晴天", "阴天", "雨天", "雨后", "黄昏", "蓝调", "夜间"], 1001
            )
        ]
    ),
)
html = html.replace(
    "@WALK@",
    strip(
        [
            (f"{d}/{f:05d}", f"{name}　{f}")
            for name, d, frames in [
                ("东线", "walk", [1101, 6980, 13000, 23200]),
                ("西线", "explore", [36300, 39800, 46410, 47716]),
            ]
            for f in frames
        ]
    ),
)
assert "@CHAPTERS@" not in html and 'src="http' not in html
html = html.replace("XIASHA　08", "XIASHA　" + escape(v.removeprefix("xiasha")))
if extra:
    html = html.replace("94 个校内轮廓", "94 个校内轮廓与推定泳馆").replace(
        "74 个按类型估计", "72 个按类型估计，2 个采用设计层数"
    )
    html = html.replace("所有楼栋为外观模型", "多数楼栋只复原外观")
appendix = block(v, photos, jpeg)
if appendix:
    html = html.replace("</style>", styles + "</style>").replace(
        "</nav>", '<a href="#calibration">实拍机位与误差</a></nav>'
    )
    html = html.replace("17 个按照片比例估计", "16 个按照片比例估计，图书馆按报道与照片校准")
    html = html.replace("模型主体参数 46.2 米", "模型南檐约 51.57 米，裙楼约 12.38 米").replace(
        "弧形主立面沿分段切线布窗。", "弧面石材设实体窗洞、圆窗回口和内凹栏杆。"
    )
    html = html.replace("校方原图通过链接单独查看", "原始照片通过链接单独查看")
    if (folder / "registration/Arena26.png").exists():
        html = html.replace(
            "主馆采用多层回转体、外柱、上挑索塔和门厅台阶。",
            "根据两张东区门照片调整外檐、塔尖、门厅和阶梯。右侧玻璃井来自近期照片。",
        )
    if (folder / "qa/NorthNotch.png").exists():
        html = (
            html.replace(
                "模型南檐约 51.57 米，裙楼约 12.38 米", "模型南檐约 57.2 米，裙楼女儿墙约 15.9 米"
            )
            .replace("背面开窗和裙房屋顶细节待核。", "北侧窗列、两翼与设备位置由 2024 年影像推断。")
            .replace("图书馆题字按三张实拍手绘近似轮廓", "图书馆题字按 4K 正面画面与侧面照片重绘")
            .replace("背面窗带与裙房", "双翼竖窗与裙房")
        )
    if current:
        review = json.loads(Path(f"data/metadata/{v}-explore-reproject.json").read_text())
        a, b = [review[k]["review_median_px"] for k in ("Gateway02", "Gateway06")]
        html = (
            html.replace("2026 年 12 月 13 日", "2026 年 12 月 15 日")
            .replace("13 个镜头", "21 个镜头")
            .replace("天空来自两幅", "天空来自四幅")
        )
        start = html.index("<p>按校方两张航拍")
        end = html.index("</p>", start)
        html = (
            html[:start]
            + f"<p>附录列出 {len(review)} 个校准机位。先用一组特征拟合镜头，再比较其他检查点。南门两张航拍在对应图幅上的中位差为 {a:.2f} 和 {b:.2f} 像素。部分照片参与了模型修订，误差反映当前投影的贴合程度。裁剪范围、镜头畸变和读点都会影响结果。"
            + html[end:]
        )
        start = html.index("<p>校内仅 3 个建筑")
        end = html.index("</p>", start)
        html = (
            html[:start]
            + "<p>教学区、文一苑、东侧研究生区分别采用 34、53 和 7 个地图轮廓，含附楼和连廊。基础选区只有 3 个建筑带层数标签。各栋高度由实拍、公开楼层信息与分区估计约束。32 号宿舍采用 18 层候选，地图标注为 21 层。需要竣工资料来区分不同口径。尚未取得可核对的高精度 DTM 或现场点云。"
            + html[end:]
        )
        html = html.replace(
            "时间跨度从 2017 年发布的照片到较新的校方材料",
            "参考材料包括旧图库、2024 年视频和近期校方资料",
        )
        html = html.replace("校徽依照 2026 年安装后的状态", "校徽参照校方近期画面")
        html = html.replace(
            "四教入口、分层绿化、门前灯位和扶手仍是估计", "花木位置、门前灯位和扶手仍有估计"
        )
        html = html.replace("</nav>", '<a href="#story">21 镜分镜表</a></nav>')
        html = html.replace("<footer>", storyboard(v, jpeg) + "<footer>")
        html = html.replace(
            "非官方项目。",
            '<a href="https://doi.org/10.6084/m9.figshare.28906499.v3">Che 等 · 3D-GloBFP</a> · CC BY 4.0，按轮廓筛查并推定部分高度。非官方项目。',
        )
    html = html.replace("<footer>", appendix + "<footer>")
    # Only create the separate local comparison if all source photographs are available.
    try:
        private = block(v, photos, jpeg, local=True)
    except FileNotFoundError:
        private = None
    if private:
        head = html.partition('<main id="top">')[0]
        Path(f"output/HDU-inspect-{v}.html").write_text(
            head
            + '<main id="top"><header><div class="tag">HDU THROUGH THE LENS　／　'
            + escape(v.upper())
            + "</div><h1>实拍与三维校准</h1></header>"
            + private
            + '<footer>内部对照 · © OpenStreetMap contributors · ODbL · Poly Haven CC0 · Che 等，3D-GloBFP CC BY 4.0 · 参考图版权归各自作者所有　<a href="#top">返回页首</a></footer></main></html>'
        )
out.write_text(html)
print(out, html.count("data:image/jpeg;base64,"), "embedded renders")
