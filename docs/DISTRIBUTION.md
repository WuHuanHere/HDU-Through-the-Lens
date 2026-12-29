# 获取与恢复

[HDU Through the Lens](https://github.com/WuHuanHere/HDU-Through-the-Lens) 为非官方三维研究。公开版包含源码、技术档案、通用组件、经核验的校园场景、离线漫游、影片、音轨和封面。成片不含地理数据库附件。校园模型及漫游保留可辨认的建筑布局、标识和模型空间信息。

## 下载与检查

只看《向光跑去》，可直接下载[正片](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-daybreak/daybreak.mp4)和[署名](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-daybreak/daybreak-credits.txt)。要分镜播放或继续剪辑，请[下载 ZIP 放映包](https://github.com/WuHuanHere/HDU-Through-the-Lens/releases/download/hdu76-daybreak/HDU-Daybreak-76.zip)，完整解压后打开 `output/HDU-daybreak-xiasha76.html`。整校模型另行下载。

在[发布文件索引](release/FILES.md)点击附件可直接保存。GitHub 下载源码的 ZIP 不含大型附件。若希望网页、剪辑与模型之间的链接正常工作，在干净的源码目录执行以下命令。只需 Python 3.10 或更高版本，公开下载无需令牌。

```bash
python scripts/release/restore.py --list
python scripts/release/restore.py --profile daybreak --profile daybreak-edit
python scripts/release/restore.py --profile daybreak --profile daybreak-edit --check
python scripts/release/restore.py --profile daybreak-stage --dry-run
python scripts/release/restore.py --profile lake --dry-run
python scripts/release/restore.py --profile screen
python scripts/release/restore.py --group cinema --group uhd --dry-run
python scripts/release/restore.py --file wind-v04b.mp4
python scripts/release/restore.py --group cinema --group uhd
python scripts/release/restore.py --group cinema --group uhd --check
python scripts/release/workspace.py
```

打开生成的 `工作台/index.html`。每个分组的文件数与容量请以 `--list` 为准。可用 `--dest` 单独指定下载位置，或用 `--all --dry-run` 检查完整档案所需的空间。下载中断后重复同一命令即可续传。已存在的同名文件若与发布摘要不同，程序会保留该文件并报告冲突。建议使用独立下载目录，以免和生产机上带有原始路径的场景冲突。

[manifest.json](release/manifest.json) 以下载后的工程相对路径为键，包含发布标签、附件名、字节数和 SHA-256。每期 Release 另附 `paths.json` 和按附件名校验的 `SHA256SUMS`。安装到工程目录后，使用 [工程校验表](release/SHA256SUMS) 或对应的 `--check`。校验清单只覆盖已发布附件。

## 选用合适的文件

按用途恢复时可重复指定 `--profile`。同一附件只取一次。下表对应本地源码中的页面，需先克隆源码或解压源码 ZIP。某个用途的附件尚未全部发布时，`--list` 会省略该项。

| 选项 | 在本地打开 | 对应内容 |
| --- | --- | --- |
| `--profile screen` | `output/HDU-axis-xiasha76.html` | 六镜终剪、历次中轴对照、六段原生 4K、漫游与分镜。四季画册另加 `--group gallery`。 |
| `--profile lake` | `output/compare-65-68/xiasha76.html` | 65、68、76 的运镜与月雅湖 F49265 所在的 4K 片段。 |
| `--profile history` | `output/HDU-Through-the-Lens.html` | 72 至 74 版正片、藤廊双画面、漫游与分镜。 |
| `--profile wind` | `output/HDU-wind-xiasha76.html` | 《风起下沙》原混音对照页，另含可独立播放的 V04b。 |
| `--profile daybreak` | `output/HDU-daybreak-xiasha76.html` | 《向光跑去》B 机位正片、22 镜放映页、演奏版、拟音、放映混音和署名。 |
| `--profile daybreak-edit` | `scenes/xiasha76-cut-daybreak.blend` | 同版 MP4、轻量剪辑及署名。可与上一项合并，合计七个文件。 |
| `--profile daybreak-stage` | `scenes/xiasha76-daybreak-b.blend` | 整校、三维机位、场景条带、内嵌声音及署名。 |
| `--profile master-edit` 或 `--profile wind-edit` | `scenes/` 中对应的 MP4 剪辑工程 | 剪辑文件与同版影片，分轨已打包。 |

《向光跑去》的三条 WAV 在声音档案与本片发布中一致，恢复清单仅引用声音档案。ZIP 自带适用于独立目录的页面，导航只指向包内文件。要重建这个 ZIP，在干净源码目录恢复上面的 `daybreak` 和 `daybreak-edit` 后运行 `python scripts/release/daybreak_pack.py`。目标文件已存在时加 `--verify` 可复建比对。脚本只接受未经修改的发布副本。

公开页面不读取生产原帧。图书馆、藤廊、道路与林荫对照使用按机位导出的模型预览。4K 放大查看的是对应视频帧，受编码压缩影响。取回地面和植被对比页只需克隆源码，入口为 `output/HDU-materials-xiasha65.html`。

| 目标 | 需要的文件 |
| --- | --- |
| 观看影片 | 下载所选 MP4，并保留同版 CREDITS.txt。主片为 24 fps。标有 3840 的版本或片段可单独观看。 |
| 在网页里走进校园 | 将 HDU-walk-xiasha76.html 完整下载到本地，用桌面浏览器打开。无需启动服务器。空格接管机位，鼠标转向，WASD 移动，F 切换步行与飞行。 |
| 在 Blender 里修改 | 建议 Blender 5.3.1。选择 xiasha76.blend 或 xiasha76-explore.blend。保持 scenes 与 audio、output 同级。母版可单独看模型。声音、剪辑和放映室的外部文件需要分别恢复。 |
| 继续剪辑 | 在明确对应的版本中使用 MP4 剪辑文件，恢复相关 MP4、WAV 与署名。文件名含 frames 的逐帧版须自备同版原帧。 |
| 研究生成器 | 参考 BUILD.md、EXPLORE.md、SOURCES.md、LICENSES.md。基于底图重建全校还需要具备相应权利的输入、投影和校准文件。 |
| 复用通用组件 | 打开 assets/library/Courtyard-03.blend。自制网格、分轨与第三方 CC0 材质的重建步骤见 COURTYARD.md。 |

## 版本与范围

* 公开仓库与本机制作库分别维护。生成记录、校验值和老版说明保留制作时的背景。下载范围由当前主页、发布清单和本页确定。制作文档中指向本机帧、私有数据或参考素材的路径只用于追溯。
* 单独的地理数据库、楼栋清单、校准和复核记录在私有仓库维护。受限来源原包、实拍和私人对照、密钥、网络缓存、用户改过的场景、生产帧和批次缓存均不上传。公开的算法、来源引用、模型坐标和必要的署名仍保留。
* 场景的发布副本使用 Blender 相对路径。发布时只重写已知的固定长度路径字段，保留其余块的解压内容。制作机原件与发布副本分别记录 SHA-256。工程中绑定原件摘要的生产与补拍脚本需要相应原件。请保留完整验证，避免混用机位、版本和缓存。
* 建筑立面、教学区后侧、校外楼群高度、植被、人物与天气包含估计和艺术化补充。详见 TODO.md。模型不用于导航或测量。公开可下载不代表已获得校方背书、审图号或商用许可。

## 署名

© OpenStreetMap contributors · [ODbL 1.0](https://www.openstreetmap.org/copyright)。OSM 提取、筛选、修整、投影及再生成方法见 SOURCES.md 和 scripts/。3D-GloBFP、CNBH、CMAB、字体、人物和其他素材按 LICENSES.md 各自条款使用。影片与配乐请保留各版署名及改编说明。

'Born Of The Sky' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au

[原作](https://www.scottbuckley.com.au/library/born-of-the-sky/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。用于《逐光》相关版本，经过剪辑、交叉淡化、音量调整及混音。其他音轨按对应制作记录分别标识。
