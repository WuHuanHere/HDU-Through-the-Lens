# Courtyard · 庭院构件库

用 Blender 5.3.1 或兼容版本打开 assets/library/Courtyard-03.blend。文件使用米。22 个已标记对象和 45 个材质分别放在 Plants、Furniture、Figures、Architecture 和 Materials 分类。将 assets/library 作为 Blender 资产库目录添加，即可按类别追加或链接。单独打开时，展示地面和相机是辅助物体。

九种植被、五种街具、四个人物和四个立面模块由 Python 在局部坐标生成。立面模块有薄背墙，作为外观组件使用。人物只做比例参考。可用各材质节点内的 Wetness 和 Night light 值调整表面与发光。生成器和几何可修改，打包版材质无需联网。音频目录内有《过廊风》的乐器、环境声分轨和 48 kHz 立体声混音。

在工程根目录安装 requirements.txt 中的依赖。使用干净输出目录重建时，将已存在的 Courtyard-03.blend 复制到另一个位置，例如另开一个空目录，只复制 scripts、assets/cache、requirements.txt 和 data/metadata。接着运行以下命令。

```bash
python scripts/components.py
blender -b --factory-startup --python-exit-code 1 -P scripts/library.py
python scripts/score.py --out audio/new
```

缺少纹理缓存时，可先执行 `python scripts/surfaces.py`。程序从 Poly Haven 公开下载地址获得指定文件，并检查 data/metadata/surfaces.json 中的 MD5。

代码、原创通用几何、程序节点、合成配乐与音效采用随附 MIT 条款。漫反射、粗糙度、位移和可选天空来自 [Poly Haven](https://polyhaven.com/license)，这些文件遵从 CC0。随附清单包含逐件下载链接和校验码。本包不包含地理数据、校园专属模型、识别标志、参考照片或商业地图服务素材。第三方运行环境需单独安装。
