"""A local photograph (or link) and a candid scope note for each film shot.

Images stay outside the repo and portable edition. Shot references describe
related locations, not solved matching views. See the separate camera studies.
"""

import json
from hashlib import file_digest
from html import escape
from pathlib import Path

from observatory import names
from PIL import Image

# Key, displayed sample within the triptych, source, related calibrated view,
# scope of the visual comparison. Do not infer surveyed coordinates from these.
REFERENCE = {
    "D01": (
        1,
        "observations/2",
        "Gateway02",
        "门塔在右，红色网架横跨两侧门柱，能沿中轴看到图书馆。片中改为晨光，路面湿度与远处雾气是光照设计。",
    ),
    "D02": (
        1,
        "observations/6",
        "Gateway06",
        "看砖塔、网架和校园的相对尺度。圆孔处的蓝白校徽另据 2026 年安装影像设置。旧照片里的空孔和新版校徽属于不同时期。",
    ),
    "D03": (
        2,
        "observations/3",
        "Stone03",
        "最后一帧掠过校名石。核对石身轮廓、题字和花坛位置。沟槽、红色颜料褪色、石材纹理与背面由模型补足。",
    ),
    "D04": (
        1,
        "survey/motion/0053_0705",
        "RillStudy",
        "看中轴的色带、两旁水渠与问鼎广场。实拍两侧的树冠更连续，片中近景能看见更多路面。",
    ),
    "D05": (
        1,
        "survey/motion/0070_0962",
        "XinyiStudy",
        "从斜上方看红砖与浅色窗带，片中贴近立面。核对进退关系与窗洞，室内纵深和顶层设备的数量仍有推断。",
    ),
    "D06": (
        1,
        "album/camp011",
        "StepsStudy",
        "两边都顺着浅渠的长边看。可以比对水面、压顶和岸边台阶。拍摄季节与渠内水位未经同步。",
    ),
    "D07": (
        1,
        "observations/19",
        "ForumEast",
        "检查三柱、铜环、水池和台阶的层次。柱面刻纹为近似，雕塑背后四教的格栅与周围花坛另在配准机位核对。",
    ),
    "D08": (
        0,
        "survey/motion/0056_0014",
        "LabsStudy",
        "高位资料能约束楼梯、屋顶与绿化边界。缺少与穿堂相同视线的实拍，柱间开口、灯具、售货机位置和人物按通行空间布置。",
    ),
    "D09": (
        1,
        "survey/motion/0057_0181",
        "ParapetStudy",
        "东教学区的方井、连桥和院落有多层遮挡。实拍的背景树群更密，屋面反射与前景设备也有差异。",
    ),
    "D10": (
        1,
        "album/camp049",
        "Library25",
        "校园相册提供林下长椅、树干间距与草本的造型参考。不能据此确认拍摄于图书馆前。读书园的桌组、学生位置与手上物品为场景设计。",
    ),
    "D11": (
        1,
        "field/library25",
        "Library25",
        "主楼弧面、圆窗、两翼草顶与入口后退可直接比照。阴影方向、前场停放的自行车数量和树篱疏密有差别，石材颜色未用色卡实测。",
    ),
    "D12": (
        1,
        "field/library26",
        "Library26",
        "看弧墙的石板尺度、凹进窗带和题字。手书按照片近似描绘，金属字厚度和边口依日光下的轮廓估计。",
    ),
    "D13": (
        1,
        "survey/motion/0203_1609",
        "",
        "图书馆背后画面一侧能看到学林街行道树与铺装。这个角度只约束西段。春夏秋冬在同一段飞行里演变，积雪参考校内其他雪景。",
    ),
    "D14": (
        1,
        "survey/study/0203_0014-detail",
        "Wenyi4S",
        "主要看文一苑南排的暖白墙、浅黄窗带、空调外机和坡檐。原始资料为航拍边缘局部，背面与被树遮住的底层约束较弱。",
    ),
    "D15": (
        1,
        "observations/13",
        "",
        "柱列与折梁参照校方照片。新增冬季实拍可见深灰短柱脚、分段石凳、廊外木平台与南侧步道。片中仍有近连续的木凳，两边树形相似，东端入口的台阶和高差没有完整表现。",
    ),
    "D16": (
        1,
        "field/arena26",
        "Arena26",
        "留意悬索、白色桅杆、屋檐和正面台阶。侧后方屋面细节不能只用这张正面照片判断。",
    ),
    "D17": (
        1,
        "album/camp005",
        "",
        "看红色弯道、白线与看台的关系。跑道颗粒、起跑器与运动员由三维场景生成。起跑姿势还参考赛事影像和短跑研究。",
    ),
    "D18": (
        1,
        "album/camp001",
        "Gateway17",
        "从湖面看门塔、网架与倒影。蓝调光色和波纹是摄影设计，水位、远窗开启和树影与实拍不完全对应。",
    ),
    "D19": (
        1,
        "observations/14",
        "ForumNorth",
        "从北侧回望广场与中轴。可检查场地比例。远处天际线综合了不同时期的建筑高度估计，夜间窗光分布为推断。",
    ),
    "D20": (
        1,
        "survey/motion/0028_0014",
        "ForumSouth",
        "对照夜色里三柱与顶环的受光关系。实拍为竖构图，片中低位绕过柱身。地灯位置、色温和光强均未实测。",
    ),
    "D21": (
        1,
        "album/camp020",
        "Entry23",
        "片尾从校园外侧看回门塔与桁架。照片记录早期圆孔，现有蓝白校徽另有安装依据。夜间照明与暖窗节奏为艺术处理。",
    ),
}


def source(key, photos):
    folder, name = key.rsplit("/", 1)
    if folder == "observations":
        row = photos[name]
        return "杭电图库 · " + row["title"], row["article"], None
    if folder == "album":
        rec = json.loads(Path("data/metadata/visual-album.json").read_text())[name]
        return "杭电招生网 · 历史相册", rec["articles"][0], rec["sha256"]
    if folder == "field":
        records = json.loads(Path("data/metadata/field.json").read_text())
        field = next(q for q in records if q["id"] == name)
        rights = " · CC BY-SA 4.0" if "CC BY-SA" in field["license"] else ""
        return (
            field["author"] + " · " + field["date"].split(" (")[0] + rights,
            field["article"],
            field["sha256"],
        )
    assert folder in ("survey/motion", "survey/study")
    month = "11" if name.startswith("02") else "10"
    return "本机影像 · 2024 年 " + month + " 月 · " + name, "", None


def moments(shot, edition, draft):
    first, last = shot["first"], shot["last"]
    if edition == 76 and shot["name"].startswith("D13 "):
        # The midpoint is already through the opening. Pair the real south
        # view with a clear view of the piers before crossing.
        return (first, 57206 if draft else 57213, last), ("入", "柱前", "出")
    return (first, (first + last) // 2, last), ("入", "中", "出")


def note(shot, photos, local, draft, *, edition=72):
    uid = shot["name"].split()[0]
    idx, key, related, description = REFERENCE[uid]
    if edition >= 74 and uid == "D09":
        description = (
            "看东教学区的天井、连桥和折角。东南一带按同期两段斜拍补入林带，"
            "没有改动教学楼轮廓。树位、林下空隙、背面屋顶的设备仍有推断。"
        )
    if edition >= 74 and uid == "D11":
        description = (
            "看弧面石缝、内收的圆窗、两根方柱与后退的门厅。两跑各 13 级台阶据斜视照片判断，"
            "级高、室内灯光和窗后陈设为估计。实拍与模型的树篱、停车数量和日照有差异。"
        )
    if edition == 76 and uid == "D13":
        idx, key, related = 1, "observations/12", "ForumSouth"
        description = (
            "从问鼎广场南侧看三根石柱、上方铜环及两翼教学楼。影片从偏西的位置切入，"
            "在浅水上方压低高度，穿过柱间后飞向读书园。水池边线和雕刻有简化，"
            "开花、变色及落雪时间为艺术设计。图书馆正面机位可用来核对圆窗和两翼。"
        )
    if edition >= 73 and uid == "D15":
        description = (
            "本版按校方照片和五个冬季视角改用分段石凳、折梁、深色柱脚与木平台。"
            "南面从木路接入，北面可见高树和桌席。入口高差、弯廊转折、桌数与树位仍是推断。"
        )
    frame = moments(shot, edition, draft)[0][idx]
    credit, href, expected = source(key, photos)
    title = escape(credit)
    if href:
        assert href.startswith("https://")
        title = f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">{title} ↗</a>'
    link = (
        f'<a href="#cam-{related}">看相关机位 · {escape(names[related])} ↓</a>'
        if related
        else ""
    )
    pair = ""
    if uid == "D13" and edition == 76:
        link += '<a href="#cam-Library25">图书馆正面 ↓</a><a href="#seasons">四季与降雪 ↓</a>'
    if uid == "D15" and edition == 76 and not draft:
        link += '<a href="HDU-walk-xiasha76.html#VineInside">进入廊内 ↗</a>'
        link += '<a href="HDU-walk-xiasha76.html#VineNorthEast">从东北面看藤廊 ↗</a>'
        if local and Path("output/HDU-field-xiasha73.html").is_file():
            link += '<a href="HDU-field-xiasha73.html#C">冬季实拍与第 73 版藤廊 ↗</a>'
    elif uid == "D15" and 73 <= edition < 76:
        view = "field" if local else "arbor"
        link += f'<a href="HDU-{view}-xiasha73.html#C">六个藤廊机位 ↗</a>'
    if edition == 74 and uid in ("D09", "D11", "D12"):
        plate = {"D09": "EastLine-sun", "D11": "StudySouth-sun", "D12": "BronzeHand-after"}[uid]
        link += f'<a href="HDU-library-xiasha74.html#{plate}">第 74 版建筑图册 ↗</a>'
    button = "取景依据和差异"
    if local:
        original = Path("references") / (key + ".jpg")
        assert original.is_file() and not original.is_symlink()
        assert original.resolve().is_relative_to(Path("references").resolve())
        if expected:
            with original.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == expected
        with Image.open(original) as im:
            im.verify()
        button = "并排看实拍与取景"
        which = "试拍" if draft else "正片"
        pair = (
            f'<div class="fieldPair" data-index="{idx}" data-frame="{frame}">'
            f'<figure><div class="photoTarget"></div><figcaption>实拍资料　/　{title}</figcaption></figure>'
            f'<figure><div class="filmTarget"></div><figcaption>{which}　/　第 {frame} 帧</figcaption></figure>'
            f'<template><img src="../{original.as_posix()}" alt="{escape(credit)}"></template></div>'
        )
        if edition == 72 and uid == "D15" and Path("output/HDU-vine-xiasha72.html").is_file():
            link += '<a href="HDU-vine-xiasha72.html">冬季藤廊 · 五张实拍与飞行方向 ↗</a>'
    else:
        title = f"<span>{title}</span>"
    return (
        f'<details class="shotNote"><summary>{button}</summary>{pair}'
        f"<p>{escape(description)}</p>"
        f'<div class="evidenceLinks">{"" if local else title}{link}</div></details>'
    )
