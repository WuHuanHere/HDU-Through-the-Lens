# HDU Through the Lens

**Courtyard 03** 是杭州电子科技大学下沙校区三维重建研究的公开组件库。可以在 Blender 里拆开立面、树木和街具，也可以从 Python 修改尺寸、生成网格、编辑材质，再合成一段带环境声的原创配乐。

[打开 Blender 资产库](assets/library/Courtyard-03.blend) · [听《过廊风》](audio/through-01/master.wav) · [查看材质来源](data/metadata/surfaces.json) · [许可](LICENSE)

![程序生成的独立构件，包含教学楼立面、树木和街道设施](Preview.png)

*图中为通用构件的排列展示，单位为米。*

## 直接使用

下载仓库后，用 Blender 5.3.1 打开 [Courtyard-03.blend](assets/library/Courtyard-03.blend)。贴图已经内嵌。也可在偏好设置的文件路径中添加 `assets/library` 目录，在资产浏览器中选择 Courtyard。拖放资产后可以继续编辑几何与节点。

| 目录 | 提供的内容 | 生成器 |
| --- | --- | --- |
| Architecture | 4 组教学、居住、竖向遮阳和餐厅立面，含门窗和薄背墙 | [facade.py](scripts/facade.py) |
| Plants | 9 种树木、灌木和草丛 | [botany.py](scripts/botany.py) |
| Furniture | 5 种街具，含双头路灯、单车和排水格栅 | [furniture.py](scripts/furniture.py) |
| Figures | 4 个人体比例参照物 | [furniture.py](scripts/furniture.py) |
| Materials | 45 个材质资产，保留可调节点 | [shaders.py](scripts/shaders.py) |
| audio/through-01 | 32 秒、48 kHz 立体声。音乐、环境声、预混和 24 位母带 | [score.py](scripts/score.py) |

场景里的地面、相机和灯光用于检查。选中模型后可以在着色器编辑器中查找 `Wetness` 和 `Night light`，调节支持这些参数的材质。原声由振荡器、滤波噪声和合成环境声构成，不依赖音色包。

## 验证与重建

建议使用 Python 3.14 和 Blender 5.3.1。在仓库根目录执行下面的命令。第一项只需 Python 标准库，会验证清单中的文件摘要和各纹理的校验码。最后一项会在临时目录生成网格、重建并重新打开资产库，核对资产数量、目录、内嵌纹理和 3 个音轨。原有工程和音频保留。

```bash
python scripts/kit_verify.py
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/kit_verify.py --rebuild
```

Windows 可用 `.venv\Scripts\Activate.ps1` 激活环境。若 Blender 未加入 PATH，可将 `BLENDER` 环境变量设为可执行文件的绝对路径。

## 修改模型

在空目录中放入本仓库的 `scripts`、`assets/cache`、`data/metadata` 和 `requirements.txt`。在 [components.py](scripts/components.py) 调整开间宽度或层数，然后依次执行下面的命令。外部 Python 只输出数值数组和 JSON 元数据。Blender 后台脚本以 `allow_pickle=False` 读取 NPZ，创建带分类的资产库。代码会拒绝覆盖已存在的库。

```bash
python scripts/components.py
blender -b --factory-startup --python-exit-code 1 -P scripts/library.py
python scripts/score.py --out audio/new
ffmpeg -n -i audio/new/premix.wav -af volume=5.28dB -ar 48000 -c:a pcm_s24le audio/new/master.wav
```

仓库已附离线贴图。需要恢复缺失缓存时可运行 `python scripts/surfaces.py`。修改后应在新副本重新构建。校验清单对应原始发布版。

## 公开范围

这是独立的非官方研究。公开部分使用局部坐标，包括可独立复用的程序、网格、材质和音频。校园实景研究涉及地理数据、校方识别标志和第三方参考影像，这些内容及整校场景、影片另行管理。通用库可以在无校园数据的环境里完整重建。

自制代码、网格、节点和原创声音按 [MIT](LICENSE) 发布。天空与材质贴图来自 [Poly Haven，CC0](https://polyhaven.com/license)，[清单](data/metadata/surfaces.json)含每个文件的地址、大小与 MD5。第三方软件请按其各自许可安装。
