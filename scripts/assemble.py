"""Run with blender -b --factory-startup --python-exit-code 1 -P scripts/assemble.py -- ID."""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
name = sys.argv[sys.argv.index("--") + 1]
white = name.startswith("white")
out = root / "scenes" / f"{name}.blend"
if out.exists():
    raise FileExistsError(out)
out.parent.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = "HDU • Xiasha"
s["origin_wgs84"] = "120.33870 E 30.31255 N • +X east, +Y north • AEQD • local z=0, estimated grade"
s["source"] = "© OpenStreetMap contributors • ODbL • openstreetmap.org/copyright • see SOURCES.md"
s["revision"] = name
s.unit_settings.system = "METRIC"
s.render.engine = "CYCLES"
s.cycles.samples = 96
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
s.cycles.diffuse_bounces = 2
s.cycles.glossy_bounces = 3
s.cycles.sample_clamp_indirect = 6
s.render.resolution_x = 1920
s.render.resolution_y = 1080
s.render.resolution_percentage = 100
s.render.fps = 24
s.render.image_settings.file_format = "PNG"
s.render.filepath = "//../renders/" + name + "/"
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
groups = {}


def group(k):
    if k not in groups:
        g = bpy.data.collections.new(k)
        groups[k] = g
        s.collection.children.link(g)
    return groups[k]


def camera(title, p, target, lens):
    d = bpy.data.cameras.new(title)
    d.lens = lens
    d.clip_start = 0.065
    d.clip_end = 6500
    cam = bpy.data.objects.new(title, d)
    group("90 · Cameras").objects.link(cam)
    cam.location = p
    cam.rotation_euler = (Vector(target) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    return cam


def white_mat(key):
    if key not in whites:
        m = bpy.data.materials.new(key)
        c = {
            "road": (0.19, 0.225, 0.25),
            "lake": (0.1, 0.39, 0.54),
            "grass": (0.32, 0.42, 0.32),
            "context": (0.44, 0.43, 0.39),
            "track": (0.55, 0.29, 0.2),
            "court": (0.23, 0.35, 0.28),
        }.get(key, (0.82, 0.80, 0.74))
        m.diffuse_color = (*c, 1)
        if m.node_tree:
            m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*c, 1)
        whites[key] = m
    return whites[key]


whites = {}
if white:
    material = white_mat
    w = bpy.data.worlds.new("Day")
    w.color = (0.55, 0.64, 0.77)
    s.world = w
    light = bpy.data.lights.new("Morning", "SUN")
    light.energy = 3
    light.angle = 0.08
    sun = bpy.data.objects.new("Morning", light)
    group("80 · Sky").objects.link(sun)
    sun.rotation_euler = (0.5, -0.6, -0.3)
else:
    from shaders import material as standard
    from shaders import palette, world

    def material(key):
        if key in ("stackLinen", "stackTube"):
            from reading_light import make as book_surface

            return book_surface(key)
        if key.startswith("Wenyi · "):
            from vine_surface import make as pergola_finish

            return pergola_finish(key)
        if key in ("snowAir","snowSoft","snowPrint"):
            from powder import make

            return make(key)
        if key.endswith("Bark"):
            from cortex import make

            return make(key)
        if key.startswith("Campus · "):
            from student_style import make

            return make(key)
        if key in bpy.data.materials:
            return standard(key)
        if key in palette:
            m = standard(key)
            if s.get("edition", 0) >= 62:
                from playing import SURFACES, finish_pitch

                if key in SURFACES:
                    finish_pitch(m)
            return m
        from revetment import finish

        return finish(key, s.get("edition", 12))

    world(s, group)
src = np.load(root / "scratch" / f"{name}.npz", allow_pickle=False)
data = json.loads(src["manifest"].tobytes())
if data.get("edition"):
    s["edition"] = data["edition"]
    if s["edition"] >= 62 and not white:
        from playing import CHIPS

        palette.update(CHIPS)
if data.get("forum"):
    s["forum"] = data["forum"]
    s["still_frame"] = 215
if data.get("runners"):
    from race_actions import prepare

    prepare(s, src, data, group)
masters = {}
for k, (layer, title, props, mats) in enumerate(data["objects"]):
    v, i, off, f = (src[l + str(k)] for l in "viof")
    if data.get("edition", 0) >= 19 and layer == "MASTER" and title.startswith("Walker "):
        continue
    me = bpy.data.meshes.new(title)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(len(i))
    me.loops.foreach_set("vertex_index", i)
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", off)
    for m in mats:
        me.materials.append(material(m))
    me.polygons.foreach_set("material_index", f)
    if props.get("smooth_stem"):
        smooth=np.arange(len(f))<props["smooth_stem"]
        if props.get("curved_limb"):
            bark=[index for index,m in enumerate(mats) if m.endswith(("Bark","bark"))]
            smooth |= (np.diff(np.r_[off,len(i)])==4) & np.isin(f,bark)
        me.polygons.foreach_set("use_smooth",smooth)
    elif props.get("smooth_sprays"):
        me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool))
    elif props.get("smooth_shell"):
        # Every trim boundary has independent vertices in motor.py. Smooth the
        # curved grids only. Keep caps, hardware and polygonal tyres editable.
        fsize = np.diff(np.r_[off, len(i)])
        me.polygons.foreach_set("use_smooth", np.asarray(fsize == 4, dtype=bool))
    else:
        me.polygons.foreach_set("use_smooth", np.zeros(len(f), dtype=bool))
    me.update(calc_edges=True)
    if data.get("edition", 0) >= 43:
        from surfaces_install import attach_uv

        attach_uv(src, k, me, data)
    if me.validate(verbose=False):
        print("REPAIRED", title, flush=True)
    if layer == "MASTER":
        masters[title] = me
        continue
    o = bpy.data.objects.new(title, me)
    group(layer).objects.link(o)
    for a, b in props.items():
        o[a] = b
    if props.get("bevel"):
        mod = o.modifiers.new("Edge catch", "BEVEL")
        mod.width = props["bevel"]
        mod.segments = 2
        mod.limit_method = "ANGLE"
    # Keep world geometry fixed while making edit pivots local to each asset.
    pivot = (v.min(axis=0) + v.max(axis=0)) * 0.5
    if props.get("weather_effect")=="bank":
        pivot[2]=props["grade"]
    me.vertices.foreach_set("co", (v - pivot).ravel())
    o.location = pivot
for layer, source, p, scale, theta, props in data["instances"]:
    o = bpy.data.objects.new(source, masters[source])
    group(layer).objects.link(o)
    o.location = p
    o.rotation_euler.z = theta
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if props.get("lime_base") and not white:
        from vine_surface import whitewash

        whitewash(o)
    for a, b in props.items():
        o[a] = b
if beds := data.get("flower_beds"):
    assert len(groups[beds["bloom"]].objects) == beds["stalks"]
    for key in ("default", "bloom"):
        col = groups[beds[key]]
        col.hide_render = col.hide_viewport = key == "bloom"
        s["planting_" + key] = col.name
    s["sunflowers"] = False
if data.get("flag"):
    from fly import attach as flag

    flag(s, src, data)
if data.get("motions"):
    from stride import install as add_walkers

    add_walkers(s, src, data)
if data.get("visitors"):
    from attention import install as add_visitors

    add_visitors(s, src, data)
if data.get("runners"):
    from race_actions import install as add_team

    add_team(s, src, data)
if data.get("east_lights"):
    lamp=bpy.data.lights.new("North passage","AREA")
    lamp.shape="RECTANGLE"
    lamp.size=1.204
    lamp.size_y=.21
    lamp["day_power"]=lamp.energy=18.6
    lamp.color=(1.,.913,.805)
    for pos in data["east_lights"]:
        o=bpy.data.objects.new("北翼 · 灯盘",lamp)
        group("30j · 九至十二教 | East").objects.link(o)
        o.location=pos
if data.get("teaching_lights"):
    lamp = bpy.data.lights.new("Teaching gallery", "AREA")
    lamp.shape = "DISK"
    lamp.size = 0.297
    lamp.energy = 25.9
    lamp.color = (1, 0.929, 0.836)
    for p in data["teaching_lights"]:
        o = bpy.data.objects.new("穿堂 · 嵌灯", lamp)
        group("30d · 信博楼 | Xinbo").objects.link(o)
        o.location = p
if data.get("recess_lights"):
    lamp = bpy.data.lights.new("Porch disc", "AREA")
    lamp.shape = "DISK"
    lamp.size = 0.142
    lamp.energy = 9.87
    lamp.color = (1, 0.956, 0.877)
    for p in data["recess_lights"]:
        o = bpy.data.objects.new("门廊 · 吸顶灯", lamp)
        group("30b · 信达楼 | Xinda").objects.link(o)
        o.location = p
if data.get("edition", 0) >= 74:
    from reading_light import fittings

    fittings(s, group, data)
if data.get("lights"):
    lamp = bpy.data.lights.new("Walklight", "POINT")
    lamp.color = (1, 0.75, 0.47)
    lamp.shadow_soft_size = 0.55
    lamp.energy = 0
    for p in data["lights"]:
        bulb = bpy.data.objects.new("Path light", lamp)
        group("80 · Sky").objects.link(bulb)
        bulb.location = p
if data["text"]:
    font = bpy.data.fonts.load(str(root / "scratch/signs.otf"))
    brush = (
        bpy.data.fonts.load(str(root / "assets/props/FourthHallBrush.ttf"))
        if 16 <= data.get("edition", 0) <= 18
        else None
    )
    for layer, title, p, size, m, a, vertical in data["text"]:
        curve = bpy.data.curves.new(title, "FONT")
        curve.font = brush if brush and title == "前沿科学技术研究中心" else font
        curve.body = "\n".join(title) if vertical else title
        if vertical:
            curve.space_line = 1.32
        curve.size = size
        curve.extrude = 0.027
        curve.bevel_depth = 0.006
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.space_character = 1.17
        if brush and m == "pewter":
            curve.space_character = 1.076 if curve.font == brush else 0.99
            if data.get("edition", 0) >= 17 and curve.font != brush:
                curve.space_character = 1.066
                curve.space_word = 1.29
            curve.extrude = 0.048 if curve.font == brush else 0.039
            curve.bevel_depth = 0.0038 if curve.font == brush else 0.0019
        if data.get("edition", 0) >= 19 and m == "brushed":
            curve.space_character = 1.066
            curve.space_word = 1.265
            curve.extrude = 0.039
            curve.bevel_depth = 0.0029
        curve.materials.append(material(m))
        obj = bpy.data.objects.new(title, curve)
        group(layer).objects.link(obj)
        obj.location = p
        obj.rotation_euler = (math.pi / 2, 0, a)
s.camera = camera("Overview", (452, -723, 682), (0, 410, 0), 38)
if white:
    overhead = camera("Plan", (0, 425, 1500), (0, 425, 0), 40)
    overhead.data.type = "ORTHO"
    overhead.data.ortho_scale = 1920
else:
    from air import setup
    from cameras import stage

    if data.get("forecourt"):
        from natatorium import install

        install(s)
    if data.get("edition", 0) >= 43:
        from surfaces_install import install

        install(s, data, src)
    setup(s, group)
    if data.get("edition", 0) >= 56:
        import daylight

        daylight.install(s)
        daylight.foyer(s)
    if data.get("edition", 0) >= 60:
        import radiance

        radiance.install(s)
    if data.get("edition", 0) >= 70:
        import clear_day
        import seasons

        clear_day.install(s)
        seasons.install(s, data["xuelin_profile"])
        if data.get("wenyi_bays"):
            import vine_year

            vine_year.install(s, masters)
        if data["edition"] == 76:
            import axis_year

            axis_year.install(s)
        import powder
        powder.install(s,data["snow"],src)
    stage(s, camera, data)
    if data.get("edition", 0) >= 63:
        import cinema

        cinema.install(s, camera)
    if data.get("edition", 0) >= 67:
        import flight

        flight.install(s, camera)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.clip_end = 6500
        space.clip_start = 0.08
        space.overlay.show_overlays = False
        space.shading.color_type = "MATERIAL"
        space.region_3d.view_distance = 630
        space.region_3d.view_location = (0, 355, 10)
        space.region_3d.view_rotation = (Vector((0, 365, 5)) - Vector((220, -235, 390))).to_track_quat(
            "-Z", "Y"
        )
        space.region_3d.view_perspective = "CAMERA"
if not white:
    notes = bpy.data.texts.new("00 · 从这里开始 | Read me")
    notes.write("数字杭电 · 下沙校区重建研究\n")
    if s.get("edition", 0) >= 70:
        notes.write(f"《逐光》主片 {s['flight_start']}–{s['flight_end']}，96 秒，24 fps。D01–D21 可编辑航线与镜头切换。D17 西田径场是连续的 10 秒飞行。\n")
        notes.write("D13 依次跳到 57178、57220、57274、57338 预览春夏秋冬，57693 为起跑节拍。每个时刻可另选自由视角。\n")
        if data["edition"] == 76:
            notes.write("D13 从红砖教学区飞向问鼎广场，57237 帧通过三省问天柱间，沿读书园向图书馆抬升。D13 Street 为历史相机名。\n")
            notes.write("四季和树种分布为创作推断。中轴和学林街有三维飘雪，读书园银杏与樟树枝头积雪随共享日历生长。路肩雪堆集中在学林街，其他区域按坡向、融化与表面材质积雪。\n")
        else:
            notes.write("四季是时间压缩的创作。雪堆与积雪树冠主要覆盖学林街，其他区域有朝向和融化控制的着色层。\n")
        if s["edition"] >= 71:
            notes.write("信义楼朝南两翼的窗内为 1.82 米浅景，帘布、窗扇开度为示意。其他未勘测室内多采用封闭体量。\n")
        notes.write("虚构的成年学生使用 MakeHuman / MPFB hm08 和系统衣饰（CC0）。人物位移、步态、坐姿与起跑均独立生成。\n")
    elif s.get("flight_start"):
        notes.write(f"《风起下沙》主片 {s['flight_start']}–{s['flight_end']}，96 秒，24 fps。D01–D24 可编辑航线与镜头切换。\n")
        notes.write("长廊与读书园种植、学生与桌椅、胶粒尺寸来自实拍、使用者描述与艺术推断。\n")
    if s.get("feature_start"):
        notes.write(
            "《HDU Through the Lens》 48001–49536，64 秒，24 fps。F01–F21 可编辑相机和原生切换标记。\n"
        )
        notes.write(
            "使用 scripts/open.sh 打开漫游版，在 3D 视图 N 面板的 HDU 页切换播放范围。展开下方时间轴后按 Home 查看范围。\n"
        )
        notes.write("两组水波由 80d 集合下两个空物体的位移控制。可选的夏季花圃默认关闭。\n")
    notes.write(
        "1–768  剪辑预览（24 fps）  |  1001–1008  光照天气  |  1101–"
        + str(s.get("walk_end", ""))
        + "  南门到文一苑\n"
    )
    notes.write("按 Home 查看全景。切换到材质或渲染预览查看纹理。另存副本后编辑。\n")
    notes.write(
        "每米 1 单位，东 +X 北 +Y，相对地面 0。建筑、绿化和灯具含估算，不适合导航或工程测量。\n"
    )
    notes.write(s["source"] + "\n")
    notes.write("Poly Haven · CC0     |     XiashaSignSubset · Adobe · SIL OFL 1.1\n")
    if data.get("edition", 0) >= 14:
        notes.write(
            "校名校徽根据学校标准字与标志规范重建立体件，仅供本地校园研究，标识专有权归杭州电子科技大学。图书馆题字为手工笔画近似。\n"
        )
    if data.get("edition", 0) >= 19:
        notes.write("信智楼中文据校方第 00 张照片重绘为立体笔画，未复制题款。英文为近似。\n")
    elif data.get("edition", 0) >= 16:
        notes.write(
            "信智楼中文为马善政楷体的近似替代，工程内嵌改名子集 FourthHallBrush。英文为黑体近似。\n"
        )
        notes.write((root / "docs/OFL-MaShanZheng.txt").read_text() + "\n")
    if data.get("edition", 0) >= 31:
        notes.write("车库文字由 XiashaBrush 子集生成，依据本地 0203 调整间距和字宽。\n")
        notes.write((root / "docs/OFL-MaShanZheng.txt").read_text() + "\n")
        notes.write(
            "Outer proxies · 3D-GloBFP Che et al. v3 Part X · CC BY 4.0 · rounded and blended. https://doi.org/10.6084/m9.figshare.28906499.v3\n"
        )
    if data.get("wenyi_bays"):
        notes.write("藤廊寄梦题刻按东侧照片的右起字序重排，马善政楷体的 WenyiBrush 子集为近似替代，未复制题款与印章。\n")
        notes.write("白柱、石凳、木平台、台阶与树形参考五张冬季照片及校方图 13。开间、尺度、高程、转折和种植位置均为推断。\n")
        s["wenyi_bays"] = json.dumps(data["wenyi_bays"], ensure_ascii=False)
    notes.write((root / "docs/OFL.txt").read_text())
bpy.ops.file.pack_all()
if data.get("edition", 0) >= 12:
    for image in bpy.data.images:
        for item in image.packed_files:
            sub = "finishes/" if image.get("material_source") == "Poly Haven" else ""
            if image.get("sky_source"):
                sub = "skies/"
            item.filepath = "//../assets/cache/" + image.get("campus_cache", sub + Path(item.filepath).name)
            if image.get("material_source") or image.get("sky_source"):
                image.filepath_raw = item.filepath
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print("SAVED", out, len(s.objects), flush=True)
