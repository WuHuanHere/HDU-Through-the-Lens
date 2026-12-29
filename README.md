# HDU Through the Lens · 逐光

从下沙校区南门穿过长虹揽月，沿问鼎广场飞进三省问天的石柱，再从秋树间仰望雪中的图书馆。校园建筑、道路、角色、植被、天气和摄影机都在同一套可编辑的 Blender 工程中。

![月雅湖与远处的校园轮廓，来自第 76 版三维场景](output/xiasha76-sky/cover.png)

**[获取影片、整校工程与漫游](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases)**　·　[分发与版本说明](docs/DISTRIBUTION.md)　·　[独立组件库](assets/library/Courtyard-03.blend)

**[《风起下沙》V04b](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-cinema/wind-v04b.mp4)**　·　[《逐光》六镜终剪](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-cinema/campus-master.mp4)　·　[六段原生 4K](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/tag/hdu76-cinema)　·　[全部下载和校验清单](docs/release/FILES.md)

大型文件在 Releases 分批发布，源码和组件可以直接克隆。下载影片时请保留 [《风起下沙》署名](output/xiasha76-wind/CREDITS.txt) 与 [《逐光》署名](output/xiasha76-axis/CREDITS.txt)。

```bash
git clone https://github.com/WuHuanHere/HDU-Through-the-Lens.git
cd HDU-Through-the-Lens
python scripts/release/restore.py --list
python scripts/release/restore.py --group cinema --group uhd
python scripts/release/workspace.py
```

双击 `工作台/index.html` 浏览已经下载的文件。下载器支持断点续传与 SHA-256 校验，保留不同内容的同名文件。

## 先选一种体验

| 想做什么 | 从这里开始 |
| --- | --- |
| 看《逐光》 | 六镜终剪 96 秒，21 镜，1920 × 1080，24 fps。六段原生 4K 合计 35 秒，含信义楼、校内四季、文一苑、藤廊、田径场和月雅湖。[剪辑记录](docs/EDITING-76.md) |
| 看《风起下沙》 | V04b 调整了开场环境声，保留独立配乐与拟音。[制作流程](docs/ITERATION-76.md) |
| 研究《向光跑去》 | [配乐设计](docs/BGM-PLAN-76-V06.md) · [分镜和摄影机](docs/DAYBREAK-76.md) |
| 自由探索 | 使用离线漫游或 Blender 5.3.1。空格接管镜头，鼠标转向，WASD 移动。[操作手册](docs/EXPLORE.md) |
| 修改模型 | [构建步骤](docs/BUILD.md) · [摄影机](docs/CAMERA_NOTES.md) · [中轴四季](docs/AXIS.md) · [藤廊](docs/ARBOR.md) · [图书馆](docs/LIBRARY.md) |
| 单独使用资产 | [Courtyard](docs/COURTYARD.md) 含 22 个网格资产与 45 个材质。另有[混音与分轨](audio/through-01/)。 |

## 工程档案

[来源与证据](SOURCES.md) · [已知误差](TODO.md) · [制作进度](PROJECT_STATE.md) · [本地工作台](docs/WORKSPACE.md) · [代码](scripts/) · [授权范围](LICENSES.md)

公开版保留校园空间、建筑标识和经过艺术调整的场景。楼栋清单、地理数据库、校准记录单独管理。实拍、受限原始数据和渲染原帧未发布。制作档案中的部分相对路径需要原工作区。

本项目为杭州电子科技大学下沙校区的非官方重建，含估计与简化。© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，ODbL 1.0。地理、人物、字体和音乐各自保留原有许可。请按[影片署名](output/xiasha76-axis/CREDITS.txt)保留来源。

'Born Of The Sky' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au
