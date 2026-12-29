# 构建、编辑与复验

[中轴镜头](AXIS.md)给出第 76 版的机位与检查结果。[影片制作](PRODUCTION.md)分别记录各版的采样与后期。[网页漫游](EXPLORE.md)有单独的离线复建方法。本文后半保留早期操作，其中的旧版母带、带字剪辑、试渲分辨率和历史帧号不适用于当前正片。

下列命令在仓库根目录的 Bash 执行。第一次重建推荐在新目录中使用新版本号。直接使用现成的浏览工程只需要 Blender。随同的 ZIP 解压到普通路径，保留相对目录。执行 `sha256sum --check --quiet SHA256SUMS` 验证已解压的内容。

## 第 76 版的离线重建

重建时保留原有的三份配乐母带。在根目录运行 `python scripts/axis_audio.py`，逐个核对 32、64、96 秒的双声道 48 kHz WAV 及第 76 版混音输入。缺失时从同版私有归档恢复。音乐、拟音与署名须按[混音记录](../output/xiasha76-sky/CREDITS.txt)一并保留。离线装配只读这些输入。

### 配置独立环境

直接看影片、打开现成场景或使用本地网页都不需要安装 Python 依赖。下面是本版在 Linux x86-64 上复验用的环境。把虚拟环境建在解压目录以外的新位置，安装依赖时需要包源或完整的本地 wheel 缓存。完成安装后，校园装配只读取本地输入，不访问地图服务或原始实拍。

```bash
set -euo pipefail
envdir="$(mktemp -d)/hdu"
uv venv --python 3.14 "$envdir"
export PY="$envdir/bin/python"
uv pip install --python "$PY" -r requirements.txt
"$PY" -c 'import sys; print(sys.version, sys.prefix)'
export HDU_SANS_FONT=/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc
export HDU_FONT_INDEX=2
test -f "$HDU_SANS_FONT"
command -v blender ffmpeg ffprobe node
```

本机用 uv 0.13.1 和 CPython 3.14.10 建立了不共享系统软件包的环境。13 个直接依赖连同间接依赖共 21 个包。也可用 `python3.14 -m venv "$envdir"` 建环境，再用该环境的 `python -m pip install -r requirements.txt` 安装。Blender 5.3.1 自带的 Python 只负责场景操作。影片读回使用 FFmpeg 与 ffprobe 9.1，网页漫游复核使用 Node.js 26.15.0。重新做运动分析与浏览器测试时，分别另备 OpenCV 和 Playwright 环境。

门牌与指示牌采用 Noto Sans CJK Bold 的简体中文面。本机 TTC 的 SHA-256 为 `faa5f3656a78b2e2d450d27fe8382c778bc2b6bb5ea29c986664a6a435056ceb`。路径不同时只改 `HDU_SANS_FONT`。替换字体或更改字面索引会改变几何，需另存版本并复查招牌。包内 `assets/props/XiashaBrush.ttf` 是另备的题字子集。

### 先核验已有成果

看片直接打开 `output/HDU-axis-xiasha76.html`。独立整校工作包包含模型、素材、源码、便携手册、影片和按 MP4 切段的轻量剪辑。逐帧包提供同样时长的三种时间线。原光比版含 2,304 张 PNG，四镜版替换 504 张，六镜终剪替换 840 张。未改动的图片只存一份，合计 3,144 张。两包分别解到独立空目录，保留各自的文件结构。以下复验均在解压根目录执行，Python 依赖可装在目录之外。请先检查 SHA256SUMS，再运行脚本。

| 内容 | 在哪个目录 | 复验命令 |
| --- | --- | --- |
| 逐项核验文件 | 各自的根目录 | `sha256sum --check --quiet SHA256SUMS` |
| 重建输入、校区、媒体和网页 | 整校工作包 | `python scripts/package_sky.py xiasha76 --width 1920 --verify-local` |
| 摄影机路径与剪辑 | 整校工作包 | `python scripts/test_axis.py` 和 `python scripts/test_axis_delivery.py` |
| 四季画面和同机位原图 | 整校工作包 | `python scripts/axis_uhd_finish.py check` 和 `python scripts/axis_plates.py check` |
| 终剪与四镜版的逐包对照 | 整校工作包 | `python scripts/final76.py print check` 与 `python scripts/final76.py movie check` |
| 对齐整片与六段原生单镜 | 整校工作包 | `python scripts/playback76.py` |
| 终剪与原版的全尺寸暗部和高光 | 整校工作包 | `python scripts/master_levels76.py` |
| 两套三维文件与楼栋取样记录 | 整校工作包 | `python scripts/building_grid76.py check`，完整复测见下 |
| 渲染批次统计和携带的摘要 | 整校工作包 | `python scripts/cache_cost76.py --check`，原始批次和原生帧留在工作机 |
| 终剪和四镜版的图序列与效果 | 逐帧包 | `python scripts/final76.py frames check` 与 `python scripts/frame_edit.py check` |
| 无损剪辑的实际媒体和音轨 | 逐帧包 | `blender -b --factory-startup -t 4 scenes/xiasha76-cut-frames.blend --python-exit-code 1 -P scripts/cutting_room.py -- xiasha76 --method frames --width 1920 --verify` |

整校工作包中的 `LOCAL.txt` 记录制作时的源码提交。运行 `--verify-local` 无需 Git 或原始渲染缓存。无损包中的画面已做逐镜降闪处理，保留源分辨率和三维帧号。各份剪辑的第 1 帧都对应三维第 56001 帧。音轨从相同的 48 kHz 立体声母带读取。一份剪辑的速度、转场或片长更改不会自动传到另一份。

### 怎么确认重建的是同一座校园

在解压根目录运行 `python scripts/axis_rebuild.py`，可核对[发布时留存的离线复建记录](../data/metadata/xiasha76-rebuild.json)。使用 `scripts/rehearse.sh` 得到独立的空目录重建结果后，可加 `--against`，参数是日志中 `Rehearsal` 一行给出的目录。保留原目录及其中的 NPZ。

本机验证使用 144 项冻结输入，比较了 12,965 个解压后的数组成员。成员名和内容都参与摘要，压缩顺序与时间戳不参与。两次装配分别重开母版与漫游版，四份文件的网格指纹一致。另核对 8 份清单和 6 个声音文件。14 份检查记录涵盖飞行、藤廊、连廊、中轴、季相、东西步行线、导航位置与比例。凡记录里包含场景摘要，先验证它指向本轮保存的文件，再对比测量值。这能区分保存时间、会话信息和实际几何差别。

### 在解压后的工程里复验

从整校包根目录调用 Bash。某些解压程序不恢复可执行位，内部装配脚本也使用 Bash 调用。整校包与逐帧剪辑包各自解压到空目录，分别保留自己的 `SHA256SUMS`。重建需要本机可用的 Blender、外部 Python 环境和下文列出的字体。

```bash
export PY="${PY:-$PWD/.geo/bin/python}"  # 优先沿用上一步的独立环境
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
export HDU_SANS_FONT=/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc HDU_FONT_INDEX=2
sha256sum --check --quiet SHA256SUMS
"$PY" scripts/package_sky.py xiasha76 --width 1920 --verify-local
bash scripts/rehearse.sh xiasha76
```

复建会把本次工作放在新的 `scratch/rehearsal-*` 目录。看到 `OFFLINE REBUILD OK` 后，执行 `"$PY" scripts/axis_rebuild.py --against "$other"`，其中 `other` 取日志中本次 `Rehearsal` 之后的完整路径。两次保存的 Blender 文件可能有不同的会话信息。比对时按网格、数组、路线与机位的检查结果和声音逐项核对。

### 重查已保存的建筑网格

在物体模式按楼名编辑的方法见[楼栋选择](EXPLORE.md#从楼名找到可编辑网格)。下列操作使用两个独立的后台进程，不写入三维文件。先在外部 Python 中按本版校正轮廓取点，随后由 Blender 从两份场景读取对应网格。在另一个新目录中重复时替换 `work`。

```bash
set -euo pipefail
work=scratch/probe-buildings-76
"$PY" scripts/building_grid76.py check
"$PY" scripts/building_grid76.py prepare "$work"
for scene in xiasha76 xiasha76-explore; do
  blender --factory-startup -b "scenes/$scene.blend" -t 3 --python-exit-code 1 \
    -P scripts/navigate.py -P scripts/building_select76.py -P scripts/check_buildings76.py \
    -P scripts/check_contacts76.py
  blender --factory-startup -b "scenes/$scene.blend" -t 3 --python-exit-code 1 \
    -P scripts/building_grid76.py -- probe "$work"
done
"$PY" scripts/building_grid76.py compare "$work"
"$PY" scripts/building_plate76.py "$work" --check
```

首次制作新版本时，将 `building_grid76.py record "$work"` 放在两次探测之后，生成该版本的新报告，再运行 `building_plate76.py "$work"`。这两步均拒绝覆盖已有结果。现有脚本只接受第 76 版，请在独立副本中更新版本、对象归属和清单后再对新模型使用。

### 重新装配

直接查看可用 Blender 5.3.1 打开 [xiasha76-explore.blend](../scenes/xiasha76-explore.blend)，或在根目录运行 `bash scripts/open.sh xiasha76` 启用导航面板。要重建同版，在独立副本里使用与下节相同的输入、字体和 Python 环境。程序在版本 76 选择中轴运镜，75 是早期试验。改变版本号前务必检查装配和时间轴分支。

```bash
set -euo pipefail
export PY="${PY:-$PWD/.geo/bin/python}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MALLOC_ARENA_MAX=3
export HDU_SANS_FONT=/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc HDU_FONT_INDEX=2
"$PY" scripts/test_axis.py
v=xiasha76
test ! -e "scenes/$v.blend" && test ! -e "scenes/$v-explore.blend" && test ! -e "renders/$v" || exit 1
"$PY" scripts/inventory.py --edition 76
"$PY" scripts/fit.py
"$PY" scripts/worker_memory.py bash scripts/make.sh "$v" --edition 76
"$PY" scripts/worker_memory.py bash scripts/studio.sh "$v"
"$PY" scripts/vine_fit.py >"data/metadata/$v-proportions.json"
bash scripts/sky76.sh qa
"$PY" scripts/verify_stage.py --study "$v"
```

上面的 `worker_memory.py`、诊断和生产封装针对本机 Linux 上使用 oneTBB malloc 的 Blender、OptiX 和已核验的 OIDN 库。普通机器可直接执行 `bash scripts/make.sh xiasha76 --edition 76`、`bash scripts/studio.sh xiasha76` 和 `HDU_QA=study bash scripts/qa.sh xiasha76`。参数和设备的说明见[制作说明](PRODUCTION.md)。请先在小场景中核对设备是否可用。

首次导出位置表必须晚于飞行审计。第 76 版的 `qa.sh` 会先检查母版和漫游版的实际相机插值，再调用导航面板的导出检查。已有同名位置表和重建后的场景摘要不同时，保留旧表，改用空目录。复查两版几何差异时需要同时具备 74 和 76 两个外部 NPZ，执行 `"$PY" scripts/axis_delta.py`。复查整校配准还要运行 `bash scripts/sky76.sh views`。单用该版工程不需要第 74 版 NPZ。

## 第 74 版的离线重建

直接编辑请另存 [74 版漫游工程](../scenes/xiasha74-explore.blend)。先安装 [Python 依赖](../requirements.txt)、Blender 5.3.1、FFmpeg 与简体中文字体。工作副本保留通过许可检查的输入、音轨和字体子集。复建请用原版字体文件，外部 Python 和 Blender 自带 Python 保持分开。以下是原工作机的路径和集合字体序号。其他系统请按实际安装位置设置。

```bash
set -euo pipefail
export PY="$PWD/.geo/bin/python"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MALLOC_ARENA_MAX=3
export HDU_SANS_FONT=/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc HDU_FONT_INDEX=2
"$PY" scripts/verify_stage.py --study xiasha74
"$PY" scripts/library_delta.py | cmp - data/metadata/xiasha74-library-delta.json
bash scripts/rehearse.sh xiasha74
```

最后一步在 `scratch/rehearsal-*` 里创建空目录。脚本复制重建输入，排除 74 版已有的场景、生成图和检查结果，保留原目录。外部 Python 重算投影与网格，用禁用对象反序列化的 NPZ 交给 Blender。依次装配母版与漫游版，重开后检查摄影机、藤廊、入口、材质、导航和两条路线。比较数值数组与报告时，每个场景的 SHA-256 均从对应文件独立复算。Blender 内部会话信息可能使两个文件字节不同。成功末行是 `OFFLINE REBUILD OK`。

### 在副本里做新修订

1. 核对 [建筑清单](../data/metadata/buildings-xiasha74.csv)、[变更记录](../data/metadata/xiasha74-library-delta.json)与[取景说明](LIBRARY.md)。改动外形或铺装前给地理输入和旧场景另做快照。几何修改落在相应的建筑、铺装、家具或植被模块里。
2. 以下示例在拥有相同基础数据的**独立工作目录**运行。选择尚未使用、已有相应脚本支持的修订号。不要在打包交付或工作机的已验收件上就地运行。

```bash
e=${NEW_EDITION:?choose a supported, unused revision}
v=xiasha$e
test ! -e "scenes/$v.blend" && test ! -e "scenes/$v-explore.blend" && test ! -e "renders/$v" || exit 1
"$PY" scripts/inventory.py --edition "$e"
"$PY" scripts/fit.py
bash scripts/make.sh "$v" --edition "$e"
bash scripts/studio.sh "$v"
"$PY" scripts/vine_fit.py >"data/metadata/$v-proportions.json"
HDU_QA=study "$PY" scripts/worker_memory.py bash scripts/qa.sh "$v"
if [[ ! -e "data/metadata/$v-positions.json" ]]; then
  blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 \
    -P scripts/navigate.py -P scripts/check_navigation.py -- --export-positions
fi
```

3. `qa.sh` 已调用 `proofs.sh` 与 `reverse.sh`，还会审查两份已保存的场景、实际步行插值与净空、运动员接触、快门边界、八种天气和全部剪点。仅有 253 张诊断图时可执行 `verify_stage.py --study`。完整取景页还要用相同版本补足 86 个配准角度。照片复核页仅在有原始许可资料的工作机生成。
4. 74 版给出的 339 张诊断图与 4K 封面分开保存。复核已有诊断时从下面的目录清单选图，避免误把封面算进诊断。修改机位或网格后不要复用旧版图像、签名、时间轴或缓存。

```bash
PYTHONPATH=scripts "$PY" - <<'PY'
import json
from pathlib import Path
from package_sky import diagnostic_entries
from study_record import record
v="xiasha74"
result=record(v,diagnostic_entries(v))
assert result==json.loads(Path("data/metadata",v+"-gallery.json").read_text())
print(len(result["images"]), "checked")
PY
"$PY" scripts/reference_receipt.py xiasha74 --check
"$PY" scripts/place_editions.py --check
```

### 8 GB 显卡上的配准角度

原机直接用 GPU 降噪拍摄 `Gateway06` 时遇到 OIDN 显存不足。该次没有有效图，失败日志与通过的日志分开保存。保留 24 采样、原始传感器画幅和 OptiX，给降噪器设置 300 MB 的内部工作量预算，最后的合成节点转至 CPU 全精度运行。实际显存还包括场景、光追结构和其他工作区。这个参数不限制整张显卡的用量。

原机用匹配安装库的 OIDN 2.5.1、Linux、oneTBB、systemd 用户作用域。可选构建详见[制作说明](PRODUCTION.md)。完成 `qa.sh` 后，在新版本空的配准目录上运行下面的命令。除调用本地降噪库外，脚本只在子进程中设置环境。先前 73 版默认设置的流程另列在下节。

```bash
"$PY" scripts/oidn_budget.py --check
run=$(mktemp -d "scratch/$v-views-XXXXXXXX")
bash scripts/reference_budget.sh "$v" >"$run/first.log" 2>&1
bash scripts/reference_budget.sh "$v" "$run/first.log" >"$run/rest.log" 2>&1
logs=("$run/first.log" "$run/rest.log")
"$PY" scripts/resume_stills.py "$v" "${logs[@]}" --inspect
"$PY" scripts/study_record.py "$v" "scratch/$v-gallery.log" "${logs[@]}"
"$PY" scripts/reference_receipt.py "$v" "${logs[@]}"
"$PY" scripts/verify_stage.py --study "$v"
"$PY" scripts/sky_book.py "$v" --draft
```

批次中断后只传入包含已接收图像的配准日志。后续用 `HDU_REF_BATCH=2 bash scripts/reference_budget.sh "$v" "${logs[@]}" >"$run/next.log" 2>&1`。再把有新增有效图的 `next.log` 加到数组末尾，复查全部记录。如果首张即失败，先核对日志与文件夹，空目录可直接重试首张。工作包中的复验读取图片和数值记录，无需原始进程日志。

检索结果由原工作机另行计算。在齐备三版配准图和反向图、74 张已核准的独立图像文件及指定权重后，用 `OPENBLAS_NUM_THREADS=1 "$PY" scripts/place_editions.py --model 权重文件.safetensors`。只向尚不存在的 `xiasha74-retrieval.json` 写入。保留相同来源、裁切方法和候选顺序。校方资料和同一视频的不同帧存在关联，结果不能代替独立盲认。

### 复查第 74 版的原尺寸图册

先运行 `"$PY" scripts/library_book.py --check`。它从[取景记录](../data/metadata/xiasha74-library.json)追到母版、相机与渲染源码，解码九张完整 PNG，再按两版整校检查表核对图册内的五对画面。这个步骤无需本机实拍、Blender 进程或原始渲染日志。

如需重拍，在单独的工作副本使用同版母版和校验清单，保留旧的图像、输出目录和日志。下列命令适用于原机的 Linux、OptiX 和已核验的 OIDN 2.5.1。先做独立小样，后拍正式图。只需研究一个视角时可在第一条摄影命令后加 `--plates UnderPorch-sun`。同一批次内的所有视角均需相同的场景和渲染设置。

```bash
export TMPDIR="$PWD/scratch/library-tiles"
mkdir -p "$TMPDIR"
"$PY" scripts/oidn_budget.py --check
photo=("$PY" scripts/worker_memory.py "$PY" -u scripts/library_plates.py xiasha74 --oidn-300)
"${photo[@]}" --trial
"${photo[@]}" --cpu-denoise
"${photo[@]}" --cpu-denoise --verify --publish
"$PY" scripts/library_book.py
"$PY" scripts/library_book.py --check
```

长边 3,840 的竖幅有 1,180 万像素，超过同长边 16∶9 画面的像素数。首次用 GPU 降噪时显存不足。仅把降噪移到 CPU，整幅路径追踪仍遇到了 CUDA 错误。正式方案让 Cycles 按 1,536 像素切块，临时数据落在项目盘，依次启动独立进程，使用 CPU 高质量 OIDN 和 CPU 全精度合成。日志里的 `TILE 4096` 是公共启动参数，摄影脚本设定后会再记 `PHOTO TILE 1536`。分块没有改变焦距、构图、分辨率或采样数。按同样设置恢复时，脚本会重验先前的输出。先把失败的 `attempt-*` 目录连同日志移到独立位置，不能把其中的 PNG 手动补到成品目录。

上述 `--publish` 仅向工作副本的 `output` 和 `data/metadata` 写本地文件。重建副本需单独留存原来的 `output/xiasha74-library`、图册和 `xiasha74-library.json`，不能把另一轮渲染的日志和旧原图配在一起。

## 第 73 版的整校对照

片源与诊断分开保存。第 72 版含正式影片，参见[制作与恢复](PRODUCTION.md)。第 73 版按[文一苑现场记录](ARBOR.md)修订整校，保留相同的机位与剪辑顺序。先读[全部机位和采样清单](../data/metadata/xiasha73-gallery.json)，再打开[整校取景手册](../output/HDU-review-xiasha73-draft.html)。原工作机可另开[实拍对照](../output/HDU-inspect-xiasha73-draft.html)。校准配对和分镜页上辅助说明用的照片是两套不同的比较。

已有工作包可直接复核。使用外部 Python，保持断言开启，不需要安装 Blender 插件。

```bash
.geo/bin/python scripts/verify_stage.py --study xiasha73
PYTHONPATH=scripts .geo/bin/python - <<'PY'
import json
from pathlib import Path
from study_record import record
version = "xiasha73"
expected = json.loads(Path("data/metadata/xiasha73-gallery.json").read_text())
assert record(version, Path("renders", version).rglob("*.png")) == expected
print(len(expected["images"]), "checked")
PY
```

下面只用于空的重建副本。重新渲染时使用与新场景对应的版本号、空图像目录及新日志。不要向已经验收的目录写入新图。原工作机启用了 NVIDIA OptiX、GPU 降噪、oneTBB 缓冲释放和 systemd 用户资源限制。使用其他平台时需先核实相应的设备和内存管理。

```bash
set -euo pipefail
export PY="$PWD/.geo/bin/python"
v=xiasha73
test ! -e "renders/$v"
mkdir -p scratch
run=$(mktemp -d "scratch/$v-views-XXXXXXXX")
"$PY" scripts/worker_memory.py bash scripts/study.sh "$v" > "$run/study.log" 2>&1
"$PY" scripts/worker_memory.py blender -b --factory-startup -t 3 \
  --disable-depsgraph-on-file-load "scenes/$v-explore.blend" --python-exit-code 1 \
  -P scripts/render.py -- --out "renders/$v/registration" --device OPTIX \
  --denoise-device GPU --samples 24 --cameras Gateway06 > "$run/first.log" 2>&1
"$PY" scripts/worker_memory.py "$PY" -u scripts/resume_stills.py "$v" \
  "$run/first.log" --batch 5 > "$run/second.log" 2>&1
"$PY" scripts/resume_stills.py "$v" "$run/first.log" "$run/second.log" --inspect
"$PY" scripts/study_record.py "$v" "$run/study.log" "$run/first.log" "$run/second.log"
"$PY" scripts/verify_stage.py --study "$v"
"$PY" scripts/sky_book.py "$v" --draft
```

若配准阶段中断，把之前所有有完整 `RENDER` 记录的同版配准日志依次传给 `resume_stills.py`，本轮输出另建日志。不要把全校普通图日志传给它。旧图缺行、重复、尺寸错误、摘要不同或日志中的场景不匹配时须先隔离并核对。每个新批次在独立目录中计算，正常退出并复查后才逐个发布。脚本会检查场景签名，不能凭一份渲染日志推断像素来源。跨机器需要在原路径先验收，工作包内的复查使用相对路径和摘要，不依赖原机器日志。

## 运行条件

测试平台为 CachyOS Linux、i7-12650H、15 GiB 可用总内存、RTX 4060 Laptop 8 GiB、Blender 5.3.1 与 Python 3.14。装配使用 Blender 自带的 Python 与 NumPy，投影、几何和音频计算使用独立环境。导出用 FFmpeg 与 ffprobe，需启用 libass、libx264 与 AAC。合成标题需要 Noto Serif Display、Noto Serif CJK SC 和 Noto Sans，字体替换会改变排版。

```bash
uv venv --python /usr/bin/python3 .geo
uv pip install --python .geo/bin/python -r requirements.txt
export PY="$PWD/.geo/bin/python"
export HDU_FONT=/usr/share/fonts/noto-cjk/NotoSerifCJK-Bold.ttc
export HDU_FONT_INDEX=2
"$PY" scripts/surfaces.py
```

若有现成的 Python 虚拟环境可以单独指定 PY。字体变量为本机示例，TTC 索引选简体中文。只用有嵌入权限的字体，并同步调整许可。surfaces.py 优先核对 assets/cache 中的 17 个资源，缺少时按 [Poly Haven 清单](../data/metadata/surfaces.json)补齐并核对 MD5。无需提供账号或抓取地图瓦片。

## 第 65 版的快速入口

直接打开 `scenes/xiasha65-explore.blend` 即可检查场景、摄影机关键帧、序列编辑器中的声音和已打包材质。文件默认从第 48001 帧进入 64 秒主片。使用 `scripts/open.sh xiasha65` 可额外加载侧栏。也能在其他系统打开场景后，用 Blender 文本编辑器载入并运行 `scripts/navigate.py`。侧栏不会自行打开网络或写用户偏好。

* 3D 视口中按 N 选 HDU。主片分镜可循环预览一镜，点击主片恢复完整范围。东线 1101–24653，西线 26001–47716。两线都有中途站点。选择自由视角会脱离绑定的动画相机。点击「从此处自由行走」，用 WASD 移动，鼠标转头。Esc 取消，左键确认。重力和碰撞由 Blender 行走工具控制。
* 选择分区展开，或直接搜索「路面」「信义楼」「宿舍」「Tower」等。视口机位继承方向和镜头焦距，屏幕比例不同会影响四边。选好位置后可原地切换八种天气。气象关键帧为 1001–1008。雨滴局部跟随天气相机，离开大范围可见区后只能观察天空、路面和照明响应。
* 机器负载高时，可先用实体模式和树木边界框找位置。切至渲染视口检查玻璃、天空和砖纹。在偏好设置启用兼容的 OptiX 设备后可开启「DLSS 视口预览」。再按一次恢复原值。会话中若要另存新工程，先检查此项、季节、花台、预览范围和渲染采样。
* 如果只看全景，打开 `output/HDU-360-xiasha65.html`。可从目录或位置图切换观察点，拖动或按方向键环视。全景页内嵌图像，可断网使用。观察点之间的连续探索在 Blender 中进行。
* 视频和封面用脚本指定分辨率与采样，未覆盖工程内 1920 × 1080、96 样本的默认设置。F12 渲染场景本体，片头与片尾字卡由 FFmpeg 合成。

## 从冻结输入复建第 65 版

优先使用带贴图和校内标识缓存的本地归档。只检出源代码时需要补齐许可所允许的本地输入。和原工程核对时执行以下命令，脚本创建隔离目录，保留既有场景。

```bash
export PY="$PWD/.geo/bin/python"
"$PY" scripts/finish_maps.py --offline
"$PY" scripts/sky_maps.py --offline
scripts/rehearse.sh xiasha65
```

演练只带入指定缓存和冻结的资料。它重新建立数组、三维工程、漫游、分轨和母带，并比较网格、材质和摄影机摘要。图像、材质和音频已嵌入的 .blend 可独立打开。原始测绘包、实拍和相机视频不参与常规复建。

需要逐步运行时，在**空的工程副本**中保留 scripts、docs、data、assets 与音频源，设置上面的环境变量。现成场景和旧 PNG 缓存移出该副本。下面用固定编号演示复建。有设计改动时使用新编号，并在 revisions.py 与清单中说明适用起点。

```bash
"$PY" scripts/fit.py
"$PY" scripts/inventory.py
"$PY" scripts/registration.py
"$PY" scripts/inventory.py --edition 65
scripts/make.sh xiasha65 --edition 65
"$PY" scripts/score.py
scripts/studio.sh xiasha65
scripts/qa.sh xiasha65
"$PY" scripts/verify_stage.py xiasha65
```

`scripts/studio.sh` 检查或生成第二套音频。单独复查可运行 `"$PY" scripts/score_dawn.py --out scratch/new-through-02`，输出目录应为空。合成器固定随机种子和 BLAS 线程数。保留 32 位浮点中间分轨，master.wav 为 48 kHz、24 位立体声。模型数据进入 Blender 前已完成投影、二维裁剪和三角剖分。NPZ 仅装入普通数组。轨迹输入另有只含数值和标识的 JSON 文本，供路径复核。

完整 QA 调用 proofs、reverse、gallery，涵盖主片 63 帧、早期剪辑、两线样帧、天气、专题镜头和已标定机位。执行后查看 `scratch/xiasha65-check-failures.txt` 和同版日志。没有参考照片时仍可生成只含渲染的对照手册。含照片路径的 inspect 页面只能在授权原件俱全的本机生成。跨版本路面比较另见 `scripts/material_book.py`，它还需要第 62 版的同机位实渲。已有的比较页自带两侧像素。

## 原生 4K 成片、封面与全景

以下命令在具备上文依赖的同一目录内顺序运行。GPU 仅运行一项渲染任务。确保磁盘有足够的可用空间，尤其是约 1,536 张原尺寸 RGB PNG。

```bash
scripts/preview.sh xiasha65
"$PY" scripts/feature_master.py xiasha65 proof
"$PY" scripts/feature_master.py xiasha65 film
"$PY" scripts/feature_master.py xiasha65 conform
scripts/cover.sh xiasha65
"$PY" scripts/panoramas.py xiasha65
"$PY" scripts/tour.py xiasha65
```

* 主片使用 `scripts/feature.py` 的第 48001–49536 帧。默认 3840 × 2160、每像素最多 32 样本和每批 64 帧。proof 的 34 帧具有相同参数，可以在校验后直接用于正片。其余测试帧保存在不同目录。`renders/xiasha65-feature-3840-s32/source.json` 固定软件、场景、光照脚本、主片脚本、音轨和画质。frames.json 记录 PNG 摘要。中断后待前一个进程退出，再用 `status` 检查并重跑 `film`。不要手动搬入其他版本的图。
* `conform` 用同一组原生帧制作 4K 与 1080p 两份视频，重读成品检查时间戳、亮度、相邻重复帧、响度和峰值。独立复核可运行 `"$PY" scripts/verify_movie.py xiasha65 3840 32 feature` 以及宽度 1920 的版本。归档保留帧摘要，省略巨大的逐帧缓存。
* 封面用 CoverLow，雨后，3840 × 2160、上限 128 样本。底片与字卡版分别保存。`docs/day.ass` 和 `docs/poster.ass` 控制两组版式。Linux 的字体验证还需 fc-match。
* 全景使用已存相机原位另挂临时球面相机。零方位对准场景北方，天顶与地面也渲染，进程退出即丢弃临时相机。先试验可使用 `"$PY" scripts/panoramas.py xiasha65 --width 1664 --samples 10` 和 `"$PY" scripts/tour.py xiasha65 --preview`。正式版按独立输入摘要缓存。网页只内嵌本项目的球面渲染与方位信息。
* 可选的 DLSS 实测使用隔离的 Linux gamescope 和 NVIDIA Vulkan。双显卡测试机用 `HDU_DISPLAY_GPU=8086:46a3 scripts/viewport_probe.sh xiasha65`，其他机器需选自己的显示 GPU 或省去环境变量。输出目录须为空且尚未创建。使用有 NumPy 和 OpenCV 的独立 Python 执行 `scripts/viewport_metrics.py xiasha65`。脚本的检测框基于本次 1,048 × 665 视口，换界面比例后必须重新定位。详见[实测说明](research.md)。
* 整校本地归档用 `"$PY" scripts/package.py campus xiasha65` 和 `"$PY" scripts/package.py verify output/HDU-xiasha65-local.zip`。打包前先完成全部生成和检查，提交脚本、数据清单和文档。已经存在的同名 ZIP 会被保留。通用公开组件走独立清单，不可把这两个仓库合并。

## 早期版本的复现

```bash
scripts/rehearse.sh xiasha08
scripts/rehearse.sh xiasha11
```

脚本在 scratch 下创建独立目录，复制脚本、数据快照、缓存和字体许可，重跑相机拟合、建筑清单、网格、音乐和导航测试。检测同名 NPZ 存在时，比较文件内各数组的规范化摘要，跳过 ZIP 时间戳差异。检查建筑清单、两条路线和母带逐字节一致。此检验不比较 Blender 文件封装的时间戳、所有节点或不同设备上的噪声实现。演练会保留新副本以便定位问题。

## 新建版本

```bash
mkdir -p scenes scratch renders output
"$PY" scripts/fit.py
"$PY" scripts/inventory.py
"$PY" scripts/score.py
scripts/make.sh mycampus --forecourt
scripts/studio.sh mycampus
scripts/open.sh mycampus
```

* make.sh 拒绝覆盖已有主文件。无选项对应第八版。依次递进的选项为 `--facilities`（第九版的游泳馆和 A1、A2）、`--daylight`（第十版的采光和树根）及 `--forecourt`（第十一版的入口细部与室内灯带）。使用其中最新的一个会包含之前的修订。叠加层修订表见 [facilities.json](../data/metadata/facilities.json)。建筑总表保留底图基线。
* build.py 读取 [extent.geojson](../data/processed/extent.geojson) 与远景快照。scene 数据写入不含可执行 Python 对象的 NPZ，assemble.py 在全新的 Blender 会话装配、打包、保存，render.py 重新打开检查。studio.sh 另存带第二条路线和音轨的浏览版。母版文件保持不变。声音是剪辑器中的条带，场景画面从摄影机直接渲染。
* 自制配乐由 score.py 生成，默认输出 audio/through-01。已有人工改动请先另存，或使用 `--out audio/新目录`。finish.py 与 studio.sh 默认复用已有 master.wav。改变混音时要用独立输出目录、重新生成母带和音轨。
* 从头做白模时可在新目录执行 `"$PY" scripts/white.py` 和 `blender -b --factory-startup --python-exit-code 1 -P scripts/assemble.py -- white01`。白模使用原始输入轮廓，后续修整在场景生成器中。
* 需要更新 OSM 时，在没有旧选区和下载件的新目录运行 `scripts/snapshot.sh`。先记录新下载的时间、摘要与数据许可。脚本下载浙江 PBF 并比对 MD5，生成三个选区。在线快照持续变化，精确复现用仓库内的 GeoJSON。原始档案、照片、其他数据源比较脚本均不参与默认离线流程。

## 改哪里

| 文件 | 职责 |
| --- | --- |
| geo.py、site_data.py、inventory.py | 投影、筛选、建筑属性和相交检查。模型米制坐标为东、北、上 |
| mesh.py、architecture.py、facade.py | 本地立面坐标、网格、墙、门窗、屋顶与附属物 |
| landmarks.py、forecourt.py、facilities.py、sport.py | 门塔、广场、图书馆、体育馆、泳馆与球场 |
| landscape.py、street.py、botany.py、furniture.py | 陆地、路网、岸线、树木、街具和实例 |
| shaders.py、air.py、weather.py、natatorium.py | PBR、空气透视、太阳、HDRI、湿润和灯带 |
| reel.py、cameras.py、walk.py、routes.py | 分镜、摄影机运动、路网寻径与回望 |
| assemble.py、studio.py、navigate.py | 原生材质与动画、浏览版、HDU 控件 |
| score.py、finish.py、verify_movie.py | 乐谱、合成、编码及解码检测 |

在 Blender 中可在大纲视图按中文名称找地标，查看对象的自定义属性、来源与估算信息。主楼与立面可能为分开的网格，成组变换时同时选中。树、灌木、人物和街具共享数据，改一株前需按需生成单用户副本。实例本身的位置、缩放和朝向独立。导出工程中的手工修改不会回写生成器，应单独保存增量。

## 实渲和复查

```bash
v=mycampus
FACILITIES=1 FORECOURT=1 scripts/gallery.sh "$v"
blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/navigate.py -P scripts/check_navigation.py
for file in "scenes/$v.blend" "scenes/$v-explore.blend"; do
  blender -b --factory-startup "$file" --python-exit-code 1 -P scripts/fingerprint.py
done
blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/audit.py
blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/audit.py -- --west
blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/clearance.py
```

gallery.sh 包括 proofs.sh 的分镜首中尾、reverse.sh 背面、views.sh 天气和路线。最后会生成自包含 HTML 对照报告。第八版不带 FACILITIES 和 FORECOURT。核对 JSON 中的 issues、candidates、镜头切换、几何哈希，并目视检查画面。地面支持在 4 帧间隔取样。净空测试只检查固定动画路径，围绕躯干中心轴取半径 0.30 米，放大到 0.37 米进行保守采样，忽略雨丝和鞋底。它不能替代实际步行模拟。光照或视角变化后选择新的输出目录，脚本跳过同名且已结束的 PNG。

```bash
blender -b --factory-startup "scenes/$v.blend" --python-exit-code 1 -P scripts/render.py -- --out "renders/$v/check-after" --width 1920 --samples 48 --weather after --cameras Gateway Library
```

支持 dawn、sun、cloud、rain、after、dusk、blue、night。render.py 自动寻找 OptiX、CUDA、HIP、Metal、oneAPI，再回退到 CPU。测试设备使用 OptiX。后端枚举中缺少其他厂商驱动时，查看 DEVICE 行确认实际设备。批处理只在临时会话中调整采样与天气，不改写母版。

## 画面和声音

```bash
for first in $(seq 1 48 768); do
  scripts/movie.sh "$v" "$first" "$((first + 47))" || break
done
"$PY" scripts/finish.py "$v" --width 1920 --samples 12
"$PY" scripts/verify_movie.py "$v" 1920 12
scripts/cover.sh "$v"
```

第八版样片共 768 张连续原生 Cycles 画面，AgX 显示变换，每帧 12 采样并降噪。初始片名、片尾、淡入淡出与署名由 FFmpeg 生成，不用补帧。角色和树木在这一版仍静止。封面从 CoverLow 独立取景，雨后环境，3840 × 2160，64 采样。验证脚本核对源场景摘要、逐帧分辨率、解码时间戳、各段亮度与帧差、采样率、响度和真峰值。完整验证需保留本地 PNG 帧库。只有视频时可用 `ffmpeg -v error -xerror -i 文件名.mp4 -f null -` 检查解码。

4K 可在循环前执行 `export WIDTH=3840 SAMPLES=48`，相应调整 finish.py 和 verify_movie.py 的宽度、采样数。每次输出都使用独立场景名，防止覆盖不同采样设置的成片。帧缓存放在 renders/版本-宽度-s采样数。每个缓存目录锁定母版文件 SHA-256。若中途停止，重跑相同批次会跳过已完成的帧。更改生成代码和母版后要改用新版本名。

## 本地交付与备份

Git 中保留小型快照、代码、文档和校验结果。大型文件单独打包，`scripts/package.py local xiasha08 xiasha11` 取已跟踪文件、通用包白名单、第八版样片、封面、两版场景、中间模型和诊断图。它刻意排除了大体积的逐帧 PNG、外部参考照片、网络缓存和 Python 环境。已有同名包时拒绝覆盖。使用 `scripts/package.py kit` 独立制作通用组件，`scripts/check_kit.sh` 会在隔离目录复建。程序用外部 Python 调用。

大文件备份与 Git bundle 分开保留。先校验解压内容和场景，再考虑将副本移到由使用者管理的另一存储介质。同一块硬盘上的副本无法防止磁盘损坏。单独的通用组件包与含真实地理数据的本地包适用范围不同，请参阅 [许可说明](../LICENSES.md)。

## 第十二、十三版后的复建与影像核对

在工程根目录执行。以未使用的新文件名为输出，保留原来的 .blend 文件及其逐帧缓存。完整复建已有版本时用 `scripts/rehearse.sh xiasha13`。脚本会将必要输入复制到新的独立工作目录，重算观测拟合并比对 NPZ 内数组、路线、混音和登记表。

```bash
.geo/bin/python scripts/fit.py
.geo/bin/python scripts/registration.py
.geo/bin/python scripts/inventory.py
.geo/bin/python scripts/inventory.py --edition 13
v=xiasha13
scripts/make.sh "$v" --edition 13
scripts/studio.sh "$v"
for source in "$v" "$v-explore"; do
  blender -b --factory-startup -t 4 "scenes/$source.blend" --python-exit-code 1 -P scripts/fingerprint.py
done
blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/check_registration.py -P scripts/clearance.py
blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/audit.py
blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/audit.py -- --west
scripts/gallery.sh "$v"
```

这些构建命令针对尚无 scenes/xiasha13.blend 的目录。已有场景时从核验脚本开始，若只需重新生成报告可单独运行 `.geo/bin/python scripts/report.py xiasha13`。Library25、Library26、Library15、Arena26、Arena07 是同一场景的静态相机。渲染脚本使用每台相机的 photo_size 设置原始读点画幅。Blender 手动检查时须同步改输出长宽，不要把 4∶3 图像和 16∶9 默认画幅直接比较。检查数据记录在 data/metadata 目录的 -reproject、-clearance、-audit 和 -west-audit 文件中，检查 issues 和 candidates 数组并核对各镜头。便携核对手册内嵌渲染图，原图需访问来源链接。本机另有带原始参考文件路径的 HDU-inspect 页面，只在具备参考图时生成。

## 第十四版门架与牌匾

在已有校内研究包里直接用 `scripts/rehearse.sh xiasha14`。首次从本地源码制作时，除前述纹理外需要专用标识轮廓。使用学校[公开下载页](https://www.hdu.edu.cn/_t30/666/list.htm)对应的原件，限本地研究，从本地规范包执行 `.geo/bin/python scripts/identity.py 本地文件路径.zip`。校验不一致会中止，必须重新核对新版文件。仅在本地缓存写入轮廓。Noto Sans CJK Bold 的路径可通过 HDU_SANS_FONT 指定。正式构建沿用上一节命令，将版本名、edition 改为 xiasha14 与 14。重新构建通用资产库无须校名缓存。

门塔参数由 scripts/gateway_fit.py 和 scripts/registration.py 计算。scripts/gateway.py 读取结果并生成网架、柱列、门厅、砖墙、开口和分层梯段。脚本 scripts/inscriptions.py 将二维轮廓沿各自法线挤出。可在“长虹揽月”“体育馆”和“图书馆”集合中分别选择校徽、每个校名字和门楣字。拆下校徽仍保有圆孔。摄影标定名为 Gateway02、Gateway06、Entry23、Gateway04、Gateway17。检查牌匾可切到 Nameplate、ArenaType、LibraryType、Crest。竖幅机位固定水平感光宽度，按 photo_size 指定的长宽实渲。

### 15 与 16

第 15 版保留旧外观作 32 号楼高度对照。第 16 版使用 scripts/lodging.py 的分组、scripts/residence.py 的阳台实例及屋面。修改基础尺寸先重算 scripts/registration.py 和带版本号的 inventory.py。核对相机 Wenyi25 与 Library25 的近远差异。四教字体来自 assets/props/FourthHallBrush.ttf，可离线装配。只有重做子集才需按 scripts/brush.py 校验本地原字库。常规流程为下方命令，需使用未占用的版本名，已有场景建议通过 scripts/rehearse.sh 在空目录测试。

```sh
v=xiasha16
.geo/bin/python scripts/registration.py
.geo/bin/python scripts/fit.py
.geo/bin/python scripts/inventory.py
.geo/bin/python scripts/inventory.py --edition 16
scripts/make.sh "$v" --edition 16
scripts/studio.sh "$v"
```

然后运行本页的主场景与浏览版指纹、相机投影、东线、西线与净空检查，再执行 scripts/gallery.sh 和 scripts/verify_stage.py。场景评审页中的实拍浏览版通过相对路径定位本地照片。便携评审只包含渲染和链接。

### 第十七版的附加检查

按上节以 17 替换版本数字。仅第十七版需要额外运行 `.geo/bin/python scripts/orchid.py` 产生 scratch/hill17.json，后续版直接由对应 NPZ 提供路径。完成装配后用以下命令检查实际场景的路径表面。

```bash
blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/check_hill.py
```

### 第十八版及后续版

在同一份 NPZ 中预计算轮廓、绿化、行走路线、双腿关节和骑行设施。scripts/stride.py 仅装配 Blender 共用形态键和物体动作。可在动作编辑器里调整人物位置与朝向，在网格的形态键中修改步态。检查脚本读取已保存的动作、路径和实际路面，使用场景的修订号查找对应中间文件。

```bash
v=xiasha18
blender -b --factory-startup -t 4 "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/check_commute.py -P scripts/check_hill.py
scripts/rehearse.sh "$v"
```

行人运动间距为水平中心线间距。每个铺装回路上的速度和脚底误差只刻画模型运动。脚步转向处依靠朝向插值过弯，未模拟鞋底摩擦或避让。所有人物为程序化的虚构角色。

### 第十九版及后续诊断

用 `.geo/bin/python scripts/hall_script.py` 校验四教十个手绘字的边界与面积。场景装配及 scripts/studio.sh 之后，运行 `scripts/qa.sh xiasha19` 即可依次校验实际网格、运动、校准点、净空、小径和导航，随后检查双线，调用 gallery、proofs、reverse、views 和图册校验。日志在 scratch 目录下，以版本名开头。重新设计镜头或改动模型时需另选尚未使用的版本名。

### 校名石与扇形花坛

第 20 版及后续版本在外部脚本 scripts/registration.py 中运行 boulder_fit，以校门相机为基准生成 stone.json。scripts/boulder.py 和 parterre.py 分别制作校名石和绿地，scripts/mineral.py 在 Blender 中编排岩石材质。校名石轮廓由共享识别件和本机有嵌入许可的无衬线字体生成。在空目录离线重建时要保留本机标识缓存并安装依赖字体。

### 问鼎广场与可选实拍

第 21 版起，`scripts/registration.py` 以三组人工读点估计问鼎广场尺度。第 22 版修正桥口路缘，加入鼓腹铜环和浅池材质。`scripts/qa.sh xiasha22` 同时运行 `scripts/plaza.py` 和 `scripts/check_forum.py`，以纯数字 NPZ 把采样点交给 Blender。每条桥线按中心、横向左右 1.52 米各取 68 点，每段弧阶在避开花台的方向上取 143 点。实际检查在第 215 帧对完整场景投射竖向射线。命名定机位也使用该帧，避免开场行人正好遮挡校名石。动画保留原时间与全部行人。

生成模型无需视频。若本机保留授权原片，可在根目录运行下列附加步骤。脚本会在 `references/survey/` 保存仅供本地研究的索引、缩略帧和特征用重叠帧，文件较大。命名不参与身份匹配。如遇时间重复或校验值改变，脚本会停下提示复核。

```sh
.geo/bin/python scripts/flight_frames.py 杭电 --verify --stills --motion
.geo/bin/python scripts/report.py xiasha22
```

可单独运行 `.geo/bin/python scripts/flight_frames.py 杭电 --verify --take 0025 0197 --stills` 以重建仅含广场所需的对照帧。整份对照报告仍以所有诊断图为前提，默认文件名带工程版本。

### 有本机素材时复核图书馆

常规构建只读已审核的数值，不加载视频、轨迹、特征数据库或摄影测量程序。以下可选步骤在工程根目录执行。在独立环境安装 pycolmap 4.2.1 和 NumPy 后，将第二行的解释器换成实际路径。本机示例如下。

```bash
.geo/bin/python scripts/flight_frames.py 杭电 --verify --take 0203 --motion --study
OMP_NUM_THREADS=5 OPENBLAS_NUM_THREADS=1 scratch/recon/bin/python scripts/sparse_study.py 0203 --threads 5 --study a
.geo/bin/python scripts/library_survey.py
```

帧与研究结果存于忽略目录 references/survey，重用同名研究前核实文件摘要和镜头配置。新解建议另取研究名，将新文件传给 library_survey.aligned。多线程特征提取可能引起细微差异。只有在确认基线后才用 --write 更新汇总。调形改 stacks_fit.py，笔画改 library_hand.py。常规流程保持先导出清单、再构建新编号，然后执行 scripts/qa.sh 新编号 以及 scripts/rehearse.sh 新编号。不要用重建指令覆盖已有场景。

### 24 版宿舍与可选高度对照

用 `scripts/rehearse.sh xiasha24` 检验无原片重建。复核已存场景只需执行 `scripts/qa.sh xiasha24`。需本机授权影像才能重复实拍色块分析。`flight_frames.py` 只提取图像轨。`wenyi_fit.py` 记录裁切边界与光心偏移，`check_rooms.py` 检查模型中实际扇叶中心和配准标记之间的距离。以下可选步骤在根目录执行。数据已在本机时可去掉 --download，读取结果不会修改楼高或建筑坐标。

```bash
.geo/bin/python scripts/flight_frames.py 杭电 --study
.geo/bin/python scripts/swatches.py xiasha24 --write
.geo/bin/python scripts/heights.py grid --download
.geo/bin/python scripts/heights.py series --download
```

高度检查依赖 pyshp、pyproj、Shapely、NumPy 与 rasterio，表格固定对照 buildings-xiasha24.csv。网格分片校验通过后才会在本机临时目录读取指定成员，留出约 1 GB 磁盘空间。只需要完整随附缓存就能装配 Blender 文件，重建不需要这两项网络数据。

为了复现本机参考几何的逐数组摘要，registration.py 主程序在加载 NumPy 和 SciPy 之前固定 OpenBLAS 线程数为 16。这个设置只用于小型拟合程序。更换 BLAS、CPU 或依赖版本可能产生细小数值差异，排查时先比较 stone.json、registration.json 及相应版号的注册文件，不要直接跳过摘要检查。

### 第 25 版

本机有授权的 0203 多视图研究结果时可选执行 `.geo/bin/python scripts/wenyi_levels.py` 查看高层住宅近似层间距及不同地面假设的影响。日常重建无需这些文件。相机选择按版号合并 registration-25.json。`check_rooms.py` 复查 32 号南立面的 359 个外部模块和独立东区六栋的模型高度、排布。房间模块计数不能当作真实房间总数。`scripts/snapshot_qa.sh xiasha25` 在根目录建立独立的质检脚本副本并调用 qa.sh，适合长时间检查期间继续编写下一版。两条路线、画面、评审页和诊断输出仍按本版名称写入项目。请勿同时运行同一版的两套质检。

### 本地 2018 数据核验工具

仅在拥有相应研究用途及处理许可时使用。原件放在已排除的 data/raw/geodata，`.geo/bin/python scripts/intake2018.py` 执行只读核验。也可给一个具体 ZIP 路径或配有 SHX、DBF、PRJ 的 SHP 路径，多城市时可加 `--layers '杭州|hangzhou'`。先看图层、坐标和字段，再依据获准文件随附字典设置 --field 和换算到米的 --factor。脚本不自动猜测建筑高度列，不执行目录中的文件，不将重合不足的图形平移。仅识别有明确 WGS84 基准的图层。输出文件在 scratch/geodata，含版本摘要、投影、覆盖、逐栋重合率与候选值，禁止自动加入分发包。`.geo/bin/python scripts/test_intake.py` 用临时数据验证 ZIP 嵌套、文件名、度制及投影米制、范围不相交、字段缺失、单位换算和拒绝未确认的基准。这个测试不代表已取得 2018 年的实际文件。

### 学林街

第 27 版起打开工作室，运行内置导航文本或运行 `scripts/navigate.py`。三维视图侧栏 HDU 中选「学林街」「慢行道」「学林秋色」或「过街」。切换「行道树 · 盛夏」和「深秋」会同时改变当前工程中这批新行道树的叶片着色器和实体显示色，在渲染和材质预览模式查看。其他植被与树形保持原样。影片、路线与固定相机都看到相同的改动。树木边界框只用于降低编辑视口负担。

`scripts/xuelin.py` 从地图主线计算弧长和每个交点，预留实地路口，`scripts/kerb.py` 添加路缘、树下落叶、非机动车泊位等推断细节。脚本标记中的树种指几何原型。`scripts/check_xuelin.py` 从保存后的真实表面与标线重新取样，判定树池、灯具和斑马线的高差，所有诊断保存在 data/metadata，检查过程不回写主场景。配置验证时用 `scripts/snapshot_qa.sh xiasha27` 固定测试脚本，便于下一版独立迭代。

### 天际线

外围高度复核参考第 27 版清单。在旧版本之外迭代，保留 `data/metadata/context-input.csv`，空目录安装和普通场景构建不依赖高度原件。有完整离线源时，可按顺序运行下面的复核脚本。`skyline_window.py --download` 仅在缺少对应范围且需要重新统计时使用，控制范围由现有轮廓决定。

```sh
.geo/bin/python scripts/osm_levels.py
.geo/bin/python scripts/skyline_window.py --download
.geo/bin/python scripts/skyline_survey.py
.geo/bin/python scripts/skyline_height.py
```

`scripts/skyline.py` 把外部台座与高楼拆开，朝较高邻体的墙不画窗带。切开的面积回存 `data/metadata/skyline-28.json`。在保存后的场景，`scripts/check_skyline.py` 以每个 ID 查找真实网格的屋面顶点、设备超高、站体高程及施工方标出的 22 层塔楼。可选 `scripts/media_survey.py` 需要本机 0203 的相对解。所有影像和完整控制信息只留在本机研究目录。

从第 29 版起，离线构建还会读取 `data/processed/landscape-29.geojson` 和 `data/metadata/horizon-29.{csv,json}`。需要重新核算时在隔离副本核对 `landscape-29.json` 中的原件与旧选区摘要，再执行 `scripts/outer_snapshot.py` 和 `scripts/horizon_survey.py`。前者拒绝覆盖既有快照，后者依赖本地已校验原始数据。重开母版后用 Blender 跑 `scripts/check_district.py`。近地面检查在工程根目录运行 `.geo/bin/python scripts/outer_clearance.py xiasha29`，需要保留原版 NPZ。

### 30 版起的小范围复查

主线构建仍在根目录执行。`scripts/snapshot_qa.sh xiasha31` 复制一份当前脚本再跑检查，过程中可在工作区修改下一版。用 `HDU_QA=study scripts/snapshot_qa.sh xiasha31` 做迭代复核，事前在 `renders/xiasha31/test` 输出至少两个专项机位，例如 `CoachStudy FacultyStudy`。该模式仍会跑全程双线、各镜头首中尾、八种天气、反向视角与专项几何检查，省去整套图册。完整模式才调用 `scripts/report.py`。一次启动一套检查，避免显存和内存被多个渲染进程占满。

31 重建还需 `assets/props/XiashaBrush.ttf`，`HDU_SANS_FONT` 默认 `/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc`，`HDU_FONT_INDEX` 默认 2。没有原片和点云仍可离线运行。回溯推断时可在持有用户授权原片的本地工作区执行 `.geo/bin/python scripts/flight_frames.py 杭电 --study`。已有 0203-a 相对模型时运行 `.geo/bin/python scripts/xinyuan_survey.py`。多帧重建不包含具体机位导航，也不写入地理控制点。

### 第 43 版起的材质

在项目根目录执行 `.geo/bin/python scripts/finish_maps.py --offline` 校验第二批材质。初次获取时去掉 `--offline`。校验失败会保留已有文件。上述步骤之外仍需第一组材质和本地标识。打开打包的 blend 可直接渲染。按 N 在 HDU 面板选择「DLSS 视口预览」，需先在 Blender 偏好设置启用兼容的 GPU，按「恢复视口设置」撤销。开关仅影响本次会话当前场景的渲染视口。原生渲染和编辑均不要求启用该功能。

重建几何时，`rain_marks.py` 和 `wearing_course.py` 自动生成曝光图和位置图，两者都以 PNG 字节数组随 NPZ 交接。对象数据里的 Course · metres 是按米映射的竖面或水平面，Water · runoff 单独寻址，勿交换两层。移动网格、改檐口或改变铺装时重新构建并复检。`scripts/qa.sh` 会打开两份场景运行 `check_finishes.py`，比对使用中的表面、图像和节点，并验证雨后参数和关键帧。

诊断可用 `HDU_QA=study scripts/qa.sh xiasha43`。先在同版 `renders/xiasha43/test` 下保存至少两个实际测试视角。完整检查省略该环境变量。离线复现使用 `scripts/rehearse.sh xiasha43`。

### 独立的公开组件

从本地归档复验，先在仓库根目录下执行以下命令。Git bundle 仅含组件的独立历史。第二步检查整个跟踪文件列表与公开白名单、地理数据和个人路径。第三步比对摘要，重建资产并用 Blender 重开两份库，同时比对重新合成的三个声部文件。文件夹应当是全新路径。

```bash
git clone output/HDU-Courtyard-4bc8902.bundle scratch/check-public
.geo/bin/python scripts/package.py public scratch/check-public
.geo/bin/python scratch/check-public/scripts/kit_verify.py --rebuild
```

可直接解压 `output/HDU-Courtyard-4bc8902.zip` 或在 `output/HDU-Through-the-Lens-public/` 运行独立版的说明。整校工程中的 `assets/library/` 是早期本地库，生成文件中可能有原目录信息。使用独立版本发布，禁止将工作区的 Git 历史合入。

### 一教、文一苑与叶片

第 44 版以来的信仁楼使用两个相互独立的比例约束。复建仅需要数值档案，原拍摄文件不分发。持有原始素材的本机可用 `.geo/bin/python scripts/xinren_west.py` 复查，东立面见 `scripts/xinren_survey.py`。取景复核的六台相机中，SpanStudy 对应庭院东桥，BladeStudy 对应西侧楼翼。第 46 版在有阳台深度的开间增加薄玻璃和帘布。第 47 版引入叶片坐标和老化图，保留原生夏秋和湿度选项。

```bash
scripts/open.sh xiasha47
.geo/bin/python scripts/verify_stage.py --study xiasha47
blender -b --factory-startup scenes/xiasha47-explore.blend --python-exit-code 1 -P scripts/check_xinren.py -P scripts/check_leaves.py
```

有本机 4K 原视角时，在 `renders/xiasha47/test` 取名为 Wenyi4S、Wenyi2、NoSeven 的 PNG，前两个使用相机记录的裁切尺寸，最后一个为标准 16:9。运行 `.geo/bin/python scripts/swatches.py xiasha47 --folder test` 与 `.geo/bin/python scripts/facing_check.py xiasha47`。这些步骤只读影像作取样，不用于计算坐标基准。

### 两侧教研楼与浅渠

从根目录运行 `scripts/rehearse.sh xiasha54` 可在空目录内重建母版和探索版。重建读取 garden-study、xinyi-study 和 xinli-study 的稀疏记录，不依赖本机原始照片。保留记录和对应版本的生成脚本。若有已授权且本机已对齐的原视频稀疏数据，可以运行同名的下划线版 survey 脚本重新读数。用 `.geo/bin/python scripts/verify_stage.py --study xiasha54` 核实原版诊断。新的测试名需要单独构建，先渲染试机视角，再执行 `HDU_QA=study scripts/qa.sh 版本名`。

第 55 版及以上用 `scripts/registration.py` 重算四教的 11 个同角度研究机位。输入是冻结的 `data/metadata/xinzhi-study.json` 和校方图的稀疏点。验收时由 `scripts/check_xinzhi.py` 读取装配文件、NPZ 中的两级路径与保存后的实际网格。第 56 版的 `scripts/daylight.py` 是原生材质节点和灯光，重开后无需外部程序。

### 六教、季相与天空

第 60 版开始需在运行装配之前执行 `.geo/bin/python scripts/sky_maps.py`。缓存已齐时加 `--offline` 校验文件。选用带 OpenCV 的外部 Python 并加 `--measure` 可复核太阳亮点和上半球积分。天色依次记录在 1001 至 1008 帧。四教选用默认绿篱或夏花，在漫游面板一次切换整个场景。命令行可运行 `blender -b --factory-startup scenes/xiasha60-explore.blend --python-exit-code 1 -P scripts/render.py -- --out renders/xiasha60/bloom --width 1440 --samples 32 --flowering --cameras DawnBloom SunflowerStudy PetalStudy`。请将季相测试和默认图分开保存。

## 第 67 版 FPV 渲染

第 67 版使用 `scripts/flight_edit.py`、`scripts/flight.py` 和 `scripts/render67.py`。预览命令如下。

```bash
.geo/bin/python scripts/flight_master.py xiasha67 proof --width 800 --samples 12 --out renders/xiasha67-flight-800-s12
```

正片渲染完成前不要混用第 65、66 版帧缓存。断点恢复使用同一输出目录和同一 `source.json`。正片采用 1920 × 1080、24 fps、24 samples、固定 seed 67067、中心快门 0.44。配乐由 `scripts/score66.py --out audio/through-flight --force` 生成，字幕由 `scripts/make_flight_ass.py` 生成。最终合成应保留 PNG 摘要、音频摘要和 `ffprobe` 结果。

## 入口石和历史运镜对照 · 69

从仓库根目录运行。已存在的工程先另存，复建时请给生成物另起名称，镜头缓存必须独立。需已有受许可的本地字形和图标输入。校核资料见 SOURCES.md。

```bash
v=xiasha69
.geo/bin/python scripts/inventory.py --edition 69
.geo/bin/python scripts/fit.py
cmp data/metadata/buildings-xiasha68.csv data/metadata/buildings-xiasha69.csv
scripts/make.sh "$v" --edition 69
scripts/studio.sh "$v"
scripts/proofs.sh "$v"
scripts/reverse.sh "$v"
for scene in "$v" "$v-explore"; do
  blender -b --factory-startup "scenes/$scene.blend" --python-exit-code 1 -P scripts/check_stone.py -P scripts/fingerprint.py -P scripts/check_finishes.py -P scripts/check_leaves.py
done
for task in check_flight check_feature check_east check_athletics check_registration check_green clearance audit; do
  blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P "scripts/$task.py"
done
blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/navigate.py -P scripts/check_navigation.py
blender -b --factory-startup "scenes/$v-explore.blend" --python-exit-code 1 -P scripts/audit.py -- --west
```

[运镜对照重建](CAMERA_NOTES.md)需要两版原始 PNG、检查表和母带。对照稿的署名在 output/compare-65-68/CREDITS.txt。

## 新版《风起下沙》

在完成本机高清成帧后，按下面顺序检查和装配。它们只在项目根目录运行，并且不与 Blender 渲染并行。

    .geo/bin/python scripts/wind_capture76.py --denoise GPU --verify
    scratch/recon/bin/python scripts/wind_sources76.py post 6 10 11 16
    .geo/bin/python scripts/wind_sources76.py edl
    .geo/bin/python scripts/wind_reel76.py make
    .geo/bin/python scripts/wind_review76.py measure
    .geo/bin/python scripts/wind_review76.py quality
    blender -b --factory-startup -t 4 -P scripts/wind_cut76.py -- create

完成后用 scripts/check_wind_desk76.py 做本机离线浏览器检查。对照页和新版 Blender 工程只保留相对路径。原剪和 65、68 版文件继续保留在各自的历史目录，不能用新版缓存覆盖。

## 第 76 版 B 机位的低内存续拍

`scenes/xiasha76-daybreak-b.blend` 配合制作库同版 `renders/xiasha76-daybreak-1920/source.json` 使用。先查 [B 机位工作单](DAYBREAK-76.md)。公开下载副本经过相对路径处理，文件摘要会变化，不能直接套用原始生产回执。从公开下载开始请先读[恢复与分发](DISTRIBUTION.md)。

本机实测环境为 Blender 5.3.1、单张 8 GB RTX 4060 Laptop、Linux 用户服务与 cgroup v2、Python 3.14。使用 `scripts/worker_buffers76.py` 已校验的单进程暂存映射。退出其他 Blender 作业，在具备同一制作环境、签名与历史校验文件时，从项目根目录用独立 Python 执行下列命令。

```bash
export OPENBLAS_NUM_THREADS=1
python scripts/daybreak_low_memory76.py
python scripts/daybreak_capture76.py --verify
python scripts/daybreak_trial76.py
python scripts/daybreak_sources76.py original
```

一次只处理一帧，进程退出释放临时映射。启动检查可用物理内存、交换、显存和磁盘。只有在特定显存窗口内，短时辅助进程才会预留 570 MiB 促使可迁移缓存进入主存，并在采样开始后释放，留出 GPU 降噪的空间。显存条件不满足时不预留。继续使用 1920 × 1080、72 采样、GPU OIDN 和 CPU 全精度合成。失败批次不能手工拼进已验收序列。出现签名不一致时保留原有目录，核实源工程和脚本版本。

## 《向光跑去》B 机位的成片与编辑工程

只想打开影片或调整剪辑时，在干净的公开源码目录用下面的命令。三维场景和 MP4 剪辑各自独立。第一条命令只取放映和剪辑的七项内容。最后两条命令用于取回并检查整校 B 机位。

```bash
python scripts/release/restore.py --profile daybreak --profile daybreak-edit
python scripts/release/restore.py --profile daybreak --profile daybreak-edit --check
blender -b --factory-startup -t 3 --disable-autoexec scenes/xiasha76-cut-daybreak.blend \
  --python-exit-code 1 -P scripts/release/check_daybreak.py
python scripts/release/restore.py --profile daybreak-stage
blender -b --factory-startup -t 3 --disable-autoexec --disable-depsgraph-on-file-load \
  scenes/xiasha76-daybreak-b.blend --python-exit-code 1 -P scripts/daybreak_stage76.py -- inspect
```

下面是制作库从已验收源帧恢复的顺序。只在完整的独立生产副本中生成缺失的结果，保留原工程、回执和素材目录。已有正片跳过 `encode`，已有剪辑与验证图跳过 `create` 和 `sample`，已有放映页跳过 `write`。新建文件的步骤会拒绝覆盖原件。演奏版、拟音 B、放映混音 B 及配套署名使用同版声音记录。不同镜头的校园帧号可能相同，不能只按文件名拷贝帧。

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
p="${PY:-$PWD/.geo/bin/python}"
cv="${HDU_CV_PY:-$PWD/scratch/recon/bin/python}"
"$p" scripts/daybreak_capture76.py --verify
"$p" scripts/daybreak_sources76.py original
"$cv" scripts/daybreak_sources76.py post
"$p" scripts/daybreak_sources76.py edl
"$p" scripts/daybreak_reel76.py encode
"$p" scripts/daybreak_reel76.py verify
for kind in movie frames; do
  edit=scenes/xiasha76-cut-daybreak.blend
  opts=()
  if [[ "$kind" == frames ]]; then
    edit=scenes/xiasha76-cut-daybreak-frames.blend
    opts=(--frames)
  fi
  blender -b --factory-startup -t 3 --python-exit-code 1 -P scripts/daybreak_cut76.py -- create "${opts[@]}"
  blender -b --factory-startup -t 3 "$edit" --python-exit-code 1 -P scripts/daybreak_cut76.py -- sample "${opts[@]}"
  "$p" scripts/daybreak_cut76.py record "${opts[@]}"
  blender -b --factory-startup -t 3 "$edit" --python-exit-code 1 -P scripts/daybreak_cut76.py -- check "${opts[@]}"
done
"$cv" scripts/daybreak_review76.py measure
"$p" scripts/daybreak_review76.py quality
"$p" scripts/daybreak_desk76.py write
"$p" scripts/daybreak_desk76.py verify
```

后期逐镜运行，时域计算不越剪点。EDL 核对 16 个原镜和 6 个新机位的帧区间、图像摘要、镜头名与声音。剪辑生成要读压片回执，所以先编码、回读，再做剪辑。回读检查全部入点、时间戳和声音，两套时间线各查 76 个不同的时刻，逐帧版另查 16 个关闭暗部效果的样本。使用已有 Playwright 环境和能解码 H.264 的浏览器可额外执行下列测试。

```bash
scratch/film70/web/bin/python scripts/check_daybreak_desk76.py --browser /usr/bin/google-chrome-stable
```
