"""Make the portable review and the on-machine photographic light table.

All pictures are from the saved scene or its finished movie. The second HTML
reads photographs by relative path. Nothing here fetches or reposts them.
"""

import argparse
import base64
import csv
import hashlib
import json
import re
import subprocess
import tempfile
from functools import lru_cache
from html import escape
from pathlib import Path
from statistics import median
from urllib.parse import quote

import ledger_notes
import route_reader
import shot_evidence
from campus_edit import BEAT, FIRST, FPS, LAUNCH, TOTAL, edit, pose, samples
from observatory import block, names, styles
from PIL import Image
from revisions import apply
from site_data import fitted, polygons, read
from sky_visit import check_tour, tour_files
from studies import models

META = Path("data/metadata")
OUT = Path("output")
SHEET = list(edit())


def itinerary(edition):
    if edition == 76:
        import axis_edit

        return list(axis_edit.edit()), axis_edit.pose
    return SHEET, pose


def record(stem):
    return json.loads((META / (stem + ".json")).read_text())


def digest(p):
    with p.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def picture(jpg):
    return "data:image/jpeg;base64," + base64.b64encode(jpg).decode("ascii")


@lru_cache(maxsize=384)
def jpeg(path, width=None):
    src = Path(path)
    assert src.is_file() and src.suffix == ".png" and not src.is_symlink()
    with Image.open(src) as im:
        w, h = im.size
        assert im.mode in {"RGB", "RGBA"}
        im.verify()
    filters = ["-vf", f"scale={width}:-2:flags=lanczos"] if width and width < w else []
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-i",
            src,
            "-filter_threads",
            "1",
            *filters,
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-c:v",
            "mjpeg",
            "-threads",
            "1",
            "-q:v",
            "3",
            "-",
        ]
    )
    assert raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9"), (path, w, h)
    return picture(raw)


def frames_from_movie(info):
    """Use frames decoded from the actual highest-resolution export, in display order."""
    src = Path(info["video"])
    assert digest(src) == info["sha256"] and info["decoded"] == TOTAL
    keys = sorted(
        set(samples())
        | {57178, 57220, 57274, 57338, 57685, LAUNCH, 57708, 57727, 57894}
        | ({57161, 57213, 57237, 57280} if info["revision"] == "xiasha76" else set())
    )
    condition = "+".join(f"eq(n\\,{k - FIRST})" for k in keys)
    with tempfile.TemporaryDirectory(prefix="sky-frames-") as directory:
        tmp = Path(directory)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-threads",
                "4",
                "-i",
                src,
                "-an",
                "-filter_threads",
                "2",
                "-vf",
                f"select={condition},scale=1024:576:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt601:out_range=full",
                "-fps_mode",
                "vfr",
                "-c:v",
                "mjpeg",
                "-q:v",
                "2",
                "-threads",
                "2",
                tmp / "%03d.jpg",
            ],
            check=True,
        )
        files = sorted(tmp.glob("*.jpg"))
        assert len(files) == len(keys)
        return {i: picture(f.read_bytes()) for i, f in zip(keys, files, strict=True)}


def curve(points):
    return "M" + " ".join(f"{x:.1f},{-y:.1f}" for x, y, *_ in points)


def rings(shape):
    return " ".join(
        curve(r.coords) + "Z"
        for p in polygons(shape)
        for r in (p.exterior, *p.interiors)
    )


def diagram(v, edition):
    """North-up diagram in scene metres. No geographic tile requests or image underlay."""
    items = list(read())
    site = next(f.g for f in items if f.uid == "r9347156")
    blocks = fitted(items)
    apply(blocks, edition)
    with (META / f"buildings-{v}.csv").open() as stream:
        ledger = {r["osm"]: r for r in csv.DictReader(stream) if r["parcel"] != "周边"}
    assert len(ledger) == 94
    legend = ledger_notes.legend(ledger, edition)
    body = [f'<path class="parcel" d="{rings(site)}"/>']
    for f in items:
        if (
            f["natural"] == "water"
            and f.g.geom_type in ("Polygon", "MultiPolygon")
            and site.intersects(f.g)
        ):
            body.append(f'<path class="pond" d="{rings(f.g)}"/>')
        if f["highway"] and f.g.geom_type == "LineString" and site.intersects(f.g):
            body.append(f'<path class="lane" d="{curve(f.g.simplify(0.65).coords)}"/>')
    towers, east = [], []
    types = {"link": "连廊", "service": "附属建筑", "dorm": "宿舍", "shelter": "棚亭"}
    for f, t in blocks:
        if t["building_type"] == "context":
            continue
        q = ledger.pop(f.uid)
        label = q["label"] or types[q["building_type"]]
        title = f"{q['parcel']} · {label}"
        annotation = q["status"] or "层数和高度含估计"
        evidence = ledger_notes.annotation(q, names)
        desc = escape(
            f"{title} · {q['storeys']} 层 · 模型高 {q['height_m']} m · {annotation}　({f.uid})"
        )
        group = east if q["parcel"] == "东侧研究生区" else towers
        group.append(
            f'<path class="building" id="block-{f.uid}" d="{rings(f.g)}" data-label="{escape(title)}" data-desc="{desc}" {evidence}><title>{desc}</title></path>'
        )
    assert not ledger and len(east) == 7 and len(towers) == 87
    body = ['<g id="campusGround">', *body, *towers, '</g>']
    for sub, style in (("walk", "eastwalk"), ("west-walk", "westwalk")):
        rec = json.loads(Path(f"scratch/{v}-{sub}.json").read_text())
        pts = [row[1] for row in rec["route"]]
        body.append(f'<path class="{style}" d="{curve(pts)}"/>')
    small = (
        '<svg viewBox="2037 -804 170 183" role="img" aria-label="东侧研究生区单独放大">'
        + "".join(east)
        + "</svg>"
    )
    planned, camera = itinerary(edition)
    for k, shot in enumerate(planned, 1):
        a, b = shot["first"], shot["last"]
        pts = [camera(shot, i)[0] for i in [*range(a, b, 3), b]]
        x, y, _ = pts[-1]
        body.append(
            f'<g class="path" id="route{k:02}"><path d="{curve(pts)}"/><circle cx="{x:.2f}" cy="{-y:.2f}" r="9"/></g>'
        )
    return (
        '<svg class="plan" viewBox="-457 -940 955 1090" role="img" aria-label="教学区与文一苑，指向楼体查阅估计层数。">'
        + "".join(body)
        + '<path d="M316 -830v-46m-9 14 9-17 9 17M318 -767h100m-100 -6v12m100 -12v12" stroke="currentColor" stroke-width="3" fill="none"/>'
        '<text x="306" y="-894">北</text><text x="333" y="-779">100 m</text></svg>'
        '<div class="inset">' + small + "<small>东侧研究生区<br>单独放大</small></div>",
        legend,
    )


def label_time(f):
    t = (f - FIRST) / FPS
    return f"{int(t // 60):02}:{int(t % 60):02}.{int(t % 1 * 10)}"


def storyboard(shots, images, photos, local, draft, *, edition=72):
    tabs = []
    frames = []
    for k, s in enumerate(shots, 1):
        a, b = s["first"], s["last"]
        assert (a - FIRST) % BEAT == 0 and b - a + 1 == s["beats"] * BEAT
        name = s["name"].split()[0]
        title = escape(s["section"])
        tabs.append(
            f'<button type="button" id="D{k:02}" data-id="{k:02}" data-start="{(a - FIRST) / FPS:g}" data-end="{(b + 1 - FIRST) / FPS:g}" aria-pressed="false"><i>{label_time(a)}</i><span>{title}</span><b>{name}</b></button>'
        )
        pictures = "".join(
            f'<figure><img loading="lazy" width="1024" height="576" src="{images[i]}" alt="{title}，{tag}"><figcaption>{tag}　{label_time(i)}　/　{i}</figcaption></figure>'
            for i, tag in zip(*shot_evidence.moments(s, edition, draft), strict=True)
        )
        frames.append(
            f'<section class="shot" id="shot{k:02}"{"" if k == 1 else " hidden"}><h3>{name}　{title}</h3>'
            f'<p class="meta">{s["lens"]} mm　·　{s["beats"]} 拍　·　{(b - a + 1) / FPS:g} s　·　{float(s["distance_m"]):.1f} m　·　{a}–{b}</p>'
            f'<div class="triptych">{pictures}</div>'
            f'{shot_evidence.note(s, photos, local, draft, edition=edition)}</section>'
        )
    return "".join(tabs), "".join(frames)


def recognition(v, base, *, draft=False):
    """Keep the observed failures visible, tied to the exact views we queried."""
    if v not in {"xiasha72", "xiasha74", "xiasha76"}:
        return ""
    if draft and not (META / f"{v}-retrieval.json").is_file():
        return ""
    info = record(v + "-retrieval")
    evidence = info["editions"][v[6:]]
    for script, h in info["scripts"].items():
        assert digest(Path("scripts") / (script + ".py")) == h
    for group, directory in (("registered", "registration"), ("other_angles", "reverse")):
        for key, row in evidence[group].items():
            assert digest(base / directory / (key + ".png")) == row["sha256"]
    stat = evidence["summary"]
    same, whole, other = stat["grid"], stat["cls"], stat["other_angles"]
    assert same["n"] == whole["n"] == len(evidence["registered"]) == len(names)
    assert other["n"] == len(evidence["other_angles"])
    angles = {
        "Alley": ("问鼎广场近地", "ForumEast"),
        "LakeEast": ("月雅湖东岸看南门", "Gateway17"),
        "Wenyi": ("文一苑远眺", "Wenyi4S"),
        "DormHigh": ("宿舍高层", "Wenyi32"),
        "GateBack": ("从校内看门塔", "Gateway06"),
        "GateSide": ("南门侧面", "Gateway04"),
        "LibraryBack": ("图书馆北侧", "StacksRear"),
        "LibrarySide": ("图书馆东侧", "StacksEast"),
        "DingNW": ("问鼎广场西北角", "ForumNorth"),
        "DingEast": ("问鼎广场东侧", "ForumEast"),
        "GymBack": ("体育馆北侧", "Arena07"),
        "GymSide": ("体育馆侧面", "Arena26"),
        "Faculties": ("教研楼群", "LabsStudy"),
        "East": ("教学区东侧", "ParapetStudy"),
    }
    assert angles.keys() == evidence["other_angles"].keys()
    misses = {
        k: item for k, item in angles.items()
        if evidence["other_angles"][k]["cls"]["rank"] > 5
    }
    caption = "以下四处均未进入前五。" if len(misses) == 4 else (
        f"下列 {len(misses)} 处未进入前五。" if misses else ""
    )
    plates = []
    for key, (label, related) in misses.items():
        rank = evidence["other_angles"][key]["cls"]["rank"]
        image = jpeg(base / "reverse" / (key + ".png"), 768)
        plates.append(
            f'<figure><img loading="lazy" src="{image}" alt="{label}的反向试拍">'
            f'<figcaption>{label}　/　第 {rank} 位<br>'
            f'<a href="#cam-{related}">相关机位 · {escape(names[related])} ↓</a>'
            "</figcaption></figure>"
        )
    return (
        '<details id="angles"><summary>换个角度，还能找到同一处校园吗？</summary>'
        f'<p>用 DINOv2 在 {info["reference_file_count"]} 份实拍图像中查找最接近的画面。'
        f'{same["n"]} 组已配准机位按对应区域比较，有 {same["first"]} 组的原图排第一。'
        f'改用整图特征时有 {whole["first"]} 组排第一，{whole["first5"]} 组排进前五。</p>'
        f'<p>另取 {other["n"]} 个不同角度，用整图特征查找属于同一楼群的任一资料图。'
        f'{other["first"]} 个排第一，{other["first5"]} 个进入前五。{caption}</p>'
        f'<div class="four">{"".join(plates)}</div>'
        '<p>文一苑远景的树冠、屋面和背面窗带，湖东岸的遮挡与倒影还需补充实拍。'
        '部分照片来自同一段影像，也参与过建模。构图、牌匾、天空和中心裁切都会影响排序。'
        '这项检索只用来寻找复查位置，无法替代熟悉校园的观众盲认或实地测量。</p>'
        f'<a href="../data/metadata/{v}-retrieval.json">查看全部排序记录</a></details>'
    )


def gallery(items):
    return "".join(
        f'<figure><img loading="lazy" width="992" height="558" src="{src}" alt="{escape(caption)}"><figcaption>{escape(caption)}</figcaption></figure>'
        for src, caption in items
    )


def projection_notes(v, info):
    """Tie the review to the decoded master, including hard-to-align material."""
    signal = record(v + "-signal")
    change = record(v + "-stability")
    job = record(v + "-production")
    pair = record(v + "-matched")
    detail = record(v + "-detail")
    assert detail["frames_sha256"] == info["frames_sha256"]
    assert detail["wh"] == pair["wh"]
    edges = detail["summary"]
    assert edges["interior_frames"] == TOTAL - 2 * len(SHEET)
    assert edges["max_abs_change"] <= 7
    assert signal["sha256"] == info["sha256"]
    assert pair["spec_sha256"] == info["spec_sha256"] == job["spec_sha256"]
    assert pair["frames_sha256"] == info["frames_sha256"] == job["frames_sha256"]
    assert pair["wh"] == [job["width"], job["height"]]
    assert pair["summary"]["triples"] == TOTAL - 2 * len(SHEET)
    assert job["scene_sha256"] == info["scene_sha256"]
    assert job["accepted"] == change["frames"] == TOTAL
    assert change["source"] == info["video"]
    assert change["trim_frames"] == [0, 0]
    levels = signal["levels"]
    assert levels["frames"] == len(levels["sequence"]) == TOTAL
    assert [row["frame"] for row in levels["sequence"]] == list(
        range(FIRST, FIRST + TOTAL)
    )
    assert len(levels["shots"]) == len(SHEET)

    def goto(frame, caption):
        title = f"在看片版暂停到三维第 {frame} 帧，片内 {(frame - FIRST) / FPS:.3f} 秒"
        return f'<button class="framejump" type="button" data-frame="{frame}" title="{title}">{caption}</button>'

    def cell(stat, percent=False):
        if stat["max"] == 0:
            return "0%" if percent else "0"
        value = f"{stat['max']:.3f}%" if percent else str(stat["max"])
        if percent and stat["max"] < 0.001:
            value = "&lt;0.001%"
        return goto(stat["frame"], value)

    rows = []
    for i, (s, quality, shot, proof, tracks) in enumerate(
        zip(
            itinerary(int(v[6:]))[0],
            change["shots"],
            job["shots"],
            info["post"],
            pair["shots"],
            strict=True,
        ),
        1,
    ):
        assert s["name"] == shot["name"] == quality["name"] == proof["name"]
        assert quality["frames"] == shot["frames"] == proof["frames"]
        assert (
            tracks["name"] == s["name"]
            and tracks["receipt_sha256"] == proof["receipt_sha256"]
        )
        assert tracks["triples"] == quality["frames"] - 2
        native = tracks["medians"]
        st = quality["median"]
        assert sum(q["shot"] == s["name"] for q in signal["observations"]) >= 3
        tone = levels["shots"][i - 1]
        assert (tone["name"], tone["first"], tone["last"]) == (
            s["name"],
            s["first"],
            s["last"],
        )
        dark = cell(tone["below_6_pct"], True)
        high = cell(tone["above_249_pct"], True)
        shade = cell(tone["dark_cells"])
        sun = cell(tone["bright_cells"])
        pulse = goto(tone["pulse"]["frame"], format(tone["pulse"]["excursion"], ".3f"))
        peak = quality["worst"]["frame"] + FIRST - 1
        assert s["first"] < peak < s["last"]
        rows.append(
            f'<tr><th scope="row"><a href="#D{i:02}">{escape(s["name"][:3])} · {escape(s["section"])}</a></th>'
            f"<td>{shot['samples']}</td><td>{100 * tracks['matched'] / tracks['grid']:.1f}%</td>"
            f"<td>{native['raw']['p95']:.2f} → {native['post']['p95']:.2f}</td>"
            f"<td>{100 * st['coverage']:.1f}%</td>"
            f"<td>{st['p95']:.2f}</td><td>{st['hot']:.3f}%</td>"
            f"<td>{goto(peak, str(peak))}</td><td>{dark}</td><td>{high}</td>"
            f"<td>{shade}</td><td>{sun}</td><td>{pulse}</td></tr>"
        )
    ww, hh = change["wh"]
    paired = pair["summary"]
    native = "4K" if info["width"] == 3840 else str(info["height"]) + "p"
    return (
        '<details class="measure" id="levels"><summary>逐镜检查亮度和帧间变化</summary>'
        f"<p><strong>原尺寸 PNG</strong>　共有 {paired['triples']:,} 组三帧，"
        f"{paired['valid_triples']:,} 组能跟踪到合格样本。每隔 48 像素布一个点，"
        "在原始序列上用金字塔 Lucas–Kanade 双向跟踪。用相同位置比较降噪前后 9 × 9 小块的平均亮度，"
        "看中间一帧相对前后均值偏离多少。表中列出通过筛选的点占比和每组三帧 P95 的中位数。"
        "运动和反光也会引起变化，点位无法覆盖的区域需另外查看。</p>"
        f"<p>逐像素核对时域处理前后的 PNG。每镜首尾文件完全相同，其他帧单通道平均绝对变化 "
        f"{edges['mean_abs_change']:.3f} 级，最大 {edges['max_abs_change']} 级。"
        "用 3 × 3 Sobel 算子在原始帧选取强边缘和中等边缘。处理后相同位置的梯度均方根分别为原来的 "
        f"{100 * edges['strong']['pooled']:.2f}% 和 {100 * edges['medium']['pooled']:.2f}%。"
        "这项比较反映轮廓对比度，细叶、发丝和反光还需逐帧看。</p>"
        f"<p><strong>成片</strong>　从 {TOTAL:,} 帧正片按剪点分组。将画面缩至 {ww} × {hh}，用双向光流对齐前后帧。"
        "只在相邻两帧接近的区域，计算中间帧与两侧平均值的亮度差。表内为各镜头的帧间中位数。"
        "覆盖率越低，越多区域无法判断。P95 使用 0–255 级，超过 5 级的比例最高时，记下对应的三维时间轴帧号。</p>"
        f"<p>另抽查 {signal['count']} 帧原尺寸视频的亮度通道，与编码前的 PNG 比较。"
        f"平均偏移 {signal['mean_bias']:+.3f} 级。另逐帧读取 {native} 亮度通道，极暗和极亮分别取低于 6 级和高于 249 级的面积占比。"
        "全图波动为画面平均亮度相对前后帧均值的绝对偏差。均列每镜最大值，跨剪点不计算波动。</p>"
        "<p>每帧划成 32 × 18 格，每格均匀取 225 点。若中间八成的亮度跨度不超过 5 个编码值，且这部分都低于 24 级或高于 231 级，"
        "分别计为平暗格或平亮格。各列显示最高格数，用来定位大片低反差区域。夜空、白色标线、遮挡和真实运动也会产生读数。</p>"
        f"<p><strong>点带下划线的数字</strong>可在 1080p 看片版中暂停到相应时刻。帧号与三维场景一致，最终细节请对照原生 {native}。</p>"
        '<div tabindex="0"><table><thead><tr><th>回到分镜</th><th>采样</th><th>跟踪点</th>'
        "<th>原尺寸 P95 前 → 后</th><th>成片覆盖率</th>"
        "<th>P95</th><th>超 5 级</th><th>重点复查帧</th><th>极暗</th><th>极亮</th>"
        "<th>平暗格</th><th>平亮格</th><th>全图波动</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"
        f'<p><a href="../data/metadata/{v}-signal.json">亮度原始记录</a>　'
        f'<a href="../data/metadata/{v}-matched.json">原尺寸逐镜对比</a>　'
        f'<a href="../data/metadata/{v}-detail.json">轮廓与纹理</a>　'
        f'<a href="../data/metadata/{v}-stability.json">帧间变化</a>　'
        f'<a href="../data/metadata/{v}-production.json">各批渲染记录</a></p></details>'
    )


def walk_links(v, explore_sha):
    """Use the daylight derivative only with the matching evaluated camera table."""
    from roam_film import optical_table, signature

    assert v == "xiasha74"
    page = OUT / f"HDU-walk-{v}.html"
    info = record(v + "-web")
    assert info["edition"] == v and info["frame"] == 57464
    assert info["scene_sha256"] == explore_sha
    assert info["paths_sha256"] == digest(META / f"{v}-positions.json")
    assert info["flight"]["frames"] == TOTAL
    assert info["flight"]["view_signature"] == signature(optical_table())
    assert not page.is_symlink() and page.stat().st_size == info["page_bytes"]
    assert digest(page) == info["page_sha256"]

    def link(title, key):
        if isinstance(key, int):
            assert FIRST <= key < FIRST + TOTAL
            key = f"frame-{key}"
        else:
            assert key in info["presets"]
        return (
            f'<a href="{page.name}#{key}" target="_blank" rel="noopener" '
            f'title="在新标签页打开白天的简化模型，{info["page_bytes"] / 2**20:.0f} MiB">'
            f"{title} ↗</a>"
        )

    def row(*items):
        return '<div class="actions visits">' + "".join(link(*p) for p in items) + "</div>"

    return {
        "TOUR": link("从南门步行", "ArrivalWalk"),
        "STUDY": (
            f'<p class="tourhint">从 {len(info["presets"])} 个起点步行或飞行。'
            "用鼠标拖动转头，按 WASD 移动，按 F 切换飞行。移动端可用触屏圆盘。"
            "网页模型的光照、季节和人物固定在第 57464 帧。</p>"
        )
        + row(
            ("登上图书馆台阶", "StepsWalk"),
            ("坐在树下", "StudySeat"),
            ("走进藤廊", "VineInside"),
            ("看东教学区", "EastGate"),
        ),
        "SNOW": "",
        "MARKS": row(("从越肩机位看跑道", 57727)),
        "LAKE": row(("到白天的月雅湖边走走", "Lake")),
    }


def visit_links(v, scene_sha, draft, *, explore_sha=None):
    sections = ("TOUR", "STUDY", "SNOW", "MARKS", "LAKE")
    if v == "xiasha74" and not draft:
        return walk_links(v, explore_sha)
    if draft or v != "xiasha72":
        return dict.fromkeys(sections, "")
    page, receipt = tour_files(v)
    if not page.exists() and not receipt.exists():
        return dict.fromkeys(sections, "")
    info = check_tour(v, scene_sha)

    def link(title, position=""):
        assert not position or position in info["plates"]
        anchor = "#" + position if position else ""
        return (
            f'<a href="{page.name}{anchor}" target="_blank" rel="noopener" '
            f'title="在新标签页打开离线全景，{page.stat().st_size / 2**20:.0f} MiB">'
            f"{title} ↗</a>"
        )

    def row(*items):
        return (
            '<div class="actions visits">' + "".join(link(*p) for p in items) + "</div>"
        )

    return {
        "TOUR": link("360° 漫游"),
        "STUDY": (
            f'<p class="tourhint">从 {len(info["views"])} 个固定位置环视校园。拖动转头，轻点画面隐藏控件。'
            "在同一站切换时刻，视线和缩放保持不变。</p>"
        )
        + row(
            ("坐在树下", "StudySeat"),
            ("走进藤廊", "VineGate"),
            ("看东教学区", "EastGate"),
        ),
        "SNOW": row(
            ("学林街的四季", "WinterAvenue-Winter"),
            ("图书馆晴雪对照", "WinterLibrary-Snow"),
        ),
        "MARKS": row(("在起跑线看四个动作", "TakeYourMarks-Set")),
        "LAKE": row(("在月雅湖等灯亮起", "Ripples-Blue")),
    }


def walking_pictures(base):
    images = []
    for side, points in route_reader.STILLS.items():
        folder = base if side == "east" else base / "explore"
        for f, label in points.items():
            image = jpeg(folder / f"{f:05}.png", 704)
            images.append(
                f'<img src="{image}" width="704" height="396" loading="lazy" '
                f'data-frame="{f}" data-side="{side}" alt="{escape(label)}" hidden>'
            )
    return "".join(images)


def film_player(url, *, walk=False):
    jump = (
        f'<a id="walkFromFrame" href="HDU-walk-xiasha74.html#frame-{FIRST}" '
        'target="_blank" rel="noopener" title="保持取景进入白天的简化模型，人物和天气固定">从本帧进入三维 ↗</a>'
        if walk
        else ""
    )
    return (
        '<div class="filmview">'
        f'<video id="film" controls playsinline preload="none" src="{url}" aria-label="逐光，1080p 看片版"></video>'
        '<aside id="cameraSide" hidden>'
        '<svg viewBox="-457 -940 955 1120" role="img" aria-label="正片镜头的水平位置和朝向，北向上">'
        '<use href="#campusGround"/><path id="liveRoute"/><use href="#pointerSymbol" id="plane"/></svg>'
        '<b id="liveLabel"></b><small id="liveNumbers"></small>'
        '<div class="numberCopy"><strong id="liveNumber"></strong> 帧　<button type="button" id="liveCopy">复制帧号</button></div>'
        '<button type="button" id="toGround">到最近的步行点 ↓</button></aside></div>'
        '<div class="filmcontrols"><button type="button" id="watch">播放选中镜头</button>'
        '<button type="button" id="neighbors">连看前后镜</button>'
        '<button type="button" id="full">从头播放全片</button>'
        '<button type="button" id="traceToggle" aria-controls="cameraSide" aria-pressed="false" hidden>显示相机方位</button></div>'
        f'<form id="seek" data-fps="{FPS}"><label for="index">三维帧号</label>'
        f'<input id="index" type="number" inputmode="numeric" step="1" min="{FIRST}" max="{FIRST + TOTAL - 1}" value="{FIRST}" required>'
        '<button type="submit">定位</button><button type="button" id="prevFrame">前一帧</button>'
        '<button type="button" id="nextFrame">后一帧</button>'
        f'<button type="button" id="readLevels">逐镜亮度表</button>{jump}</form>'
        '<p id="videoHint" role="status" hidden>当前浏览器无法播放这份 H.264 文件，请使用本地播放器或 Blender 剪辑工程。</p>'
    )


def assemble(v, width, *, draft=False, local=False):
    assert re.fullmatch("xiasha[0-9]+", v) and int(v[6:]) >= 71
    base = Path("renders") / v
    edition = int(v[6:])
    reg = record(v + "-explore-reproject")
    geom = record("geometry-" + v)
    audit = record(v + "-flight")
    cal = record(v + "-calendar")
    race = record(v + "-race")
    walk = record(v + "-explore-audit")
    west = record(v + "-explore-west-audit")
    life = record(v + "-explore-life")
    assert not (audit["issues"] or walk["issues"] or west["issues"] or life["issues"])
    assert geom == record("geometry-" + v + "-explore")
    assert digest(Path("scenes", v + ".blend")) == audit["scene_sha256"]
    with (META / "photos.tsv").open() as fp:
        photos = {row["index"]: row for row in csv.DictReader(fp, delimiter="\t")}
    sources = {
        k: c for grp in models(edition).values() for k, c in grp["cameras"].items()
    }
    assert len(reg) == len(sources) == 86 and set(sources) == set(reg)
    checks = sum(sources[n]["review_count"] for n in reg)
    residuals = sorted(
        (r["review_median_px"] / sources[n]["dimensions"][0] * 100, n)
        for n, r in reg.items()
    )
    worst = residuals[-1]
    sep = escape(names[worst[1]])
    shotpics = lambda j: jpeg(base / "sky-watch" / "edit" / f"{j}.png", 1024)
    seasons = (57178, 57206, 57276, 57338) if draft else (57178, 57220, 57274, 57338)
    if edition == 76:
        seasons = (57153, 57206, 57276, 57338) if draft else (57161, 57213, 57280, 57338)
    if draft:
        imgs = {
            i: shotpics(i)
            for i in set(samples()) | {*seasons, 57685, LAUNCH, 57708, 57727}
        }
        hero = imgs[(57825 + 57968) // 2]
        film = ""
        export = "联检用试帧 · 尚未合成"
        play = ""
    else:
        info = record(f"film-{v}-{width}")
        assert (
            info["revision"] == v and info["width"] == info["original_width"] == width
        )
        assert info["scene_sha256"] == audit["scene_sha256"] and info["no_graphics"]
        imgs = frames_from_movie(info)
        hero = jpeg(OUT / (v + "-sky") / "cover.png", 1920)
        film = quote(str(Path(info["video"]).relative_to(OUT)))
        playable = record(f"film-{v}-1920")
        assert digest(Path(playable["video"])) == playable["sha256"]
        url = quote(str(Path(playable["video"]).relative_to(OUT)))
        export = f"{width} × {info['height']}　·　24 fps　·　96 s"
        play = film_player(url, walk=edition == 74)
    tabs, frames = storyboard(audit["shots"], imgs, photos, local, draft, edition=edition)

    def view(stem):
        return jpeg(base / (stem + ".png"))

    def shots(section, rows):
        return gallery((view(section + "/" + name), caption) for name, caption in rows)

    sections = {
        "WEATHER": shots(
            "weather",
            [
                (f"{1001 + i:05}", f"{1001 + i}　{t}")
                for i, t in enumerate(
                    ("清晨", "晴天", "阴天", "雨中", "雨后", "黄昏", "蓝调", "夜景")
                )
            ],
        ),
        "CAMPUS": shots(
            "sky-watch/details",
            [
                ("GardenReaders", "图书馆前 · 林下阅读区"),
                ("StudySeat", "桌面、书本与背包"),
                ("VineRows", "文一苑 · 廊外双侧树列"),
                ("VineGate", "从树荫下看柱廊与长椅"),
                ("EastSchool", "东教学区 · 两翼与水渠"),
                ("EastFlight", "外侧踏步与转折扶手"),
                ("EastGate", "东教学区 · 连廊入口"),
                ("EastGateBack", "从另一侧看过楼通道"),
            ],
        ),
        "OPPOSITE": shots(
            "reverse",
            [
                ("GateBack", "校内回望南门"),
                ("LibraryBack", "图书馆北侧"),
                ("GymSide", "体育馆侧翼"),
                ("LakeEast", "从东岸望向月雅湖"),
            ],
        ),
        "WINDOWS": shots(
            "sky-watch/rooms",
            [
                ("SecondLights", "信义楼 · 南向开间"),
                ("SecondSashes", "上悬气窗和玻璃后方"),
            ],
        ),
        "WINTER": shots(
            "sky-watch/snow",
            [("SnowWake", "行人高度看路肩积雪"), ("SnowBranch", "枝头的覆雪与留白")],
        ),
        "CALENDAR": gallery(
            (imgs[i], f"{t}　/　{i}")
            for i, t in zip(
                seasons,
                ("春 · 初花", "夏 · 问天", "秋 · 读书园", "冬 · 图书馆")
                if edition == 76
                else ("春 · 抽绿", "夏 · 满荫", "秋 · 黄叶", "冬 · 初霁"),
                strict=True,
            )
        ),
        "RACE": gallery(
            (imgs[i], t)
            for i, t in zip(
                [57685, LAUNCH, 57708, 57727],
                ("预备", "蹬地", "加速", "越肩"),
                strict=True,
            )
        ),
        "TRACK": shots(
            "sky-watch/details",
            [
                ("TrackBend", "从内场看起跑直道与弯道"),
                ("StartBlock", "近看塑胶颗粒与跑道线"),
            ],
        ),
    }
    if not draft:
        sections["WINTERLIB"] = jpeg(OUT / (v + "-sky") / "winter-library.png", 1440)
    else:
        sections["WINTERLIB"] = view("sky-watch/snow/WinterLibrary")
    library = block(v, photos, view, local=local, show_rays=True)
    depths = [
        r["depth_delta_m"]
        for q in reg.values()
        for r in q["observations"]
        if r["role"] == "review"
    ]
    assert len(depths) == checks
    assert library.count('<section id="cam-') == len(reg)
    home = OUT / (
        f"HDU-{'inspect' if local else 'review'}-{v}"
        + ("-draft" if draft else "")
        + ".html"
    )
    plan, legend = diagram(v, edition)
    tracking = edition >= 72 and (not draft or (META / f"{v}-positions.json").is_file())
    explore_sha = None
    if tracking:
        explore_sha = digest(Path("scenes", v + "-explore.blend"))
        trace = route_reader.trace(v, explore_sha)
    numbers = dict(
        VERSION=v,
        HERO=hero,
        PLAN=plan,
        TRACES=trace if tracking else "null",
        TRACKSCRIPT=Path("docs/route_reader.js").read_text() if tracking else "",
        TRAILVIEWS=walking_pictures(base) if tracking else "",
        BASIS=legend,
        TABS=tabs,
        FRAMES=frames,
        PLAY=play,
        CREDITS="../audio/through-sky/CREDITS.txt" if draft else f"{v}-sky/CREDITS.txt",
        QUALITY="" if draft else projection_notes(v, info),
        EXPORT=export,
        TYPE=("本机实拍比对" if local else "三维校园 · 核对手册")
        + ("　试稿" if draft else ""),
        LINKS=(
            ""
            if draft
            else f'<a href="{film}">原尺寸正片 ↗</a><a href="{v}-sky/cover.png">4K 封面 ↗</a><a href="{v}-sky/winter-library.png">冬景 ↗</a><a href="{v}-sky/shots.csv">分镜表 ↗</a><a href="../scenes/{v}-cut.blend">剪辑工程 ↗</a>'
        ),
        STYLE=styles,
        LIBRARY=library,
        RECOGNITION=recognition(v, base, draft=draft),
        CAMERAS=len(reg),
        POINTS=checks,
        OCCLUDED=sum(d is not None and d < -2.5 for d in depths),
        MISSED=depths.count(None),
        MEDIAN=f"{median([x for x, _ in residuals]):.3f}",
        WORST=f"{worst[0]:.2f}",
        WORSTLINK=f'<a href="#cam-{worst[1]}">{sep}</a>',
        MESH=f"{geom['unique_meshes']:,}",
        INSTANCES=f"{geom['mesh_instances']:,}",
        VERTS=f"{geom['vertices']:,}",
        MATS=geom["materials"],
        LIGHTS=geom["lights"],
        WALK=f"{record('walk')['animated_length_m']:.0f}",
        WEST=f"{record('west')['animated_length_m']:.0f}",
        EASTEND=walk["walk_end"],
        WESTEND=west["walk_end"],
        JOURNEY="沿着连廊穿过树影，在学林街看完一年，再追上跑道里的第一步。",
        PASSAGE="学林街",
        TRANSIT=(
            "第 48 至 56 秒，前进的速度保持稳定，街道两边的树冠、光线和地面逐步换季。"
            "把时间轴停在 57178、57220、57274 或 57338 帧，可以换个角度看同一时刻的校园。"
        ),
        CROWN=(
            f"把枝条上表面和容易背风的路缘分开处理。学林街 {cal['tree_caps']} 棵树共用 "
            f"{cal['crown_keys']} 套树冠雪盖，枝上有 {cal['branch_lobes']:,} 处起伏。"
            f"{cal['flakes']:,} 颗飘雪与八片沿街积雪叠合，路面仍露出湿沥青。"
        ),
        SCOPE="这段是艺术化的季节延时。细密的积雪主要集中在学林街，其他区域的季节多由光色、叶色和表面材质表达。",
        SHOULDER=f"{race['min_shoulder_m'][0]:.3f}",
        STUDENTS=life["actors"],
        FINGERPRINT=audit["scene_sha256"],
        **visit_links(v, audit["scene_sha256"], draft, explore_sha=explore_sha),
        **sections,
    )
    template = Path("docs/sky_book.html").read_text()
    if edition == 76:
        from axis_notes import configure

        configure(numbers, cal, imgs, draft=draft)
    html = re.sub("@([A-Z]+)@", lambda m: str(numbers[m[1]]), template)
    assert not re.search("@[A-Z]+@", html)
    assert html.count('class="shotNote"') == len(SHEET)
    assert html.count('class="fieldPair"') == (len(SHEET) if local else 0)
    assert html.count("../references/") == (len(reg) + len(SHEET) if local else 0)
    assert "file:///" not in html and "/home/" not in html and 'src="http' not in html
    tmp = home.with_suffix(".part")
    tmp.write_text(html)
    tmp.replace(home)
    print(
        home,
        len(html),
        "characters",
        html.count("data:image/jpeg;base64,"),
        "figures",
        digest(home),
        flush=True,
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("version")
    args.add_argument("--width", type=int, default=3840)
    args.add_argument(
        "--draft",
        action="store_true",
        help="use actual QA frames from the requested version",
    )
    args.add_argument(
        "--inspect",
        action="store_true",
        help="also make an on-machine comparison with relative links to the photos",
    )
    opts = args.parse_args()
    assemble(opts.version, opts.width, draft=opts.draft)
    if opts.inspect:
        assemble(opts.version, opts.width, draft=opts.draft, local=True)
