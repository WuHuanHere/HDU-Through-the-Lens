# HDU Through the Lens · 杭电下沙

从下沙校区南门穿过长虹揽月，沿问鼎广场飞进三省问天的石柱，再从秋树间仰望雪中的图书馆。校园建筑、道路、角色、植被、天气和摄影机都在同一套可编辑的 Blender 工程中。

**[看《向光跑去》正片](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-daybreak/daybreak.mp4)**　·　[下载离线放映包 ZIP](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-daybreak/HDU-Daybreak-76.zip)　·　[剪辑与声音分轨](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/tag/hdu76-daybreak)　·　[署名](output/xiasha76-daybreak/CREDITS.txt)

第 76 版 B 机位。96 秒，22 镜，1080p，24 fps，无后期叠字。随副歌穿越校内四季，在文一苑的藤廊一拍走过一跨，再从弯道俯冲，越过起跑者的肩头。完整解压 ZIP，双击 `output/HDU-daybreak-xiasha76.html`。内含影片、分镜、三条 WAV 和引用同包影片的轻量 Blender 剪辑工程。

![月雅湖与远处的校园轮廓，来自第 76 版三维场景](output/xiasha76-sky/cover.png)

**[整校与 B 机位](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-studio/xiasha76-daybreak-b.blend)**　·　[整校渲染母版](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-studio/xiasha76.blend)　·　[Blender 漫游与编辑](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-studio/xiasha76-explore.blend)　·　[三种编辑入口](docs/EDITING-76.md)

**[下载第 76 版离线漫游](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-gallery/HDU-walk-xiasha76.html)**　·　[第 76 版分镜手册](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-handbook/HDU-review-xiasha76.html)　·　[四季与封面](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/tag/hdu76-gallery)

**[浏览全部版本](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases)**　·　[分发与版本说明](docs/DISTRIBUTION.md)　·　[独立组件库](assets/library/Courtyard-03.blend)

**[《风起下沙》V04b](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-cinema/wind-v04b.mp4)**　·　[《逐光》六镜终剪](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-cinema/campus-master.mp4)　·　[六段原生 4K](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/tag/hdu76-cinema)　·　[全部下载和校验清单](docs/release/FILES.md)

**[第 65 版原生 4K](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-archive/xiasha65-3840.mp4)**　·　[第 68 版高清](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-archive/xiasha68-1920.mp4)　·　[月雅湖 F49265 所在的四秒](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-archive/xiasha65-F19-49265-4K.mp4)　·　[历史影片](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/tag/hdu76-archive)

大型文件放在 Releases，源码和组件可以直接克隆。下载影片时请保留 [《风起下沙》署名](output/xiasha76-wind/CREDITS.txt) 与 [《逐光》署名](output/xiasha76-axis/CREDITS.txt)。

```bash
git clone https://github.com/WuHuanHere/HDU-Through-the-Lens.git
cd HDU-Through-the-Lens
python scripts/release/restore.py --list
python scripts/release/restore.py --profile daybreak --profile daybreak-edit
python scripts/release/workspace.py
```

双击 `工作台/index.html` 浏览已经下载的文件。上例恢复影片、剪辑、分镜、声音与署名。需要三维摄影机时加 `--profile daybreak-stage`，需要《逐光》放映室和漫游时用 `--profile screen`。下载器支持断点续传与 SHA-256 校验，保留不同内容的同名文件。

## 先选一种体验

| 想做什么 | 从这里开始 |
| --- | --- |
| 看《逐光》 | 六镜终剪 96 秒，21 镜，1920 × 1080，24 fps。六段原生 4K 合计 35 秒，含信义楼、校内四季、文一苑、藤廊、田径场和月雅湖。[剪辑记录](docs/EDITING-76.md) |
| 看《风起下沙》 | V04b 调整了开场环境声，保留独立配乐与拟音。[制作流程](docs/ITERATION-76.md) |
| 剪辑《向光跑去》 | [离线放映页](output/HDU-daybreak-xiasha76.html) · [配乐设计](docs/BGM-PLAN-76-V06.md) · [分镜和摄影机](docs/DAYBREAK-76.md)。逐帧版另需同版 PNG，原帧不公开。 |
| 自由探索 | 使用离线漫游或 Blender 5.3.1。空格接管镜头，鼠标转向，WASD 移动。[操作手册](docs/EXPLORE.md) |
| 修改模型 | [构建步骤](docs/BUILD.md) · [摄影机](docs/CAMERA_NOTES.md) · [中轴四季](docs/AXIS.md) · [藤廊](docs/ARBOR.md) · [图书馆](docs/LIBRARY.md) |
| 单独使用资产 | [Courtyard](docs/COURTYARD.md) 含 22 个网格资产与 45 个材质。另有[混音与分轨](audio/through-01/)。 |

## 从画面回到模型

在电脑上打开下载的单页漫游，按空格接管视角，用鼠标转向、WASD 走动，按 F 飞行。分镜手册可单独查看，切换前后镜只需左右方向键。手册里的播放按钮需要恢复同版影片。

| 想看哪一处 | 在克隆目录中打开 | 下载选项 |
| --- | --- | --- |
| 穿过三省问天，检查藤廊和起跑越肩 | [第 76 版放映室](output/HDU-axis-xiasha76.html) | `--profile screen` |
| 同步看第 65、68、76 版的飞行 | [月雅湖运镜对照](output/compare-65-68/xiasha76.html#lake65) | `--profile lake` |
| 柏油路颗粒、夕照与树下光影 | [62 与 65 版的七个角度](output/HDU-materials-xiasha65.html) | 模型预览随源码提供 |
| 在藤廊对照两版植被 | [72 至 74 版放映室](output/HDU-Through-the-Lens.html#D15) | `--profile history` |
| 复核《向光跑去》的 22 镜节奏 | [离线节奏桌](output/HDU-daybreak-xiasha76.html) | `--profile daybreak` |
| 从春天到初雪的光线 | [同机位看四季](output/HDU-seasons-xiasha76.html) | `--group gallery` |
| 藤廊不同季节的树影 | [文一苑六个角度](output/HDU-arbor-xiasha73.html) | 模型预览随源码提供 |
| 图书馆石墙和灯带 | [第 73 与 74 版对照](output/HDU-library-xiasha74.html) | 版本预览随源码提供，其他机位用 `--group archive-web` |
| 从背面认一认校园 | [14 个方向](docs/LANDMARKS-76.html) | 模型预览随源码提供，查看附近场景用 `--group walk` |

表中的 HTML 请在本地浏览器中打开。放映室可使用 K 键查看对应的 4K 视频帧。按方向键逐帧移动，再点“定位至此”回到正片。现场实拍、原始帧与制作机的校准表不随影片提供。

## 工程档案

[来源与证据](SOURCES.md) · [已知误差](TODO.md) · [制作进度](PROJECT_STATE.md) · [本地工作台](docs/WORKSPACE.md) · [代码](scripts/) · [授权范围](LICENSES.md)

公开版保留校园空间、建筑标识和经过艺术调整的场景。楼栋清单、地理数据库、校准记录单独管理。实拍、受限原始数据和渲染原帧未发布。制作档案中的部分相对路径需要原工作区。

本项目为杭州电子科技大学下沙校区的非官方重建，含估计与简化。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。地理、人物、字体和音乐各自保留原有许可。请按[影片署名](output/xiasha76-axis/CREDITS.txt)保留来源。

'Born Of The Sky' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au
