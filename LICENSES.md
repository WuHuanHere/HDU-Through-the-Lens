# 许可边界和分发说明

本项目为非官方的校园重建研究。没有校方背书。当前[分发说明](docs/DISTRIBUTION.md)覆盖经核验的整校场景、网页漫游、影片与音轨。独立地理资料私有，私人影像和受限原件仅留在本地。下文各版“仅本地”等描述记录制作阶段的打包范围。公开范围的变更不改变任何第三方许可、署名、标识权益或审核要求。

## 自制部分

新写的程序和配套技术文档使用 [MIT](LICENSE)，保留许可与版权声明。自制通用网格、节点、音符编排、合成音效及分轨也按同一宽松条款提供。该选择不覆盖第三方数据、字体、图片、校徽、校名相关权益或含地图数据的整体场景。参考项目仅作阅读和方法分析，未把其源文件或音乐收入本工程。Python、Blender、FFmpeg 和第三方库各依原许可证安装，分发包不含这些程序。

## 第三方材料

| 范围 | 来源和处理 | 分发边界 |
| --- | --- | --- |
| 校园、背景轮廓、经纬度要素、路网及由此生成的空间数据库 | © OpenStreetMap contributors. [Copyright and License](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。处理包括选区、标签裁剪、投影、用途分类、建筑高度假设、交界修整与路线平滑。 | 处理后的 OSM 数据库及可抽取的相应派生数据库沿用 ODbL。保留署名、许可链接及对改动的说明。对外使用前根据 [OSMF 署名指南](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines) 核对署名和对派生数据库的提供方式。片尾、海报、场景属性有署名，独立输出的新图需另附。 |
| CNBH 高度比较 | Wanben Wu，A first Chinese building height at 10 m resolution，2020 年估值，[Zenodo 数据记录](https://doi.org/10.5281/zenodo.7064268)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。 | 仅比较表复用局部栅格统计，改动为选块、去除无效值、按轮廓求分位数，需同时注明轮廓来自 OSM。主模型未据此重设标高。 |
| 新增材质（第 43 版起） | [第二组来源与作者](data/metadata/finishes.json)。[Poly Haven](https://polyhaven.com/license) 12 项，43 张 CC0 JPG。 | 只把许可覆盖的材质数据和自制节点用于模型。网站、商标与插件分开处理。无 BlenDLSS 或 NVIDIA 二进制分发。 |
| 天空、PBR 贴图 | [Poly Haven 许可](https://polyhaven.com/license)，CC0。[逐件来源](data/metadata/surfaces.json)。Kloofendal 48d Partly Cloudy Pure Sky、Overcast Soil Pure Sky、Asphalt 02、Grass Path 2、Brick Wall 001、Concrete Floor 02、Bark Brown 02。 | 只打包资源文件，未使用网站预览图、标志或网页文案。节点中的尺寸、混色、污渍、水膜与空气透视为本项目编排。 |
| 场景文字 | Noto Serif CJK SC Bold，© 2017–2024 Adobe，SIL Open Font License 1.1。由系统字体子集化并改名 XiashaSignSubset。 | 子集继续适用 [OFL 原文](docs/OFL.txt)，工程内文本块亦收录原文。标题排字调用系统 Noto Serif Display、Noto Serif CJK SC 和 Noto Sans，不另发原字体。 |
| 校方及其他参考影像 | [学校风景页](https://www.hdu.edu.cn/773/list.htm) 等，权利归原权利人。 | 只给出链接和观察结论，未将照片当纹理、天空或背景。第十三版及更早的圆形塔饰是抽象几何示意，校名文字无商标授权含义。 |
| 研究缓存 | Overture 版本抽样、GBA、CMAB 目录、参考工程、Copernicus 原始地表模型、学校照片等。 | 原件均排除。GBA 为限制商业使用的数据，不向通用资产、模型或代码分发包转移其高度。 |

Copernicus 地表模型仅用于个别数字诊断。依据[产品说明](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)保留来源标注。

> © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

## 交付分层

* 通用组件包只含独立网格、通用程序、声音和随附的条款。没有校园坐标、校名网格、校方图像、地图文件或校园演示视频。生成清单见 scripts/package.py。
* 本地工程包提供完整建模数据、音轨、可编辑工程和输出供核验。参考照片、原始下载、环境及半成品不随包复制。项目 Git 含地理数据，公开通用包时勿将完整工作目录或 Git 历史一起上传。
* [《地图管理条例》](https://xzfg.moj.gov.cn/front/law/detail?LawID=421) 与 [政务服务地图审核事项](https://gjzwfw.www.gov.cn/fwmh/item/v3/item_11100000MB032716991000115035000.do) 是公开使用前的核对入口。涉及真实位置的整体场景、导览和影片要依据实际用途核对地图内容、展示和审核适用性。这里没有为校园三维成果取得审图号，未判定其是否属于例外。涉及正式宣传、品牌或商业投放时，另核对学校标识和建筑表现授权。通用素材许可不替代这些核对。

### CMAB 独立诊断

[Zhang、Zhao 和 Long，CMAB 2025](https://doi.org/10.6084/m9.figshare.27992417.v2)，[镜像与许可](https://huggingface.co/datasets/DannHiroaki/China-Building-Footprints-CMAB-Mirror)，CC BY 4.0。窗口筛选、投影、求交、取重心偏差和高度差为本项目处理。交叠比较包含 © OpenStreetMap contributors，ODbL。原始 Shapefile 不入仓库，建筑模型及纯组件包均不采用 CMAB 网格、高度或坐标。公开组件白名单不包含对照表。

### 第十四版起的校名、校徽与牌匾

[学校章程](https://www.hdu.edu.cn/_upload/article/files/b7/db/2cf6e5fe45638547b298779cf9ae/55ce5b6d-153c-45ea-a115-2df785dc1e9a.pdf#page=18)第五十八条说明学校拥有标识专有权。规范下载页不等于开放版权许可。南门和体育馆校名、校徽等仅作本地建筑研究。含这些标识的缓存、网格、场景、图片、视频和本地备份均排除于公共组件许可之外，正式发布须另核授权。原 ZIP 和 AI 不入库。校徽之外的小字使用 Noto Sans CJK SC Bold，© 2014–2021 Adobe，SIL OFL 1.1，改名子集沿用同一许可。门楣笔画由本项目依据实拍独立近似绘制。

### 信智楼的替代字体

[Ma Shan Zheng](https://github.com/google/fonts/tree/main/ofl/mashanzheng) © 2018 The Ma Shan Zheng Project Authors，SIL OFL 1.1。仅取四教中文十个字和空格，改名 FourthHallBrush，继续依 [原许可](docs/OFL-MaShanZheng.txt) 使用。子集 assets/props/FourthHallBrush.ttf 的 SHA-256 为 `3c7cd9131fa3512383f0f40a315ecd63cad2d24e3061d986ebbf7a34adac90a5`。第十六版起此许可也存入场景说明。英文沿用 Adobe 的 Noto Sans CJK SC Bold 子集。校徽与原稿仍受上面的标识边界约束。

### 补充高度研究

[Che 等，3D-GloBFP 第三版 Part X](https://doi.org/10.6084/m9.figshare.28906499.v3) 按[本版许可记录](https://api.datacite.org/dois/10.6084/m9.figshare.28906499.v3)标注 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。在本地投影、筛选、逐栋比较并四舍五入。[Papini、Rao 和 Egger 的城市建筑时序](https://doi.org/10.7910/DVN/3LTFEW) 标注 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)，提取杭州五年统计。关联的校园轮廓仍归 © OpenStreetMap contributors，ODbL 1.0。相关对照表保留来源与原始权利说明。二者均不进入通用组件包。

第 28 版起部分远景的参数采用上述 Che 等 3D‑GloBFP、Wu 的 CNBH 与 Papini 等杭州面板的筛选和分档结果。处理包括按既有轮廓求覆盖、取正值分位数、比较可信度及归并层高。原始数据不进入公开的通用资产包。完整工程中的 credit 和数据版本须与 SOURCES.md 一同保留，地理信息和视觉识别材料的公开使用范围须另核。

第 29 版的外围选区及其元素来自 © OpenStreetMap contributors，按 [ODbL 1.0](https://www.openstreetmap.org/copyright) 记录。`horizon-29.csv` 以 Che 等 2020 年 [3D-GloBFP Part X v3](https://doi.org/10.6084/m9.figshare.28906499.v3) 为基础进行筛选、缩小、取整和修改高度，原数据采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。交叉对比所用来源与使用边界详见 SOURCES.md。不同来源许可分别保留。完整地理工程仍限本地研究，公开通用包排除这些数据、数据库派生物及其网格。

### 车库门楣楷书

`assets/props/XiashaBrush.ttf` 为 [Ma Shan Zheng](https://github.com/google/fonts/tree/main/ofl/mashanzheng) 的改名子集，© 2018 The Ma Shan Zheng Project Authors，沿用 [OFL 1.1](docs/OFL-MaShanZheng.txt)。只保留八个字和空格。`scripts/letterpress.py` 可由本地原字体生成，源 SHA-256 为 `6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb`。子集为 `adff8720d2d0ab7293c2d78d19d7a1998cbab3cd2261603f52c27e0e513330c8`。立体牌面的字形来自该子集或上文所列 Noto Sans CJK SC Bold。校内原始照片、视频及第三方商标均不随可公开组件包提供。

### 第 65 版影片与全景

《湖面的一天》由 [score_dawn.py](scripts/score_dawn.py) 合成音符、空间响应、环境声和拟音，未引入第三方样本或现场录音。影片字幕与封面使用本机 Noto 字体渲染，字体安装包未附。四幅新增天空的署名、作者链接、摘要和规格见[天空清单](data/metadata/skies.json)，遵循前述 Poly Haven CC0。视口检查只调用本机已装的 Blender 和驱动，未随包附带显卡运行库、插件或桌面截图。

全景和示意图与校园工程同为本地研究成果。图中轮廓和道路以 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 的 ODbL 1.0 数据为基础，校正和简化过程见 [tour.py](scripts/tour.py)。保留 3D-GloBFP 的来源与改编说明。授权情况不明的实拍图片、视频、完整地图下载、校徽原始文件及私有对照网页不进入交付归档。仅白名单中的通用组件进入独立公开仓库，不将校园仓库的历史、真实地理选区或标识转入该仓库。

## xiasha67 本地正片

第 67 版 1920 正片由同一 Blender 场景、Cycles 原生渲染、原创 `audio/through-flight` 合成器配乐和本地 ASS 字幕组成。配乐不含第三方采样。EPDM、读书园、人物和藤廊树列是程序化推断。校方照片、校名、校徽和建筑标识只保留本地研究用途，具体分发边界见公开校方规范和本文件前文。第 67 版尚未上传 GitHub。

## 入口及对照稿

第 69 版石刻使用与先前版本相同的本地校名和标识资料。实拍、再现校名校徽的几何、印记与字形以及完整校园留在本地研究范围。无叠字对照另附 CREDITS.txt 和视频元数据，公开时须在观众可见的位置随片提供相应署名及链接。通用组件白名单没有增加校徽、校园资料和对照影像。

## 逐光 · 第 72 版

完整校园、工作包、逐帧剪辑包及实拍核对页均为本地研究资料。独立 Courtyard 仓库的发布清单保持不变。打开工程、做二次剪辑和发表作品时，请区分以下权利。

* **音乐**　'Born Of The Sky' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au
  [原作](https://www.scottbuckley.com.au/library/born-of-the-sky/) © 2025 Scott Buckley，适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本片剪取乐句，调整连接、音量与响度，并加入合成拟音。保留曲名、作者、发布页、许可及改编说明，视频平台请在简介等观众可见处一并列出。请勿把音乐登记成自己的内容指纹。包内无原版 MP3。混音和嵌入音乐的作品仍受音乐许可约束。
* **人物与动作**　所选 hm08 底模、参数形态、衣物、发型、跑鞋与皮肤等可核验的 CC0 数据见 [下载与校验脚本](scripts/campus_assets.py) 所读清单及 [来源记录](SOURCES.md)。CC0 限明确标注的资产，不代表 MPFB、Rigify、Blender 或插件代码的许可。角色均为虚构。参考 [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/) 的站姿出发样本，使用重新编排的起跑与加速动作。原始 ASF、AMC 文件不随包提供。

  The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
* **覆盖与高度**　保留上文 OSM、3D-GloBFP、CNBH 与 Papini 等的署名和改编说明。2018 年杭州高度数据只在授权下载者的工作区用于比较，没有转存至场景、影像、ZIP 或通用组件库。感谢国家地球系统科学数据中心（https://www.geodata.cn）提供数据支持。引用与订单限制见 [来源记录](SOURCES.md)。
* **场景、影片和核对页**　校名、校徽、牌匾、字体、地理派生物及相关图像各有权利边界。成片旁的 `CREDITS.txt` 包含视频容器里的完整署名，含混音工程原有的署名及周边楼高数据说明。对外发表时需结合用途和地区核对权利。原始照片与视频素材保留在本机。以 `HDU-inspect-` 命名的本机核对页不进入归档。

* **降噪依赖**　可选的 [Open Image Denoise 2.5.1](https://github.com/RenderKit/oidn/blob/v2.5.1/LICENSE.txt) 自带 Apache 2.0 许可。本仓库提供本地构建步骤，下载的原始代码、修改过的上游文件和动态库均不分发。构建保留许可与修改标注。若另行再分发本地构建，须保留许可、归属、源文件修改标注并核对各设备依赖。

* **可选运镜预演**　使用系统的 [Embree 4.4.1](https://github.com/RenderKit/embree/blob/v4.4.1/LICENSE.txt)，Apache-2.0。未捆绑 Embree、示例代码、编译器或动态库。单独生成的试剪片与正式影片使用同样的音乐和地理数据，保留相同的使用限制与署名。

* **文一苑题刻**　`assets/props/WenyiBrush.ttf` 来自 [Ma Shan Zheng](https://github.com/google/fonts/tree/main/ofl/mashanzheng)，© 2018 The Ma Shan Zheng Project Authors。由 [vine_letter.py](scripts/vine_letter.py) 取「藤廊寄梦」和空格，改名并继续随附 [SIL OFL 1.1](docs/OFL-MaShanZheng.txt)。子集 SHA-256 为 `894289ed18b44becfaf86643c2f8634b8bab872e5667fe1da11dd007c71eebfc`。原字库摘要同上文 XiashaBrush。题款及印章未描摹。几何与字形仅作近似。
* **文一苑实拍与影片**　五张私人照片、源文件名、设备信息、图像登记表、缩略图和嵌图页面仅供本机核对。不要转发 `HDU-vine-` 或 `HDU-field-` 页面。离线工作包只收模型视角页 `HDU-arbor-`，同样受地理与校方标识等限制。单镜片段和配乐依照正片的授权及署名，剪出片段需保留来源并说明截取。未将 fSpy 代码、原始参考工程或网络缓存放入交付包。

## 第 73、74 版网页与三版工作副本

* [第 74 版三维漫游](output/HDU-walk-xiasha74.html)和[第 73 版原件](output/HDU-walk-xiasha73.html)包含校园模型的网格、材质派生层、道路和建筑信息。平面和路线基于 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 数据，适用 ODbL。材质所用 Poly Haven CC0 贴图与原始权利信息见 [SOURCES](SOURCES.md)。网页不嵌入 three.js、Recast、meshoptimizer、Embree、SciPy、Chromium、Playwright、FFmpeg 或它们的二进制程序。
* [看片页](output/HDU-Through-the-Lens.html)链接私有工作副本内的正片、单镜、模型和复核图。浏览器可离线打开，不表示可上传公开网站。附带私人参考入口的 `-private.html`、实拍对照、历史影片对照和现场照片留在原工作机。打包规则见 [package_arbor.py](scripts/package_arbor.py)。
* 第 74 版图书馆、东南侧林带、图册和正片沿用同一组许可。人物衣物、发型与身体依据核准的 MakeHuman CC0 资产调整。校内参考只用来核对机位、结构、颜色和相对尺度。包内的建筑对照为旧、新两版模型渲染。参考影像、下载缓存和特征提取模型均未打包。
* 可按组件许可单独使用的内容见 [Courtyard](docs/COURTYARD.md)。打包校园时合并存储重复依赖并不会改变任何原始许可。不要将校园工作包、原库历史或本机备份误作通用组件发布。

## 第 76 版的校内中轴

* 整校 Blender 文件、离线 3D 网页、路线、工作包与无损剪辑包仅作本机重建研究。它们包含地图衍生数据、校内标识或其渲染结果。影片与截取的独立短片均保留曲目信息、地理来源、修改说明和许可链接，见同目录的 `CREDITS.txt` 及 MP4 元数据。单独截短音轨沿用正片配乐，首尾有声音淡化。对照片左边为第 74 版，右边为第 76 版。
* 实拍对照只在原机生成。校方图库网页只作证据链接。工作包排除照片、私有手册、检索权重和网络缓存。试拍与渲染原始序列另存。用于公开分发的独立组件仍以 [Courtyard 清单](docs/COURTYARD.md) 为限。
* 双机位四季图、封面和影片来自同一套校园模型，沿用本节限制。第 74 与 76 版的八秒并排片只含两版渲染和一条授权配乐。依赖 65、68 版旧片的运镜选择页及历史帧库仅留在原工作机。图片与页面中出现的校名、题字和标志不代表学校认可或授权。

### 《风起下沙》独立剪辑

本次纯音乐为按本片创作计划使用 OpenAI Sound 生成的原创录音，保留独立的制作与混音记录。原版《逐光》的音乐授权和署名仍随原版及其剪辑保留。《风起下沙》仅使用本项目独立的风声、校园和运动拟音分轨，配乐单独制作。新片署名与地理、人物、厂商素材的来源说明随片保存在 `output/xiasha76-wind/CREDITS.txt`。本地试听音轨、校园、含音乐的场景和媒体不纳入通用组件的公开许可。
