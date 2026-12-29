# HDU Through the Lens · 逐光

杭州电子科技大学下沙校区的非官方三维重建。从南门进入，沿路经过教学区、月雅湖、图书馆、田径场、文一苑和东侧研究生区。每个版本都把建筑、树木、人物、材质和灯光放在同一座可编辑的校园里。

**第 76 版 · 穿过三省问天**　[漫游与编辑](scenes/xiasha76-explore.blend)　·　[渲染母版](scenes/xiasha76.blend)　·　[四季取景与帧号](docs/AXIS.md)　·　[与第 74 版的几何对照](data/metadata/xiasha76-axis-delta.json)

**先看[六镜终剪](output/xiasha76-axis/campus-master.mp4)**　96 秒，21 镜，1920 × 1080，24 fps。画面只保留校内实物题字。第 48 秒从信义楼旁出发，掠过问鼎广场的浅池，在三省问天的石柱间穿过，顺着秋树升向初雪中的图书馆。第 66 秒起，田径场用十秒一镜串起入弯、起跑、越肩和冲线。

[离线放映室](output/HDU-axis-xiasha76.html)可以在同一帧切换版本，或跳进三维场景回望。试试[穿柱](output/HDU-axis-xiasha76.html#master-F57237)、[藤廊](output/HDU-axis-xiasha76.html#master-F57437)和[越肩](output/HDU-axis-xiasha76.html#master-F57723)。展开「分镜与节奏」可逐拍对照音乐和画面运动。按 K 查看同一位置的 4K 画面。六镜有原生 3840 × 2160 单片，合计 840 帧、35 秒。整片采用这些画面缩至高清后的版本。其余镜头保持原生高清。

| 原生 4K 单镜 | 在整片中的位置 | 可以对照的细节 |
| --- | --- | --- |
| [信义楼](output/xiasha76-axis/xinyi-3840.mp4) | 18–22 秒 | 近处红砖、窗格、栏杆的横向运动 |
| [校内四季](output/xiasha76-axis/four-seasons-3840.mp4) | 48–56 秒 | 同一条飞行轨迹上的春花、浓荫、秋色与初雪 |
| [文一苑](output/xiasha76-axis/wenyi-3840.mp4) | 56–59 秒 | 宿舍门窗与近树交叠处 |
| [藤廊](output/xiasha76-axis/vine-walk-3840.mp4) | 59–63 秒 | 原光比下的梁柱、老藤和树影 |
| [田径场](output/xiasha76-axis/sprint-3840.mp4) | 66–76 秒 | 起跑器、手掌离地、越过运动员肩部 |
| [月雅湖](output/xiasha76-axis/yueya-lake-3840.mp4) | 76–82 秒 | 蓝调水面、校门剪影和倒影 |

**对照与剪辑**　[四镜精细版](output/xiasha76-axis/campus-detail.mp4)　·　[树荫版](output/xiasha76-axis/under-canopy.mp4)　·　[原光比版](output/xiasha76-sky/HDU%20Through%20the%20Lens%20-%20xiasha76%20-%201920.mp4)　·　[逐镜手册](output/HDU-review-xiasha76.html)　·　[分镜表](output/xiasha76-sky/shots.csv)

终剪与四镜版只有信义楼和田径场两镜的取样不同，声音完全相同。放映室按 D 对照树荫版和当前精细画面。在树荫版的[东区林荫](output/HDU-axis-xiasha76.html#shade-F56816)和[文一苑藤廊](output/HDU-axis-xiasha76.html#shade-F57437)按 A 对照原光比。两个镜头分别用固定曲线，藤廊只提最深的暗部。[制作说明](docs/PRODUCTION.md)给出成片回读结果和实际渲染时间。

**剪辑工程**　[终剪轻量版](scenes/xiasha76-cut-master.blend)　·　[终剪逐帧版](scenes/xiasha76-cut-master-frames.blend)　·　[三种时间线与调色开关](docs/EDITING-76.md)

轻量版读取 MP4，逐帧版从独立剪辑包读取压制前的 PNG。两者均可另加字幕。四幅封面都从三维场景独立取景，原图为 3840 × 2160。

**封面**　[月雅湖塔影](output/xiasha76-sky/cover.png)　·　[雪中图书馆](output/xiasha76-sky/winter-library.png)　·　[暮色门塔](output/xiasha76-sky/lake-alternate.png)　·　[读书园初雪](output/xiasha76-sky/winter-alternate.png)

**对照校园**　[实拍对照与误差](docs/EVIDENCE-76.md)汇总 86 个机位的目视结果、留检点与未证实的细节。[换个方向看杭电](docs/LANDMARKS-76.html)提供 14 个隐去地名的取景。原工作机可打开[实拍叠合手册](output/HDU-inspect-xiasha76.html)，该页和照片不随包提供。

**月雅湖**　[原生 4K 单镜](output/xiasha76-axis/yueya-lake-3840.mp4)　·　[与第 65 版的纹理比较](docs/AXIS.md#月雅湖的水纹和暮色)　·　[原机对照第 65 和 68 版运镜](output/compare-65-68/xiasha76.html#lake65)

**四季穿越**　[原生 4K](output/xiasha76-axis/four-seasons-3840.mp4)　·　[1080p](output/xiasha76-axis/four-seasons.mp4)　·　[历史学林街 / 当前校内中轴对照](output/xiasha76-axis/xiasha74-and-76.mp4)　·　[配乐和署名](output/xiasha76-axis/CREDITS.txt)

全程在校内，沿中轴从春花飞过问鼎广场，在第 3.5 秒穿过三省问天，翻过读书园的秋树后对准雪中的图书馆。原生 4K 单镜为 8 秒、192 帧，每帧 72 采样，音轨与高清短片一致。[逐帧复查](data/metadata/xiasha76-axis-uhd.json)记录了相机、成帧、压制与读回结果。

[同机位看四季](output/HDU-seasons-xiasha76.html)可在问鼎广场和读书园切换季节、对齐细节、打开 8 幅原生 4K 图。镜头位置和焦距固定，树冠、天光、地面积雪与人物时刻会变化。

原工作机另有[第 65、68、76 版运镜对照](output/compare-65-68/xiasha76.html#lake65)，从月雅湖第 49265 帧开始。页面依赖本地保留的旧版影片，独立工作包不含历史影片和对照页。

**第 76 版离线漫游**　[南门](output/HDU-walk-xiasha76.html#ArrivalWalk)　·　[三省问天柱间](output/HDU-walk-xiasha76.html#frame-57237)　·　[读书园](output/HDU-walk-xiasha76.html#frame-57280)　·　[图书馆台阶](output/HDU-walk-xiasha76.html#StepsWalk)　·　[藤廊里](output/HDU-walk-xiasha76.html#VineInside)　·　[操作说明](docs/EXPLORE.md)

桌面浏览器可直接打开单页，约 86.5 MiB。按空格接管影片机位，拖动转头，WASD 移动，F 切换飞行与步行。白天模型固定在第 57464 帧。从方位图复制以 `HDU76` 开头的视角，可在同版 Blender 导航面板恢复位置。

从工程根目录运行 `bash scripts/open.sh xiasha76`，在 HDU 侧栏选择第十三镜。第 57153–57344 帧从问鼎广场低飞穿过三省问天，经读书园升到图书馆前。第 57237 帧暂停，切到自由视角即可从柱间回望。旧的[学林街镜头](output/xiasha76-axis/xiasha74-street.mp4)另存供对照。

<details>
<summary>历史版本和本机对照。旧版场景与整片单独存放，解压第 76 版工作包时可跳过这里。</summary>

**第 74 版整校**　[完整影片](output/xiasha74-sky/HDU%20Through%20the%20Lens%20-%20xiasha74%20-%201920.mp4)　·　[漫游与编辑](scenes/xiasha74-explore.blend)　·　[渲染母版](scenes/xiasha74.blend)　·　[图书馆与东南林带](docs/LIBRARY.md)　·　[两处改动的范围](data/metadata/xiasha74-library-delta.json)

**建筑图册**　[晴天与蓝调](output/HDU-library-xiasha74.html#light)　·　[沿台阶走入檐下](output/HDU-library-xiasha74.html#UnderPorch-sun)　·　[东南林地](output/HDU-library-xiasha74.html#EastLine-sun)　·　[第 73 版与 74 版对照](output/HDU-library-xiasha74.html#Library25)

**离线自由漫游**　[从南门步行入校](output/HDU-walk-xiasha74.html#ArrivalWalk)　·　[月雅湖](output/HDU-walk-xiasha74.html#Lake)　·　[登上图书馆台阶](output/HDU-walk-xiasha74.html#StepsWalk)　·　[藤廊内](output/HDU-walk-xiasha74.html#VineInside)　·　[操作和复核](docs/EXPLORE.md)

用支持 WebGL 2 的浏览器直接打开单文件网页。第 74 版有 49 个起点，显示静态白天模型。按 **M** 打开方位图，拖动转头，用 WASD 或触屏圆盘移动。按 **F** 切换步行与飞行。看天气、人物动作和完整材质请打开对应的 Blender 工程。

**第 74 版封面**　[月雅湖塔影](output/xiasha74-sky/cover.png)　·　[冬日图书馆](output/xiasha74-sky/winter-library.png)　·　[暮色门塔](output/xiasha74-sky/lake-alternate.png)　·　[读书园初雪](output/xiasha74-sky/winter-alternate.png)

**第 72 版正片**　[原生 4K](output/xiasha72-sky/HDU%20Through%20the%20Lens%20-%20xiasha72%20-%203840.mp4)　·　[1080p](output/xiasha72-sky/HDU%20Through%20the%20Lens%20-%20xiasha72%20-%201920.mp4)　·　[分镜表](output/xiasha72-sky/shots.csv)　·　[音乐与署名](output/xiasha72-sky/CREDITS.txt)

《逐光》全长 96 秒，24 fps，共 21 镜。四季在 00:48–00:56，文一苑藤廊在 00:59–01:03，操场在 01:06–01:16，随后是月雅湖和夜归。正片保留建筑上的题字，不叠加字幕。

**第 72 版定点环视**　[从南门开始](output/HDU-360-xiasha72.html)　·　[靠近起跑线](output/HDU-360-xiasha72.html#TakeYourMarks-Set)　·　[逐镜看影片和路线](output/HDU-review-xiasha72.html)　·　[连前后镜头看四季](output/HDU-review-xiasha72.html#D13)

下载后用桌面或手机浏览器打开本地 HTML。全景可拖动转头，在 27 个位置之间跳转。要自由移动，用下方的漫游工程。原工作机另有[实拍对照](output/HDU-inspect-xiasha72.html)、[三个版本的运镜](output/compare-65-68/xiasha72.html)与[降闪前后原尺寸循环](output/HDU-pixels-xiasha72-original-motion.html)。

**第 72 版剪辑**　[视频版](scenes/xiasha72-cut.blend)使用 4K MP4，[逐帧版](scenes/xiasha72-cut-frames.blend)使用全套稳定化 PNG，后者需要单独的无损编辑包。两版都内嵌立体声母带，第三、四轨留给后期。

**影片对应的第 72 版**　[进入校园](scenes/xiasha72-explore.blend)　·　[渲染母版](scenes/xiasha72.blend)　·　[取景笔记](docs/CAMERA_NOTES.md)　·　[重建与复核](docs/BUILD.md)　·　[工作记录](PROJECT_STATE.md)

**第 73 版整校**　[进入校园](scenes/xiasha73-explore.blend)　·　[渲染母版](scenes/xiasha73.blend)　·　[旧版网页漫游](output/HDU-walk-xiasha73.html)　·　[文一苑现场记录与建模依据](docs/ARBOR.md)　·　[新旧模型的差异](data/metadata/xiasha73-vine-delta.json)

第 73 版按五个冬季实拍角度修订藤廊及周边。[原生 4K 单镜](output/xiasha73-arbor/HDU%20Through%20the%20Lens%20-%20xiasha73%20-%20D15%20-%203840.mp4)与[双画面对照](output/xiasha73-arbor/D15-72-73.mp4)均对应正片第 59 至 63 秒。另有[六个固定机位](output/HDU-arbor-xiasha73.html)。第 74 版保留这些修订。请另存后再改，按版本分开保存输出。

[第 72 版月雅湖封面](output/xiasha72-sky/cover.png)　·　[第 72 版冬日图书馆](output/xiasha72-sky/winter-library.png)　·　[制作与恢复](docs/PRODUCTION.md)

</details>

## 从南门出发

直接用 Blender 5.3.1 打开 [xiasha76-explore.blend](scenes/xiasha76-explore.blend)。普通查看、编辑和渲染无需安装插件。先另存一份再改动。需要导航面板时，在工程根目录运行下列命令。Linux 以外也可以打开这个工程，在 Blender 文本编辑器中核对并运行 [navigate.py](scripts/navigate.py)。

```bash
bash scripts/open.sh xiasha76
```

在 HDU 侧栏的[查找与选择建筑](docs/EXPLORE.md#从楼名找到可编辑网格)中输入楼名、宿舍号或 OSM 编号，可单独选择主体，也可以带上窗框、屋面等关联构件。参看[轮廓取样图](docs/FOOTPRINTS-76.svg)。

在 HDU 导航面板搜「南廊」查看八个建筑机位，搜「藤廊」切换现场参考角度。把网页复制的 `HDU76` 视角粘贴到搜索框。旧版视角要在同版场景中打开，例如 `HDU74` 对应 `bash scripts/open.sh xiasha74`。也可按下面的帧号定位。

鼠标移到三维视口，按 **N** 打开右侧栏的 **HDU** 标签。选东线或西线，按空格播放。可从地标处继续，也可选择一个自由视点。按小键盘 **0** 离开相机，在 **F3** 搜索「行走导航」或 Walk Navigation。用鼠标转头、WASD 移动。回车确认，Esc 取消。显卡负担大时可先把树木切到边界框显示，按 **Z** 切换实体或渲染预览。

| 区间 | Blender 帧号 | 画面 |
| --- | --- | --- |
| 逐光 | 56001–58304 | 21 镜，96 秒，24 fps。按 120 BPM 编排的飞行相机。 |
| 天气 | 1001–1008 | 清晨、晴、阴、雨、雨后、黄昏、蓝调、夜间 |
| 东线 | 1101–24653 | 从南门沿道路到文一苑，约 1,483 米 |
| 西线 | 26001–47716 | 月雅湖、中轴、问鼎广场、图书馆、体育馆、餐厅、田径场，约 1,366 米 |
| 历史摄影机 | 1–768、48001–49536 | 早期剪辑、湖面的一天。使用当前校园，可比较取景方式。 |

没有导航面板时可在时间轴设置预览范围，并跳到第一帧。视口可交互检查空间和动画，播放速度随硬件和显示模式而变。已核验的通路见 [东线](data/metadata/xiasha76-explore-audit.json)、[西线](data/metadata/xiasha76-explore-west-audit.json)与[净空结果](data/metadata/xiasha76-explore-clearance.json)。离开路线后请自行留意建筑和障碍物。

## 值得停下来的地方

* 56782 穿楼通道，56916 林下自习，57044 图书馆弧面，57128 实体牌匾。
* 57161 教学区春花，57213 盛夏的铜环，57237 穿过三省问天，57280 读书园秋色，57338 雪中图书馆。若想在同一位置看四季，先选时刻，再在 HDU 面板切到「读书园向北」。
* 57464 藤廊。57585–57824 连续入弯、起跑、越肩和冲线。57685 预备，57693 蹬地，57727 接近肩部。
* 57825–57968 月雅湖。运动沿用 68 版方向，蓝调、暖窗和倒影参考 65 版第 49265 帧。

## 工程结构

| 入口 | 用途 |
| --- | --- |
| [建筑清单](data/metadata/buildings-xiasha76.csv) | 校内和周边建筑、局部坐标、估算依据与已知偏差 |
| [生成器](scripts/build.py) · [组装](scripts/assemble.py) · [浏览工程](scripts/studio.py) | 地理与拓扑预处理、原生网格与节点装配、相机和音轨 |
| [基础分镜](scripts/campus_edit.py) · [第 76 版运镜](scripts/axis_edit.py) · [配乐及拟音](scripts/score_sky.py) · [混音](audio/through-sky/master.wav) | 片内帧号从 1 算起，加 56000 对应三维时间轴。每帧 2,000 个音频采样 |
| [测点复核](data/metadata/xiasha76-explore-reproject.json) · [检查入口](scripts/qa.sh) | 86 组同角度机位，1,019 个复核点，含未命中与遮挡 |
| [Courtyard 组件库](assets/library/Courtyard-03.blend) · [使用与许可](docs/COURTYARD.md) | 22 件通用资产和 45 个材质。公开分发请使用独立打包版本。 |

Git 保存代码、文档、校验结果和小型地理快照。场景、媒体和核准的离线构建输入在本地工作包。原始参考图和视频、用户的杭州数据分包、旧版场景及原始成帧保留在原工作机。历史 [65 与 68 运镜对照](output/compare-65-68/index.html) 同样只在原机提供。文件名里的 xiasha 表示场景版本，避免跨版混用。

## 精度和使用范围

三片区共 94 个建筑轮廓，含附楼和连廊，外围 1,347 个轮廓服务于环境和天际线。南门、门塔、三省问天、游泳健身中心等另有专门模块。没有经许可的全校现状点云、实测地形或竣工模型。多数高度由照片、楼层与相对尺度估计，局部庭院和背面有推断，室内以玻璃后的浅空间为主。角色为虚构。校园识别未经过独立盲测，坐标和尺寸不适用于实地导航或工程测量。

[资料与坐标](SOURCES.md) · [许可和分发](LICENSES.md) · [已知误差及补充资料](TODO.md) · [参考项目研究](docs/research.md) · [接手约定](AGENTS.md)

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。音乐为 Scott Buckley 的 [Born Of The Sky](https://www.scottbuckley.com.au/library/born-of-the-sky/)，CC BY 4.0，经过剪辑、混音和拟音处理。请保留随片署名。完整校园和影片尚未按具体发表用途完成地理信息、标识与其他权利审查。

[无损剪辑与树荫开关](docs/EDITING-76.md)说明如何在 Blender 中添加字幕、逐镜调色和关闭树荫效果。
