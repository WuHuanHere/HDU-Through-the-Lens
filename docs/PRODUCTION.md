# 逐光的工程和出片方法

## 第 76 版的校内四季镜头

[镜头设计](AXIS.md)和[装配说明](BUILD.md)分别说明取景与重建方法。新母版和漫游版共用网格、物候和 21 个镜头。第十三镜按 72 采样渲染，其他镜头依内容使用 48 至 64 采样。下列步骤适用于原机的 Linux、Blender 5.3.1、OptiX 与已核验的 OIDN 2.5.1。后期 Python 需要 OpenCV 和 NumPy。脚本默认使用 `.geo/bin/python` 和 `scratch/recon/bin/python`，可分别设置 `PY` 和 `POST`。

首次制作在独立工作副本中运行。确认地理输入、版本标识、同名场景与输出目录没有冲突。完整执行构建和 `qa` 后，先审查首中尾、天气、反打和试拍。只改相机时可先用下面两步做独立试拍，节省等待。保留 65、68、72 和 74 版用于对比。

```bash
bash scripts/sky76.sh pilot
bash scripts/sky76.sh pilot-verify
```

试拍目录为 `scratch/xiasha76-shutter-study`。先看 57153、57233–57241、57280 与 57335–57337，尤其留意遮挡消失时的速度和雪中建筑的高光。脚本会检查退出码、降噪记录、合成模式、PNG 和摘要，并计算运动补偿后的局部亮度偏差。试拍不进入正片。重新装配的工程会产生不同的二进制摘要，请在空的工作副本运行，保留原验证记录。

```bash
bash scripts/sky76.sh render
bash scripts/sky76.sh verify
bash scripts/sky76.sh post
bash scripts/sky76.sh encode
bash scripts/sky76.sh decode
bash scripts/sky76.sh signal
bash scripts/sky76.sh timeline
```

在另一终端用 `bash scripts/sky76.sh status` 查看进度。正式任务先算第 13、12、14 镜，再算其余镜头，磁盘和剪辑帧号仍按正片次序。主任务和每个 Blender 子进程应分开管理，外层退出时先看 `systemctl --user`、实际进程和写锁，不能仅凭终端判断已经停机。没有任务写入时可用相同的 `render` 命令继续。内存紧张时用 `small-batch`，每批最多八帧，不减采样。缺少退出记录、日志出错或掺杂不同参数的图像会被拒绝。

下面的独立短片使用完整镜头和同一母带。取 48–56 秒与 46–59 秒两段，片头、片尾各加很短的声音淡化，画面不加文字。短片分别验证全部时间戳、音频采样、剪点和解码画面。完整序列后期可复查并复用同一版本通过验证的逐镜结果。旧版对照需要第 74 版原始和后期序列，不能用其他版本代替。

```bash
bash scripts/sky76.sh post 13
.geo/bin/python scripts/axis_clips.py seasons
bash scripts/sky76.sh post 12 14
.geo/bin/python scripts/axis_clips.py context
.geo/bin/python scripts/axis_clips.py reference
```

独立短片命令再次执行时加 `--verify`，避免覆盖。以下命令从两版无损后期帧重做并排对照。左为 74 版学林街，右为 76 版校内中轴，每侧 1920 × 1080，音轨直接取自新版 8 秒片段。回读逐帧核对每一侧来源、顺序及音频包，避免起点错开一帧。

```bash
.geo/bin/python scripts/axis_compare.py
.geo/bin/python scripts/axis_compare.py --verify
```

### 树荫版怎样保持光比

先保留原光比版本和已降闪的无损序列。东区下穿连廊与文一苑藤廊的深暗区域，分别用固定亮度曲线处理。整镜内不按帧重估曝光，避免树叶、窗格经过镜头时引入亮度跳变。藤廊只抬少量暗部。第 56816 帧近黑面积从 6.88% 降至 0.059%，第 57437 帧从 4.03% 降至 1.57%。近黑按受限范围的 Y 码值小于 22 统计。该比例描述画面亮度，不能单独衡量纹理恢复。

在新的输出目录首次执行 `.geo/bin/python scripts/axis_shade.py write`。原机有相同的后期帧时，用 `verify` 在临时目录重做并比对。解压后的工作包用 `check` 核对影片、原版、署名与记录。两镜共 192 帧重新编码，其余 2,112 个视频包和全部 4,501 个音频包逐包相同。见[复核记录](../data/metadata/xiasha76-shade.json)。

### 怎样按音乐的节奏看运镜

打开[离线放映室](../output/HDU-axis-xiasha76.html)，展开「分镜与节奏」。视频时间码的小数点后两位是帧序号，从 00 到 23。节奏图上方显示这一拍从第几秒开始。可以拖动图表、选择两个相邻的拍点，或按下面的按钮跳到连廊、藤廊、穿柱和起跑。播放短片时，选中超出片段范围的拍点会回到正片。

| 正片时刻 | 起始帧 | 值得观察的变化 |
| --- | ---: | --- |
| [48 秒](../output/HDU-axis-xiasha76.html#film-F57153) | 57153 | 图书馆的题字切到春花，从近处掠向广场。后面十六拍没有剪点。 |
| [51.5 秒](../output/HDU-axis-xiasha76.html#film-F57237) | 57237 | 铜环下方穿柱，待柱身离开近景后看向图书馆。 |
| [59.5 秒](../output/HDU-axis-xiasha76.html#shade-F57429) | 57429 | 藤廊中两侧的树和立柱后退很快，按 A 在两种光比之间切换。 |
| [70.5 秒](../output/HDU-axis-xiasha76.html#film-F57693) | 57693 | 运动员蹬离起跑器，镜头在同一次运动中完成入弯、越肩与直道加速。 |
| [76 秒](../output/HDU-axis-xiasha76.html#film-F57825) | 57825 | 跑道切到月雅湖。运动逐渐放慢，保留门塔和倒影。 |

图表以完整原光比影片为准，包括环境声。正片采用 120 BPM 的剪辑网格，每拍 12 帧。将画面缩到 480 × 270，剔除剪点两侧无法对应的帧对和前后不一致的像素。第 142 拍起跑时，每帧位移第 90 百分位的拍内中位数为 22.07 像素，湖面第一拍为 3.95 像素。两处画面能通过跟踪的面积分别约 70% 和 93%。这个量受焦距、物距和遮挡影响，地图旁的米每秒读数来自三维路径。混音电平是半秒双声道均方根，整片响度见成片记录。

[逐拍记录](../data/metadata/xiasha76-rhythm.json)只保留统计量。用外部 Python 运行 `scripts/axis_rhythm.py check` 检查版本和帧号。原机使用 OpenCV 环境运行 `scripts/axis_rhythm.py verify` 时，还会将影片重新解码，与每一拍的统计量比对。不同版本的解码器或光流实现可能有舍入差异。新工作副本没有同名记录时才用 `save`。

### 用较少的帧发现问题

1. 用 `scripts/test_axis.py` 检查 21 镜的时间和曲线，再看 Blender 实际插值、首中尾和反打。仅靠单张图无法判断运动节奏。看第 13 镜时先用 13 秒的前后镜版本，检查图书馆题字切入广场、雪景切回文一苑，之后再用 8 秒独立片段看遮挡和速度。
2. 在原工作机可用 `.geo/bin/python scripts/axis_repeat.py --partial` 比较已验收的同帧试拍和正式图像。两者取不同的 Blender 批次，母版、曝光、镜头、采样和降噪相同。比较每幅 1920 × 1080 原图的所有 RGB 通道。14 帧到齐后首次加 `--save` 代替 `--partial`，之后省略参数复核。检验的是相同取景能否重现。
3. 判断闪烁要在时间上跟踪同一处表面。逐镜后期保留两端原图，只在前后帧都能回到同一位置、色差支持校正的区域减轻噪声。配准误差表和边缘表在 `data/metadata/xiasha76-matched.json`、`xiasha76-detail.json`。遮挡区和新露出的背景应另看连续图像。高反差树荫、柱子快速遮挡和飘雪不能按全画面平均亮度统一提亮。
4. 用 `signal` 取实际成片，检查 2,304 个未缩放的 Y 平面和编码前的关键帧。播放器的黑白位、显示器 HDR 模式、系统色彩管理会影响肉眼观感。看片时优先在正常的 SDR BT.709 显示下判断。影片用 24 fps，快门打开 0.44 帧，约 1/55 秒。

第 13 镜另有一项核对。以原分辨率读回八秒短片，每帧分成三行四列，比较整幅、中央两格和左右两列的亮度变化。随后按相同的 960 × 540 观察尺寸做双向跟踪，分别看水池、石柱、读书园和初雪。近处柱子可能挡住一侧，光流会排除部分遮挡位置。对照统计值时要同时看有效面积。

```bash
export POST="$PWD/scratch/recon/bin/python"
for width in 1920 3840
do
    "$POST" scripts/axis_pulse.py "$width"
done
```

上面用已有的 `data/metadata/xiasha76-pulse-宽度.json` 逐项复核。第一次形成记录时分别加 `--save "data/metadata/xiasha76-pulse-$width.json"`。OpenCV 版本、指令集和解码环境可能影响跟踪结果，可以用 `--save` 输出到新的临时路径，保留原记录。

### 第 76 版实拍核对与宣传图

先配准，再制作封面。配准会在已有 253 张观察图之外补齐 86 张同机位 Cycles 渲染，逐批日志在 `scratch/xiasha76-view-logs`。可从已有日志恢复。四幅独立封面分开做原生 3840 × 2160、128 采样的渲染。以 1536 像素分块进行追踪，CPU 做降噪与全精度合成。看完四张原图再执行选图命令。主图可选 `Ripples` 或 `BellLight`，雪景可选 `WinterLibrary` 或 `WinterGarden`，其余两张作为备选。保留原始像素和相机记录。

```bash
bash scripts/sky76.sh views
bash scripts/sky76.sh covers
.geo/bin/python scripts/keep_covers.py xiasha76 --primary Ripples --winter WinterLibrary
```

需要本机实拍和 DINOv2 Small 权重时，按[构建说明](BUILD.md)的检索环境运行 `scripts/place_editions.py --edition 76 --model scratch/film70/place/model.safetensors`，原环境复核用 `--edition 76 --check`。检索对照依赖历史版本的原图顺序。照片及模型权重不随工程分发。

### 原生 4K 中轴短片

在这台 8 GiB 显存的机器上，GPU 降噪在 4096 和 2048 两种分块下都遇到显存不足。其中一次 Blender 正常退出，日志仍有设备报错。保留 OptiX 光线追踪，改用 2048 分块、CPU Open Image Denoise 2.5.1 与全精度 CPU 合成。300 MB 是 RT 滤镜的内存提示值，整座校园仍需要数 GB 的内存和交换空间。独立的验收代码检查 CPU 设备库摘要、滤镜和线程分配器标记、OptiX、采样、时间戳、退出码和渲染日志。1080p 已核验的渲染程序与原始帧保持原样。

主片的摄影机、运动模糊、日历、光照和每像素 72 采样保持原样。先试拍春季开场、穿柱和冬日抬升，再看显存和图像，最后启动独立序列。分辨率和渲染目录都与 1080p 影片分开。默认每批六帧，可用 `small-batch` 取代 `render` 改为每批两帧。一个工作进程退出后核验整批再接收。请勿与整校渲染、浏览器三维压力测试同时运行。

```bash
bash scripts/axis_uhd.sh plan
bash scripts/axis_uhd.sh pilot
# 查看 scratch/xiasha76-axis-uhd-study 中的 57153、57237 和 57336
bash scripts/axis_uhd.sh small-batch
bash scripts/axis_uhd.sh post
bash scripts/axis_uhd.sh encode
bash scripts/axis_uhd.sh readback
bash scripts/axis_uhd.sh check
```

进度用 `bash scripts/axis_uhd.sh status`。原片和后期帧分别在 `renders/xiasha76-axis-3840` 和 `renders/xiasha76-axis-post-3840`。`readback` 以每一张后期 PNG 核对 MP4 的原生亮度，检查时间戳、连续性、192 帧和 384,000 个立体声采样。`check` 供不带缓存的副本复核来源、影片及与 1080p 短片相同的声音。完整 96 秒影片单独按 1080p 编排。

[正式原生单镜](../output/xiasha76-axis/four-seasons-3840.mp4)采用两帧小批次，验收了 97 个独立进程、192 张成帧。批次内计时合计 29,156.54 秒，其中 Blender 逐帧计时合计 27,284.27 秒，均未计入排队和后期。显存采样峰值为 7,461 MiB，内存达到单元的 10,500 MiB 上限，交换空间约 8,100 MiB。显存峰值含其他桌面程序。借助 OptiX 追踪、CPU OIDN、2048 分块和 CPU 全精度合成完成，不启用插帧。

先看三张正式参数试拍，再决定是否计算完整八秒。显存或内存紧张时，结束本作业后可用以下命令在同一参数下改成单帧批次。不要并行开启另一个全校 Blender 实例。

```bash
.geo/bin/python scripts/worker_memory.py .geo/bin/python -u scripts/axis_uhd.py --batch 1
```

[检查记录](../data/metadata/xiasha76-axis-uhd.json)包含编码后的 192 帧和音轨。每张图都用原生大小的亮度通道核对后期 PNG。按帧统计的平均绝对误差中位数为 0.755 级，最大值 0.884 级在第 57248 帧。来源和显示空间不同，比较时已换算 BT.709 亮度与视频范围。运行 `$POST scripts/axis_pulse.py 3840` 复算并比较逐帧记录。新工程第一次计算时，指定新的 `--save` 路径，不要覆盖发行记录。

### 固定机位看一年

从第 57161 和 57280 帧的 Blender 动画曲线提取位置、旋转与对焦距离。逐次只在内存中固定摄影机，保留人物、气氛、湿度、树木和雪景动画。每个角度分别在 57161、57220、57272 和 57338 帧拍摄。检查相机姿态、焦距、光圈、日照和曝光后，再对比景物。画面里的行人可能移动。先用 960 × 540 试拍核对构图，正式输出八张 3840 × 2160、128 采样的 PNG。

```bash
export PY="$PWD/.geo/bin/python"
plate=("$PY" scripts/worker_memory.py "$PY" -u scripts/axis_plates.py)
"${plate[@]}" study
"${plate[@]}" study-verify
"$PY" scripts/axis_seasons.py --study
# 打开 scratch/xiasha76-axis-plate-study/study.html 检查两处取景
"${plate[@]}" render
"${plate[@]}" verify
"$PY" scripts/axis_plates.py check
```

### 从三帧试拍到整镜

在独立工作目录里处理各镜。先检查原高清后期和母版的摘要。渲染程序需要原机的 Blender、显卡驱动、CPU 降噪配置和内存限制，后期用装有 OpenCV、NumPy 和 Pillow 的外部 Python。以下命令假设 `PY` 指向工程的 Python，`CV` 指向后期环境。更换代码、场景、采样或曝光时另建新版本。不要把旧的批次清单拷到新配方下。

对照图先比较相同的三帧。文一苑检查 57353、57401、57409 三处，月雅湖检查 57849 与 57911 两处，信义楼、藤廊、田径场各取一个中心帧。每处还各取相邻两帧。镜内新增的试拍都可续入同一镜的原生渲染。原生图像为 3840 × 2160、每像素 72 采样、0.44 帧快门。一次只让一个整校进程使用显卡。批次大小 1 或 2 不会改变采样配方。

```bash
# 以信义楼为例。5、15、17、18 共用这组命令。
n=5
"$PY" scripts/worker_memory.py "$PY" -u scripts/native_pass.py "$n" pilot --batch 2
"$PY" scripts/native_pass.py "$n" check-pilot
"$CV" scripts/native_compare.py "$n"
# 看片并比较四种缩小方法，确认值得算完整镜头后再继续
"$PY" scripts/worker_memory.py "$PY" -u scripts/native_pass.py "$n" render --batch 2
"$PY" scripts/native_pass.py "$n" verify
"$CV" scripts/resolve_shot.py "$n" quarter
```

原机查看进度可以运行 `python scripts/production_report.py renders/xiasha76-d17-3840`。把目录换成 `renders/xiasha76-d05-3840`、`renders/xiasha76-rooms-3840` 或对应的完整缓存即可查看其他镜头。以批次通过退出码、PNG 和摘要校验后登记的数量为准。CPU 降噪、合成和写盘时，显卡利用率可能暂时降至零。恢复中断任务时先看最后一个批次的 `blender.log`、`status.json` 和 `telemetry.jsonl`。确认没有同一任务运行后，沿用原命令和相同配方。若是内存压力，先将批次改为一帧。已通过的帧会保留。

D14 文一苑使用 `rooms_study.py`，依次执行 `pilot`、`check-pilot`，用后期环境运行 `rooms_detail.py try`。检查结果与 `data/metadata/xiasha76-d14-study.json` 的对应关系，再用 `rooms_study.py render --batch 1` 和 `rooms_study.py verify`，最后运行 `resolve_shot.py 14 tent`。D13 使用上节得到的中轴原生图，运行 `resolve_shot.py 13 quarter`。所有缩小处理都先读未压制的原始 PNG。quarter 使用四点对称权重 3、13、13、3，tent 给窗格和近树多一点低通余量。

后期在同一条运动轨迹上测量原图和新图的局部亮度偏差，然后反过来在新图上计算运动轨迹，重新测一次。另查强边缘梯度、亮度偏移和切点两侧。受遮挡、快速出画和水面反射影响，只有一部分位置能可靠匹配。这些指标无法代替对连续动作的检查。

### 内存吃紧时续算单镜

在 16 GiB 内存、16 GiB zram 的 Linux 工作机上，第 57753 帧多次中断，日志显示系统当时的内存和交换空间使用率均超过 90%。第 57752 和 57753 帧的求值实例数均为 61,810。降低分块尺寸、增加内存上限或单独改变线程数都未能可靠地解决问题。缩小试片和其他合成设置的试验均未进入交付序列。

先用 `df -hT /tmp .` 和 `free -h` 查看临时区及内存。如果 `/tmp` 是 tmpfs，Cycles 的临时 EXR 也会占用内存。中断后可检查本次任务对应的临时目录及系统日志。不要清空系统临时区、修改系统内存保护或结束其他应用。

对已经通过三帧试拍、存在原始缓存和校验记录的第 5、15、17、18 镜，先确认前一次任务已经退出。以田径场为例，在工程根目录执行下列命令。第一条最多补一帧。核对新批次后再继续。

```bash
"$PY" scripts/native_resume.py 17 --first-batch
"$PY" scripts/production_report.py renders/xiasha76-d17-3840
"$PY" scripts/native_resume.py 17
"$PY" scripts/native_pass.py 17 verify
```

这个启动程序用项目的 `scratch` 目录暂存分块。每次启动一个单帧进程，使用 4 个线程，限制该进程的内存为 11,000 MiB、交换空间为 6,100 MiB。参数按本机配置选取，其他机器须结合系统负载判断。输出沿用原来的 2,048 像素分块、OptiX、CPU OIDN、全精度 CPU 合成、72 采样与快门。续算前检查原配方及试拍，续算后逐项比对既有记录，已登记的帧保持不变。校验失败时保留报错的目录和日志。

Blender 偶尔在 `Blender quit` 之后报告三个未释放的内存块，合计约 64 字节。即使退出码为 0，这一批也会被拒收。完整续算只在单帧、72 采样、已打印该帧的存图时间、其他错误为空且末行严格符合这条诊断时，才从已通过的缓存重算该帧一次。新进程仍走原来的图像和日志检查。若重算仍报错，保留两次记录并停止。`--first-batch`、内存不足、降噪报错与非零退出都不会触发这种重试。

在工作机上重复渲染了第 57759 帧，用于区分内存不足与逐次计算的细微差异。直接比较 3840 × 2160 的 RGB 原图，任一通道变化就计一个像素。系统分配库的重复渲染有 1,473 个像素变化。改用临时文件承接大块缓冲区后有 1,454 个像素变化。两次与已登记帧的最大差值都为 1/255。这两张试片只供诊断。完整结果见[三组两两比较](../data/metadata/xiasha76-buffer-trial.json)。

最初尝试在装入场景时就把分配转到硬盘，产生了大量反复写入，已停止这种做法。只在渲染阶段转移大块数据时，试片的交换空间采样峰值由约 6,100 降至 4,050 MiB，仍会增加磁盘读写。两次整机负载有差别，且人为设定的进程上限不同，不能据此估计全片节省的内存或时间。工作机有足够余量时优先使用系统库。

### 保存单独的 4K 镜头

每段都有来自本地混音的对应片段。UHD 单镜沿用原光比。D15 的树荫曲线只用于完整影片的相应剪辑版本。D13 按上文制作，D18 用 `lake_cut.py` 的 `post`、`encode`、`readback`、`keep` 和 `check`。其余四镜在原生整镜通过后用以下步骤，每次取 5、14、15、17 之一。

```bash
"$CV" scripts/native_excerpts.py "$n" build
# 先在 scratch/xiasha76-excerpts 检查临时成片和报告
"$PY" scripts/native_excerpts.py "$n" keep
"$PY" scripts/native_excerpts.py "$n" check
```

原机保存完整序列。便携包只带经过核验的原始选帧和压制好的单镜。脚本在发布前逐项检查帧数、时间戳、色彩标记、音频采样数、逐帧解码亮度误差与源帧清单。独立片段不得由高清影片放大。

### 保留精细版与另存终剪

四镜精细版使用 `detail_print.py` 的 `build`、`verify` 和 `keep`，每一步传入相同的 `--d13 quarter --d14 tent --d15 quarter --d18 quarter`。复核用 `python scripts/detail_print.py check`。另外试用完整信义楼与越肩镜头时，在同一工程执行以下命令。

```bash
"$CV" scripts/final76.py print build
"$CV" scripts/final76.py print verify
# 查看 scratch/xiasha76-master 中的影片和对照结果，确认采用后才保留
"$PY" scripts/final76.py print keep
"$PY" scripts/final76.py print check
```

终剪重用四镜版的插入、全长解码和剪辑检查程序，使用独立的目标路径。复查时核对另外两镜之外所有视频包及整条音轨。切点与运动曲线保持不变。保留后用 `final76.py movie create` 在 Blender 中创建轻量剪辑。无损剪辑需先打开原光比图序列工程，再用 `final76.py frames create`。分别重开新文件，以相应的 `movie inspect` 或 `frames inspect` 加 `--gallery` 和全新的检查目录保存样本。最后用外部 Python 执行同类 `verify --gallery` 和 `check`。不要在已有成品上运行创建命令。

### 终剪的六处取舍

播放[完整终剪](../output/xiasha76-axis/campus-master.mp4)后，在[放映室](../output/HDU-axis-xiasha76.html#master-F56480)用 D 切换到树荫版。两版使用同一曲线和时间轴。下面是在实际压制成 MP4 后、同一批原高清轨迹上得到的结果。每次取镜头内连续三帧，沿双向跟踪的同一位置计算 9 × 9 局部亮度的变化，取第 95 百分位，再对该镜各次取中位数。单位为 0–255 的亮度级。右列是强边缘区域的 Sobel 梯度均方根之比。

| 段落 | 树荫版 | 终剪 | 变化量下降 | 强边缘比 |
| --- | ---: | ---: | ---: | ---: |
| D05 信义楼 | 1.3154 | 1.2351 | 6.11% | 100.05% |
| D13 校内四季 | 1.2904 | 1.2329 | 4.46% | 99.95% |
| D14 文一苑 | 2.4087 | 2.1613 | 10.27% | 98.59% |
| D15 藤廊 | 1.5377 | 1.4886 | 3.19% | 100.01% |
| D17 田径场 | 1.2244 | 1.1852 | 3.20% | 99.58% |
| D18 月雅湖 | 1.0534 | 0.9542 | 9.42% | 98.42% |

[逐镜报告](../data/metadata/xiasha76-master-print.json)还在新画面上重新找点，并用低分辨率稠密光流复查。遮挡、纹理移动、正常反射变化和跟踪误差也会贡献数值。信义楼较大波动减少，所有样本的均值却从 0.433 升到 0.439。文一苑仍是扰动最大的片段。保留 0.44 帧快门，不靠叠帧抹平冲刺中的手臂、跑道线和水纹。在[跑道近看](../renders/xiasha76/sky-watch/details/StartBlock.png)能分清橡胶碎粒。高速掠过时，毫米级颗粒在正常运动模糊下会融合。

[与四镜版逐包核对](../data/metadata/xiasha76-master-delta.json)只改变 D05、D17 的 336 个视频包，沿用其余 1,968 个视频包及全部 4,501 个声音包。D17 先从起跑器后追到运动员肩侧，运动员出画后相机再拉高。第 57693、57723 和 57734 帧可分辨这三个阶段。切到 D18 后速度降下来，用水面反光和建筑剪影收束。

### 从压制后的影片再找闪烁

[原光比](../data/metadata/xiasha76-stability.json)和[终剪](../data/metadata/xiasha76-master-stability.json)各从 21 镜实际解码了 2,304 帧。去掉每镜的两端，共有 2,262 组三帧。把画面缩到 640 × 360 后估计双向运动，只取能跟回原位、相邻两帧亮度接近的位置。以下的 P95 是每组三帧里局部亮度残差的第 95 百分位，按镜取中位数。峰值占比是这一镜中残差大于 5 级的点在有效点里所占的最大比例。它与上表的原尺寸特征点方法有不同的分辨率和取点方式。

| 镜头 | 原光比 P95 | 终剪 P95 | 原光比峰值占比 | 终剪峰值占比 |
| --- | ---: | ---: | ---: | ---: |
| 信义楼 | 2.26 | 2.23 | 0.417% | 0.380% |
| 树下 | 1.50 | 1.49 | 0.573% | 0.540% |
| 校内四季 | 1.41 | 1.38 | 0.684% | 0.626% |
| 文一苑 | 2.97 | 2.92 | 2.022% | 1.912% |
| 藤廊 | 1.78 | 1.68 | 1.554% | 1.244% |
| 田径场 | 1.65 | 1.61 | 0.569% | 0.469% |
| 月雅湖 | 1.06 | 0.98 | 0.206% | 0.179% |

[文一苑第 57409 帧](../output/HDU-axis-xiasha76.html#master-F57409)仍有最大的局部变化。相邻帧中，前景细枝横过亮窗，遮挡边缘明显移动。该处 P95 从 3.48 降到 3.40。树下的峰值占比下降，逐帧占比的中位数却由 0.200% 升到 0.207%。因此保留局部运动和原快门，避免进一步平滑抹掉窗格和枝条。该指标不能确定每处变化的成因，也没有覆盖被遮挡后无法跟踪的区域。

还原这项检查可在安装 OpenCV 的外部环境下运行下列命令，输出另存到新文件。报告中最差位置的 `frame` 从 1 开始，加 56000 对应三维时间轴。

```bash
mkdir -p scratch
python scripts/temporal.py output/xiasha76-axis/campus-master.mp4 scratch/review-motion-76.json --edit sky --width 640
```

### 实际渲染花了多久

[原机计时记录](../data/metadata/xiasha76-render-time.json)逐一对照了 2,304 张高清和 840 张原生 4K 的文件内容、登记摘要及批次日志。下表只计有验收帧的批次。进程时间已经包含渲染时间。整项工作的历时还包括试拍、停机、失败、后期和检查，不能由两列相加得出。

| 原始成帧 | 张数 | 接受的批次 | 帧渲染合计（秒） | 批次进程合计（秒） |
| --- | ---: | ---: | ---: | ---: |
| 1080p 全片 | 2,304 | 79 | 35,265.600 | 36,645.407 |
| 4K 信义楼 | 96 | 95 | 14,731.040 | 16,408.472 |
| 4K 校内四季 | 192 | 97 | 27,284.270 | 29,156.539 |
| 4K 文一苑 | 72 | 42 | 11,960.040 | 12,676.695 |
| 4K 藤廊 | 96 | 49 | 16,720.240 | 17,590.476 |
| 4K 田径场 | 240 | 157 | 31,834.500 | 34,664.998 |
| 4K 月雅湖 | 144 | 74 | 18,687.640 | 19,995.842 |
| 4K 六镜合计 | 840 | 514 | 121,217.730 | 130,493.022 |

另有高清 4 个、4K 12 个已退出批次未登记有效帧，相应进程时间为 254.441 秒和 1,261.972 秒。一个高清批次缺结束状态。两组原始缓存约 8.21 和 10.95 GiB。私有逐帧包中虽然也有 3,144 张 PNG，保存的是压制前的高清后期结果，不能用它们续算 4K。

**下一次先检查有改动的部分。** 比较曝光时，打开已有同机位图和最暗帧。比较噪点时，在同一镜头中选连续三帧，保留整张图的取样、合成和快门条件。确认有改善再扩到全镜。只改字幕、音量或剪点时，可直接使用[逐帧时间线](EDITING-76.md)。原机使用 `python scripts/cache_cost76.py --cache D17` 等命令重扫原始帧，在独立目录首次写入报告时使用 `--save`。整校包内使用 `--check` 校验统计和随附记录。

### 单镜和终剪的逐帧对应

首次出片后，完成六段 4K 文件和终剪的检查，再执行 `python scripts/playback76.py --save`。在解压的私有工作包内去掉 `--save` 即可复核。测试独立解码整片和全部原生单镜，读取 480 × 270 亮度平面。每一帧先减去与候选画面的平均亮度差，再与终剪同一秒、同一帧及镜内相邻帧比较。误差最小的位置必须是原定帧号。镜头首尾只检查镜内一侧，避免跨切点比较。这个检查用来发现错位、掉帧和重复帧。清晰度和降闪收益需要看原生尺寸和同轨迹测量。

### 离线放映页和对照手册

先完成整校取景、封面、影片和剪辑校验。便携手册仅引用本地渲染及校方来源链接。在具备授权实拍文件的原工作机执行首行时可加 `--inspect`，另生成只能本机看的实拍页。其余页面使用相对路径。不要单独移动网页、影片或 `scenes` 目录。

```bash
.geo/bin/python scripts/sky_book.py xiasha76 --width 1920
.geo/bin/python scripts/verify_stage.py xiasha76
.geo/bin/python scripts/axis_seasons.py
.geo/bin/python scripts/axis_seasons.py --check
.geo/bin/python scripts/axis_desk.py --with-master
.geo/bin/python scripts/axis_desk.py --check
.geo/bin/python scripts/test_axis_delivery.py
```

只装好原光比版、树荫版和四季单镜时，可用 `--with-uhd` 替代 `--with-master`。加 `--with-detail` 可接入四镜精细版。完整终剪需六段单镜和两份轻量剪辑的独立校验记录。

最后一个测试读取相机检查记录、机位表及校园地物，核对 21 段起止、各播放方式和跨季固定机位。在带 Playwright 的环境还可运行 `python scripts/check_axis_desk.py --browser /opt/google/chrome/chrome`。有本地实拍手册时加 `--private`。浏览器会在离线环境检查逐帧跳转、地图、同步对照、漫游入口和窄屏操作。若重新剪辑或改动依赖文件，使用新版本生成页面和校验记录，不修改历史版本的签名。

在保留第 65、68 版完整帧库、独立无字剪辑和配乐的本机，可继续执行 `.geo/bin/python scripts/axis_history.py` 和 `.geo/bin/python scripts/axis_history.py --check`。第 76 版原速对照页创建于 `output/compare-65-68/xiasha76.html`。哈希 `#lake65` 定位第 65 版第 49265 帧及第 76 版第 57825 帧，`#D13` 比较第 68 版第十四镜和 76 版第十三镜。浏览器验证使用上面的脚本加 `--history-only`。此页依赖工作机历史资料，不收入整校工作包。

在干净的本地源码副本内准备好全部已核对的资料后，执行 `.geo/bin/python scripts/package_sky.py xiasha76 --width 1920 --dry-run` 核对整校工作包清单，省略 `--dry-run` 生成整校包。准备无损剪辑包时加 `--png-edit`。两个包及校验值均输出到 `output`，包外另存整校成帧和本机实拍资料。开放组件单独构建。解压后的核验步骤见[构建说明](BUILD.md)。

## 打开交付物

从 [README](../README.md) 进入母版、漫游版或分镜。Linux 下使用 `scripts/open.sh` 会自动加载 HDU 面板。单独打开 .blend 不需要允许自动执行外来脚本。使用 Blender 5.3.1，先在实体模式定位目标。当前校园约 6.3 万个场景对象，Cycles 路径追踪预览和最终渲染都需要重新建立加速结构。首次打开和切换天气时请留出时间。

### 第 74 版的取景和正片

先检查[建筑图册](../output/HDU-library-xiasha74.html)、[整校取景](../output/HDU-review-xiasha74.html)和[渲染母版](../scenes/xiasha74.blend)。正片保留第 72 版的摄影轨迹、时长、拍点和后期留白，与 73、74 版的校园修订共同复查。图书馆附近看书库、柱后的内梯和林下座椅，文一苑看两侧树列、柱脚与藤架。四季镜头仍在学林街。正式画面没有叠加字幕。

**选择试拍成本。** 只想判断路线和剪点时看已有的 63 个首中尾与 91 张飞行样帧。检查材质和高光时看建筑图册原图。核对噪声和闪动时必须看连续帧，分开检查遮挡、穿过树冠、冬雪、起跑和夜景。74 版试拍了八处各连续三帧，宽 2,304 像素、48 采样。机器冷启动和首次建立光追结构的时间不能直接乘以 2,304。每组三帧也无法说明整段稳定。使用 `--trial` 试拍的文件仅落在 `scratch` 下，绝不写入正片。

四张封面取自同一母版内的独立相机。蓝调为第 215 帧的静态相机，冬景用第 57338 帧的天气与雪。原生 3,840 × 2,160、128 采样，OptiX 路径追踪、1,536 像素分块、CPU 降噪和全精度合成。第一轮湖面构图在 Blender 正常退出后报出约 64 字节未释放，隔离后重拍。两次解码的 RGB 共有 1,052 个像素相差一级单通道值。交付使用重拍件。只读核对见[相机、处理和图像摘要](../data/metadata/xiasha74-covers.json)。

**在原工作机重跑。** 以下为分阶段命令，使用项目根目录、核验过的 74 版场景、图册及下文的本机降噪库。先配置独立的 OpenCV 环境 `POST` 和项目环境 `PY`。保存好旧件，整套重跑在独立副本执行。改过几何、天气、相机或采样后要另选版本和输出目录。

```bash
export PY="$PWD/.geo/bin/python" POST="$PWD/scratch/recon/bin/python"
bash scripts/sky74.sh covers
"$PY" scripts/keep_covers.py xiasha74 --primary Ripples --winter WinterLibrary
bash scripts/sky74.sh first
bash scripts/sky74.sh render
bash scripts/sky74.sh verify
for step in post encode decode signal timeline inspect pixels compare
do
    bash scripts/sky74.sh "$step" || exit 1
done
```

* `first` 可选，完成第一批 12 张正式帧就停下。已有相同配方的有效帧时，`render` 先做完整性检查，再补缺。正常每批至多 32 帧，每个 Blender 进程限制在 10,500 MiB 内存、7,400 MiB 交换空间。出现资源紧张时可用 `small-batch` 恢复，至多 8 帧。另一个终端用 `bash scripts/sky74.sh status` 区分已登记帧和当前进程的临时文件。单看显卡负载会误判降噪、写盘和加载期间的状态。
* 成片为原生 1,920 × 1,080，24 fps，中心快门 0.44 帧，固定蓝噪声种子。普通镜头 48 采样，D08 为 52，D10、D12、D15、D17、D18、D20、D21 为 56，D11 为 64。影片使用 GPU 降噪和 CPU 全精度合成。每张图来自同一份 74 版母版，使用 `renders/xiasha74-sky-1920` 和 `renders/xiasha74-post-1920` 区分原始帧和稳像帧。
* 检查一段时可以用 `bash scripts/sky74.sh post 8 15`，需对应整镜已通过日志和逐帧摘要检查。整片交付前再运行一次不带镜号的 `post`。按镜头边界做双向光流匹配，保护遮挡、刻字和高反差区域。独立的跟踪和梯度检验都用原生分辨率。稳像只调整匹配位置的小幅亮度和颜色扰动，摄影机路径和时间不变。
* `inspect` 包含仅原机有权使用的实拍对照，其他工作副本只执行 `book`。原机的 `compare` 还需要保留的早期版本。网页检查方法见[探索手册](EXPLORE.md)。要重做 4K，必须另建与 1,920 版本隔离的配置与帧目录，逐镜在目标硬件试验。下面的 4K 数值均是第 72 版的记录。

### 第 72 版成片与剪辑工程

两个成片均为 24 fps、96 秒的 H.264 High，Rec.709 有限范围，双声道 AAC。视频文件和 `CREDITS.txt` 放在同一目录。每个剪点均有可独立解码的关键帧。两份文件实测响度 −15.86 LUFS、真峰值 −2.67 dBTP，解码得到 4,608,000 个双声道采样时刻，逐两秒与母带零偏移相关系数最低 0.9983。

| 打开 | 媒体与复核 |
| --- | --- |
| [原生 4K](../output/xiasha72-sky/HDU%20Through%20the%20Lens%20-%20xiasha72%20-%203840.mp4) | 806,344,793 字节。[编解码记录](../data/metadata/film-xiasha72-3840.json)与[亮度信号](../data/metadata/xiasha72-signal.json) |
| [1080p](../output/xiasha72-sky/HDU%20Through%20the%20Lens%20-%20xiasha72%20-%201920.mp4) | 284,406,835 字节。从同一套稳定化图像缩放后独立编码。[编解码记录](../data/metadata/film-xiasha72-1920.json) |
| [视频剪辑版](../scenes/xiasha72-cut.blend) | 画面链接 4K MP4，音频为内嵌无损混音。时间轴 1–2304，片内第 1693 帧蹬地。 |
| [无损序列剪辑版](../scenes/xiasha72-cut-frames.blend) | 画面链接 `renders/xiasha72-post-3840` 下的 2,304 幅图像，保留文件夹相对位置。重调节奏或加字后，另选新文件输出。 |

[两种时间轴的读回检查](../data/metadata/xiasha72-editor.json)逐一核对 22 条素材、22 个标记、相对路径、连续帧区间及内嵌混音。按 100% 比例渲染每镜首、中、尾，在 480 × 270 的低通图上与目标和相邻帧竞争匹配，126 次均命中。逐帧版还核对了全部 63 张原生 4K RGB，像素差异为零。旧的 50% 缩放测试会在高频区域引入额外误差。57380 帧用半幅读回时平均绝对差为 2.1094，原生尺寸为零。检查程序不会降低匹配要求来接受缩放差异。

### 从对照图转入三维

在[逐镜报告](../output/HDU-review-xiasha72.html#reference)任选一台对照相机，例如 `Library25`。点击「复制机位名」，在 HDU 面板「机位、帧号或全景视角」中粘贴，再点击结果即可从同一位置转头观察。搜索「配准」可展开查看 86 个机位。选择「从此处自由行走」可沿路继续，部分视点在空中，应注意高度。仅切换视口，时间线、成片相机和渲染设置不变。透视视口沿用自己的宽高比和中心，实际移轴与精确构图见报告。选择天气或「四季与起跑」后可以在原位置复看光照和动作。悬停在时刻按钮上可对照三维帧号、剪辑帧号和片内秒数。

### 按帧核对正片

在逐镜报告「看阳光穿过树冠」下展开逐镜亮度表。点击带下划线的数值，播放器按三维帧号定位到该帧的时间中点。也可在播放器下输入 56001–58304，点前后帧检查连续变化。看片版为 1080p，原始统计取自 4K。用亮度异常位置定位检查范围时，结合画面中的阴影、纹理、开灯和真实运动判断。具体计算与限制见[研究记录](research.md)。

### 从一帧画面到附近的校园道路

在播放器旁点「显示相机方位」。红线是当前镜头，箭头表示镜头的水平朝向。场景 Z 相对于工程零平面。要沿镜头观察，可直接复制此帧，在漫游版 HDU 面板的搜索框粘贴四位或五位数字，选择「从该帧恢复相机」或「在此帧自由观察」。按空格沿当前时间线播放。数字均指场景帧，与剪辑工程相差 56,000 帧的规则只适用于正片。

点「到最近的步行点」，可以从空中视角转到东线或西线上水平距离最近的一帧。点按路线图、拖动滑块或按方向键能够继续前行。箭头跟随视线转动。页面下方有 12 张沿途取景，每张都写有实际帧号。当前位置与样张不同时，图下注明沿路距离，点文字可跳到拍这张图的那一帧。支持在 Blender 中按同一号码恢复原相机和路线范围，随后可从当前位置自由走动。两个视点间的水平间距不表示有一条直线通路。

### 从浏览器进入同一位置

打开 [360° 校园](../output/HDU-360-xiasha72.html)。图像与方位图都在一个 HTML 文件内。拖动环视、滚轮或双指缩放、轻点画面或按 H 收起控件。按 Home 恢复初始方向，方括号键可以换站。点「放大选站」可在方位图上选择位置，东侧研究生区单独显示。设备无法使用 WebGL 时可在电脑浏览器打开[软件模式](../output/HDU-360-xiasha72.html?software=1)，或在本地文件地址末尾加 `?software=1`。

从[学林街](../output/HDU-360-xiasha72.html#WinterAvenue-Winter)、[图书馆](../output/HDU-360-xiasha72.html#WinterLibrary-Snow)、[起跑线](../output/HDU-360-xiasha72.html#TakeYourMarks-Set)或[湖边](../output/HDU-360-xiasha72.html#Ripples-Blue)进入，转头后点左上角切换季节、动作或光线。网页提供定点环视。希望离开站点时，点「在 Blender 继续」，复制当前视角，粘贴进漫游面板的机位搜索框。浏览器拒绝写入剪贴板时，可以手动复制选中的文字。用第 72 版的场景与脚本。

* 「只恢复视角」沿用 Blender 当前时间，改变自由视口。与原窗口长宽比不同时，保持长边视角。
* 选择同步时间时，起跑、季节使用对应的动画帧。晨昏和晴雨跳到同一预设的天气样板。东区通道和文一苑藤廊分别跳到 56768 和 57464 帧。固定机位的人物相位与网页可能有差别。部分镜头位于空中或贴地，切换为行走前先看相机高度。

### 解压和核对

保留各包的相对路径。工作包和全尺寸逐帧剪辑包分别解压到**不同的空目录**。工作包根目录中的 `SHA256SUMS` 只对应交付时的文件。二次编辑或试验请另存。解压后、编辑前运行以下指令可逐文件验证。

```bash
sha256sum --check --quiet SHA256SUMS
```

### 两种剪辑方式

* 轻量时间线 `scenes/xiasha72-cut.blend` 链接 `output/xiasha72-sky` 中的主片。原片的声音不会二次混入，第一轨使用内嵌 48 kHz 立体声 WAV。适合快速拆镜和检查乐句。
* 逐帧时间线 `scenes/xiasha72-cut-frames.blend` 在独立包中，与 `renders` 下的 2,304 个 PNG 配套。它们经过同镜时域降噪，保留原始分辨率，可以直接进行新剪辑。前期渲染的另一套原始 PNG 保留在工作机。
* 两版从 1 开始，24 fps。与三维场景相比偏移 56,000 帧。第二轨是 21 段画面，第三、四轨留空，可按需要添加文字或图形。打开序列编辑器把鼠标放在轨道区域，按 Home 查看全部片段。起跑锚点在第 1,693 帧。另选导出文件名，避免覆盖原片。

## 本机环境与隔离重建

以下命令在工程根目录的 Bash 运行。实测平台为 Linux、i7-12650H、16 GB 内存、16 GB zram、RTX 4060 Laptop 8 GB。使用 Blender 自带 Python 组装、检查和渲染，地理、拓扑和数据预处理在独立 Python 运行。中间模型为 `scratch/xiasha72.npz` 中的数值数组和 UTF-8 JSON 字节，不启用 pickle。准备 ffmpeg、ffprobe、系统简体中文字体和有足够空间的本地盘。

```bash
uv venv --python 3.14 .geo
uv pip install --python .geo/bin/python -r requirements.txt
export PY="$PWD/.geo/bin/python"
export HDU_SANS_FONT=/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc
export HDU_FONT_INDEX=2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MALLOC_ARENA_MAX=3
"$PY" scripts/package_sky.py xiasha72 --verify-local
"$PY" scripts/finish_maps.py --offline
"$PY" scripts/sky_maps.py --offline
"$PY" scripts/campus_assets.py
```

`--verify-local` 在刚解压的工作包使用。原始 Git 工作机可改用 `--check-inputs`，没有本地资产的纯源码检出不含完整输入。系统字体路径可调整，索引应选简体。构建使用已核验的贴图、标识轮廓、角色底模及 96 秒混音，无需原始 MP3、订单压缩包、用户照片或视频。首次获取与已验证 SHA-256 相符的人物和植被资产可用 `scripts/campus_assets.py --fetch`，只有缺少的文件会下载。详见 [SOURCES](../SOURCES.md)。

```bash
systemd-run --user --scope -p MemoryMax=10500M -p MemorySwapMax=7400M \
    /bin/bash scripts/rehearse.sh xiasha72
```

命令在 `scratch/rehearsal-*` 创建独立目录，复制构建输入和建模脚本，重算投影拟合、清单、拓扑、路面与纹理遮罩，重建两份 Blender 场景和旧音轨，复查导航、几何指纹及材质。比较不含容器时间戳的模型数组摘要。新文件的二进制 SHA-256 可能不同，其成帧须放入新的专用目录。只需研究几何或改动生成器时以这一步为主。

### 另起场景迭代

先保留修改前的 `data/processed`、建筑清单、相机解算、许可、采集日期和版本号。第 72 版沿用现有轮廓。修改场景生成器时先确认脚本中各版本的分支和新名称可用，在隔离副本执行。示例中的 73 是新版本号的占位，不应指向已有工程。

```bash
v=xiasha73
test ! -e "scenes/$v.blend" && test ! -e "scenes/$v-explore.blend" || exit 1
"$PY" scripts/inventory.py --edition 73
"$PY" scripts/fit.py
diff -u data/metadata/buildings-xiasha72.csv data/metadata/buildings-xiasha73.csv
scripts/make.sh "$v" --edition 73
scripts/studio.sh "$v"
HDU_QA=gallery scripts/qa.sh "$v"
```

`studio.sh` 还会读取 `audio/through-01`，首次生成可先运行 `"$PY" scripts/score.py`，或使用上一步隔离重建生成的工作目录。若清单有预期变化，逐项复核后再继续。`HDU_QA=study` 检查母版和漫游版，渲染正反面、天气、路线、首中尾与关键镜头。设为 `gallery` 另生成 86 个照片配准角度与核对试稿。`--inspect` 只用于本地有授权照片和影像的原工作机。调查阶段检查 `scratch/$v-check-failures.txt` 及各日志，重建和联检都不写入母版。

## 原生尺寸和低显存工作方式

先确认可用设备与磁盘。逐帧存两套 3840 × 2160 PNG 时建议预留约 100 GiB 供渲染和后期，打包与解压另留空间。单卡依次运行同一台 Blender，一次仅启动一个完整校园。接通电源，避免同时打开大场景。不要关闭系统内存保护。脚本预设 Linux 用户会话下的 systemd 临时进程，单个工作进程限制为 10,500 MiB 内存和 7,400 MiB 交换空间。其他配置可按实测调整 `--ram` 与 `--swap`。不支持 systemd 且有足够可用内存的环境可显式使用 `--direct`，此时限额需另行设置。

本机的 Blender 动态链接系统 OIDN 2.5.1。标准 GPU 降噪在雪景超出 8 GB 显存，CPU 降噪在该场景下也受到总内存限制。解决办法见[实测记录](research.md)。Blender 在 Cycles 的一张 4096 像素分块里计算整幅图。OIDN 对全幅作有重叠的小块推理，保持三通道高质量降噪。所有风格和曝光依旧在母版合成节点及 AgX 中处理。

本机使用的可选构建依赖 Linux 上的 `g++`、`ldd`、`/usr/include/OpenImageDenoise` 与对应的系统 2.5.1 核心及 CUDA 设备库。仅需构建一次。已有源码归档时将 `--fetch` 换为 `--archive /path/to/oidn-2.5.1.tar.gz`，校验值相同。没有把动态库复制进发行包。这个构建只在明确选用的 Blender 子进程生效。

```bash
"$PY" scripts/oidn_budget.py --fetch
"$PY" scripts/oidn_budget.py --check
"$PY" scripts/test_produce_sky.py
gpu=(--denoise-device GPU --tile-size 4096 --oidn-300)
```

有充足显存且使用自带 OIDN 的 Blender 可改用 `gpu=(--denoise-device GPU --tile-size 4096)`。有大容量系统内存、显存较少的机器可用 `gpu=(--denoise-device CPU --tile-size 4096)`。CPU 光追还需要加 `--device CPU`。使用不同设备、版本、构建或参数时需换缓存目录，先用困难段落实测。内置预览 DLSS 的有无不影响这些步骤。

### 先听节奏，再看材质

保持完整剪辑时长和 24 fps，先用摄影机预演检查构图、切点和音乐。已经有原始画面的镜头可直接查原片。只有发生几何、灯光或运镜变更时才需要试拍新帧。长渲染前，重点检查镜头的首中尾、最暗的树荫、近距离擦肩、快速转弯及连续几帧的稳定性。

可选预演在 Linux 使用 Blender 5.3.1、g++、OpenMP、Embree 4 的开发文件、FFmpeg 与 ffprobe。无需额外纹理或显卡。下列命令都在工程根目录独立执行。若 Blender 没有链接 oneTBB malloc，去掉 `--compact`。

```bash
.geo/bin/python scripts/test_preview_cut.py
.geo/bin/python scripts/preview_cut.py xiasha72 --compact --threads 5 --width 576 --samples 1 --sheet 56060 56782 56916 57044 57178 57220 57274 57338 57464 57685 57693 57727 57894 58232
.geo/bin/python scripts/preview_cut.py xiasha72 --compact --threads 6 --first 57685 --last 57732
.geo/bin/python scripts/preview_cut.py xiasha72 --compact --threads 6
```

每次运行会打印 `PRIVATE LAYOUT` 和独立文件夹的绝对路径。单幅检查在其中保存按帧号命名的 PNG，连续镜头保存为 `layout.mp4`。有漫游位置表时，运行 `.geo/bin/python scripts/check_rehearsal.py 文件夹路径`，核对实际相机、逐帧时间、混音、源文件摘要与输出。程序也能逐次检查多个文件夹。预演保存在 `scratch`，无法混入正式序列。

| 本机实测 | 输出 | 用时含启动和核验 |
| --- | --- | --- |
| 构图与季节 | 14 张，576 × 324，1 采样 | 22.3 秒 |
| 起跑至越肩 | 48 帧，768 × 432，2 采样，含声音 | 34.1 秒 |
| 21 镜完整预演 | 2,304 帧，768 × 432，2 采样，含声音 | 16 分 5 秒 |

见[逐次复核](../data/metadata/xiasha72-rehearsal.json)。独立复核的二次解码时间未计入表中。原工作机上复用 12 张已完成的原生 4K 画面与后期帧生成对照页只需约 1.4 秒。

预演只需主要轮廓、运动和遮挡。植被疏密、阴影、夜间光源、玻璃、纹理、景深、降噪和动态模糊都需要原片判断。两个时刻的采样可能把高速边缘分成两条，按整数帧更新的角色也缺少快门内的姿态变化。下面的原尺寸方法可确认这些细节。

### 原尺寸检查

在有原始成帧的工作机上，优先使用已有的 [12 张重点](../output/HDU-pixels-xiasha72-original-quick.html)、[30 处前中后三张](../output/HDU-pixels-xiasha72-original-focus.html)和[连续局部](../output/HDU-pixels-xiasha72-original-motion.html)。片段按原生像素裁切，可切半速、暂停、前后单帧，查看当前帧在整幅图中的位置。田径场可以切换固定和跟随肩部。浏览器窄时会缩放播放窗口，判断细节请回到原图的 1∶1。页面按生成时刻收录已验收帧，重新运行可更新。使用本机相对路径，工作包不含原片。

```bash
.geo/bin/python scripts/sample_sky.py xiasha72
.geo/bin/python scripts/pixel_desk.py --preset focus
.geo/bin/python scripts/pixel_desk.py --preset motion
.geo/bin/python scripts/pixel_desk.py --at 56916 57428:57430
.geo/bin/python scripts/pixel_desk.py --preset all
```

新版本沿用当前的 21 镜时间表与锁定设置时，写完新母版后先做小规模试拍。把例中的版本号换成新版本。脚本会在已有正式序列时直接读图，否则在加了 `--render` 后用相同 4K 尺寸、32–36 采样、快门、OptiX 和有界 OIDN 试拍。需要前述本机 oneTBB 和 OIDN 配置。按所选范围和母版摘要另开 `scratch` 目录，可续跑。不要将试片复制进正式序列。相机改动后先复核取景框命中位置，必要时调整 `LOOK` 和 `WINDOWS`。

```bash
.geo/bin/python scripts/sample_sky.py xiasha73 --preset quick
.geo/bin/python scripts/sample_sky.py xiasha73 --preset quick --render
.geo/bin/python scripts/sample_sky.py xiasha73 --at 57452:57475 --render
```

| 目的 | 建议范围 | 原生帧数 |
| --- | --- | ---: |
| 当次改了哪一处 | `--at` 指定中心或连续范围 | 自选 |
| 材质、日夜和色彩 | `quick` | 12 |
| 21 镜首中尾 | `edit` | 63 |
| 30 处近邻细节 | `focus` | 90 |
| 穿堂、读书园、四季、藤廊、起跑、月雅湖、问鼎广场夜景 | `motion` | 192 |

先在需要的范围检查单帧，再对不确定的段落试拍连续帧。抽帧节省的是需要计算的帧数，单帧设置不变。完整的运镜和音乐仍需整段连看。原有 18 张的试拍使用早期采样，方法保留如下。

### 72 版的暗部、运动和细节

在制作机打开[原图与时域处理逐帧对照](../output/HDU-pixels-xiasha72-original-all.html#57449)，可读全部 2,304 对 PNG。另有[七段原尺寸循环](../output/HDU-pixels-xiasha72-original-motion.html#58153)和起跑跟随窗口。缩放浏览器会改变屏幕显示比例。图块生成时已经用独立 PNG 解码器核过每个 RGB 值。页面需要本机两套完整的图像序列，离线工作包中的电影可直接播放。

| 要看什么 | 位置 | 观察和测量的边界 |
| --- | --- | --- |
| 进入树荫后还能看见什么 | D08、D15 各 96 帧 | 与 68 版同焦距、最近相机中心配对。位置相差最多 0.343、0.242 米。统一为 1920 × 1080，按 0.2126、0.7152、0.0722 对编码后的 RGB 加权。低于 6/255 的画面占比中位数分别从 7.17% 降至 0.00%，从 8.01% 降至 1.75%。藤廊中间调中位数从 27 到 28，最暗一帧 57449 仍有 3.99% 落在低端。场景、光照和速度都有变化，无法把两版的差异归因于单一因素。 |
| 蹬地、迎风和越肩 | 57685–57732 | 在同一组原生像素上测未经归一的 3 × 3 Sobel 梯度。以原片梯度至少 140 的像素为准，跟随窗口、脚部与跑道三组的处理后与原片梯度范数之比中位数依次为 0.99662、0.99783、0.99980。脚部只计在画面内的前 28 帧。窗口也包含背景，不能据此判断骨骼动作是否准确。 |
| 夜灯和地面反射 | 58137–58160，特别是 58153 | 全片配对波动第 95 百分位最大的三连帧位于 89.67 秒。497 个有效位置中，超过 5 个亮度级的从 11 个减至 8 个，有 3 个位置的偏差增加了 1 级以上。窗口中心为原片像素 (2472, 1848)。留意反光、树枝的遮挡和柱面细节。 |

[全片运动匹配](../data/metadata/xiasha72-matched.json)只追踪原片，在原片与处理帧上重复测量相同的 9 × 9 邻域。2,262 组三连帧有 3,405,053 个有效位置，候选共 8,143,200 个。逐组取中心帧与前后两帧平均亮度的绝对偏差，均值的中位数从 0.54434 降到 0.34043，第 95 百分位的中位数从 1.71895 降到 1.20200。快速遮挡和无纹理区的许多位置无法匹配。画面中的真实亮度变化也会计入偏差。

[全片细节记录](../data/metadata/xiasha72-detail.json)使用 224 和 70 两个梯度分界，统计强、中等边缘的整体响应比，分别为 0.99743、0.98569。21 镜的首尾均与原图字节一致，镜内最大单通道改动 7 级。[局部复核](../data/metadata/xiasha72-native.json)与前述两份记录绑定。原有 68 版和 72 版序列均在时，可用外部 OpenCV 环境重测。

```bash
OPENBLAS_NUM_THREADS=1 scratch/recon/bin/python scripts/inspect_native.py scratch/recheck72/native.json
cmp scratch/recheck72/native.json data/metadata/xiasha72-native.json
```

### 连续试拍

```bash
pilot=(xiasha72 --out scratch/film70/xiasha72-native --width 3840 --samples 30
       --shot-samples 8=32 13=28 15=34 17=34 18=36
       "${gpu[@]}" --trial 56270:56272 56781:56783 57336:57338 57428:57430 57725:57727 57893:57895)
"$PY" -u scripts/produce_sky.py "${pilot[@]}"
"$PY" -u scripts/produce_sky.py "${pilot[@]}" --verify
```

分析、同镜时域处理使用独立 Python 3.12 环境。OpenCV 和 NumPy 要保持一致，以便复核每个分镜的处理记录。以下指令用新的工作目录，不要写入已经交付的检验结果。每组三张只有中间一张作定量比较，两个端点直接复制。

```bash
uv venv --python 3.12 scratch/recon
uv pip install --python scratch/recon/bin/python opencv-python-headless==5.1.0.95 numpy==2.5.5
export POST="$PWD/scratch/recon/bin/python"
"$POST" scripts/trial_sky.py scratch/film70/xiasha72-native
```

### 静帧

四幅封面用独立相机重新渲染，保留月雅湖与图书馆冬景的两种构图，均为 3840 × 2160、128 采样。另两种设备配置把末尾选项改为 `GPU` 或 `CPU`，只改变降噪设备，光追仍用 OptiX。操作前确认输出版本目录为空或确为同一批渲染断点。

```bash
systemd-run --user --scope -p MemoryMax=10500M -p MemorySwapMax=7400M \
    /bin/bash scripts/cover_sky.sh xiasha72 --oidn-300
```

确认四张图都通过退出、降噪和文件检查后，可用 `scripts/keep_covers.py` 选主图。按另外两台相机输出的文件也会保留。操作仅复制原文件并核对摘要，不加边框和文字。

```bash
"$PY" scripts/keep_covers.py xiasha72 --primary Ripples --winter WinterLibrary
```

## 正片、断点和分镜处理

[sky72.sh](../scripts/sky72.sh) 每次只做一个阶段，固定本机设备和文件名。脚本要求 Bash，默认从 `.geo/bin/python` 和 `scratch/recon/bin/python` 启动。若使用其他路径，设置 `PY` 和 `POST` 为绝对路径。以下步骤用于有完整渲染依赖的工作机。只想查看或重剪已交付内容时无需重新渲染。

在新副本复现时保留原始交付物和 SHA256SUMS。把已有的同名输出和对应检验记录另存到副本之外，避免覆盖。成片、时间线和部分记录会拒绝同名新结果。若使用另一套硬件、不同脚本或重新生成的场景，需为其建立独立目录并生成配套的检查记录。原版成帧不得补入别的版本。相机、人物和天气都从 72 母版读取。

```bash
scripts/sky72.sh render-compact
scripts/sky72.sh status
scripts/sky72.sh verify
```

本机 16 GiB 和 zram 共用物理内存，建议用 `render-compact`。它使用 4 个线程，每批 12 帧，给单个 Blender 进程设 9,900 MiB 内存与 5,000 MiB 交换上限。同时给已启用的 oneTBB 分配器设置 4,000 MiB 软限额，读入场景和渲染后归还未使用的缓存。软限额允许活跃工作集超过该值。只支持已链接 oneTBB malloc 与 proxy 的 Linux Blender。可以通过下面的空场景指令先确认 `TBB SOFT 4000` 和 `TBB CLEAN` 日志。详细对照见[制作记录](../data/metadata/xiasha72-worker.json)。

```bash
.geo/bin/python scripts/worker_memory.py blender -b --factory-startup -t 2 \
  --python-expr 'import bpy; bpy.app.handlers.render_complete[-1](None)'
```

资源充足或 Blender 未使用该分配器时，可用 `scripts/sky72.sh render`。两条指令的画面配方一致，不能同时运行。前者的负载更平缓，重新加载场景的次数也更多。每条命令持续到全部 2,304 帧生成或发生异常。可在另一终端运行 `status`，`registered` 是已验收入库的数量，当前批次写出的图另计。状态指令查询本机临时服务、写锁和最近的采样时间。只有日志存在而没有进程时，最后一条 GPU 读数可能是历史数据。`verify` 只在全部入库后运行，会重新解码并核对文件、批次、配方与现场日志，记录采样和资源用量。常规模式一次 48 帧，学林街四季最多 32 帧。两种模式都在剪点处另外开批。成帧目录 `renders/xiasha72-sky-3840` 包括以下资料。

| 文件 | 用途 |
| --- | --- |
| `source.json` | 记录母版、控制脚本、光追及降噪版本、0.44 帧快门、分镜与采样 |
| `frames.json` | 每帧通过检查后登记的文件摘要、耗时、批次名 |
| `batches/` | 各次 Blender 日志、约每 12 秒一次的资源观测和退出状态 |
| `rejected/` | 恢复时隔离未登记或摘要不符的图。保留用于调查 |

进程中止后先检查末批 `blender.log`、`status.json` 及可用空间。确认没有活动的同一批次，再按原命令恢复。续跑会校验已登记文件，重拍缺口。切勿手填日志、从试拍复制 PNG 或修改 `source.json` 绕过检查。每个 Blender 作业失败后缩小批次重试，持续失败则退出并留下现场。渲染、合成和打包分别留日志，避免丢失退出状态。

```bash
scripts/sky72.sh post 1 2 3
scripts/sky72.sh post
scripts/sky72.sh encode
scripts/sky72.sh signal
scripts/sky72.sh timeline
scripts/sky72.sh sphere-test
scripts/sky72.sh spheres
blender -b --factory-startup -t 5 scenes/xiasha72-explore.blend --python-exit-code 1 \
  -P scripts/navigate.py -P scripts/check_navigation.py
scripts/sky72.sh book
```

* 可选的带编号 `post` 只处理 `status` 中已完整入库的镜头。在内存有余量时，可与正在生成其他镜头的 Blender 分开运行。只开一份后期进程。无参数 `post` 核对或补齐 21 镜，汇总 2,262 组三帧的独立跟踪检查，同时复核逐像素改动和原始强边缘的对比度。校验数据在 `scratch/film70/matched72`、`scratch/film70/detail72` 和两份汇总 JSON 中。新 PNG 和逐镜凭据在 `renders/xiasha72-post-3840`。端点字节与原片相同，镜头内只用前后原始帧和当前帧。运动估计用 1280 宽预览，混合回原始分辨率，保持原帧率和时长。
* `encode` 分别从这套 PNG 编出 3840 和 1920 宽的 H.264，CRF 14、slow、Rec.709 限定范围，音轨为 48 kHz 双声道 AAC。保留文字署名文件和 MP4 内的署名。逐帧检查显示时间、镜头起点关键帧、整段解码和声音。若一份已经完成，另一份在修正问题并单独保留临时文件后，可用 `scripts/conform_sky.py` 加 `--widths 1920` 等指定所缺版本。
* `signal` 对每一帧的原尺寸亮度通道统计极暗与极亮面积、低反差区域和同一镜头内的全图亮度波动。另抽取原生 PNG 与 H.264 在相同帧位比较，检查整片 640 宽的时域变化。物体显露、真实光影变化和季节过渡都能产生读数，需要再看画面。`timeline` 构建、从磁盘重开两份剪辑工程，并分别抓取每镜首中尾和相邻帧作时间对照。
* 电影渲染结束后运行 `sphere-test`，检查低采样球面试片、亮度和透视方向。先看 `scratch/xiasha72-sphere-trial-1536-s8-single` 内的图，再执行 `spheres`。后者从同一母版用临时全景相机拍摄 4096 × 2048、64 采样的 36 幅全景，存放在 `renders/xiasha72-spheres-4096-s64-single`。每张用单独的 Blender 进程、三个 CPU 线程和 OptiX。不保存场景。中断后原命令验签续拍。只复查既有全景时使用 `"$PY" scripts/sky_spheres.py --verify --oidn-300`。改变机位、代码或渲染配置时，保留现有目录并另起新版本。
* `book` 生成可随工作包保留的对照报告。在有原始实拍、历史版本与媒体的原工作机上可改用 `inspect`，同时生成仅在本机使用的实拍对照和 65、68、72 版运镜对照。旧播放器的投票与原有素材保持独立。工作包包含全景网页、每个视点的位姿与图像摘要。可用 `"$PY" scripts/sky_visit.py` 复查离线网页，不需要原始全景序列或 GPU。
* 步行和飞行位置来自 72 版的 `data/metadata/xiasha72-positions.json`。上述导航检查会复核已有位置表。只在工作副本中首次导出时，在命令的最后一个脚本之后加 `-- --export-positions`。要求原始漫游版的飞行检查摘要与场景一致，已有位置表不会被覆盖。重建后应先完成新场景的飞行检查，用自身记录导出。

已生成影片时，用下列命令重新核验，不会重新编码。需要完整的原始与后期序列及批次日志。工作包仅携带这两套序列的索引和逐镜凭据，解压后用本页前面的 `--verify-local`。

```bash
"$PY" scripts/conform_sky.py renders/xiasha72-sky-3840 renders/xiasha72-post-3840 --verify
```

## 私有工程与公开组件

原始工作机从本地 Git 提交取源码清单。完成前述校验、保存当前文档和校验记录，再执行下列命令。两次实际打包均拒绝覆盖已有 ZIP，独立重做请指定 `--suffix`。包内 `SHA256SUMS` 列出每个成员的摘要。包外的 `.zip.sha256` 在 `output` 中使用。

```bash
"$PY" scripts/package_sky.py xiasha72 --width 3840 --dry-run
"$PY" scripts/package_sky.py xiasha72 --width 3840
"$PY" scripts/package_sky.py xiasha72 --width 3840 --png-edit
"$PY" scripts/package.py verify output/HDU-xiasha72-local.zip
"$PY" scripts/package.py verify output/HDU-xiasha72-edit-frames.zip
```

两个私有包都供本地研究、编辑和备份。完整校园含真实地理数据、标识、估算和多种许可的素材，分发请先读[许可说明](../LICENSES.md)。可单独分享的通用构件按[Courtyard 说明](COURTYARD.md)使用独立库，不应将本地校园工作树或上述两个压缩包一起发布。

### 看剪点和实拍

逐镜报告可用 `#D13` 直接定位学林街。「播放选中镜头」播放 48–56 秒，「连看前后镜」从图书馆门楣开始，经过学林街四季，到文一苑外景结束，共 46–59 秒。其他镜头同样按实际相邻的剪点播放，首尾两镜只带一侧。用完整的音乐判断进出节奏。

在原工作机，展开 21 镜中的任意一处「并排看实拍与取景」查看关联照片和一张模型画面。它们通常来自不同角度。同角度的标定另列在 86 台实拍对照相机中。「换个角度」保留四个检索未进前五的观察点。本机版第 15 镜另有冬季藤廊笔记，可用 `.geo/bin/python scripts/vine_notes.py` 复核已登记的五张私有缩图并重建。便携工作包只含资料描述与可公开查阅的来源链接。

## 第 73 版藤廊的低成本检查

拍摄位置与实拍比对见 [ARBOR.md](ARBOR.md)。先用 1920 × 1080、相同天气、固定随机种子、中心 0.44 帧快门和同一套高质量降噪，对照廊口、廊中、廊尾和连续五帧。每组共八帧。第 72 版 D15 使用 34 次采样，试验时把这组参数也应用于第 73 版，再单独改为 96 次。这样不会把建模差异误算成采样差异。

[同版采样对照](../data/metadata/xiasha73-sampling.json)保留两组图的摘要。平坦区高频幅度的中位数分别为 0.546 和 0.564 个灰阶。该指标包含纹理、真实细节和残余噪声。跟踪特征的选择还会受到用哪组图作为起始点的影响。两次采样存在重叠，不能把较高采样当成无噪声基准。判断运动闪烁要再看连续序列。

早期 4K 尝试在第 57417 帧三道 OIDN 记录后中断，调用栈包含显卡的 OpenGL 库，显存观测值曾到 7838 MiB。该现象不足以断定根因。以 `--host-composite` 单独试验全精度 CPU 合成，保留 OptiX 路径追踪、CUDA OIDN 和合成节点。在原版 Blender 5.3.1 中运行 [host_composite.py](../scripts/host_composite.py) 后才进入渲染。每帧检查实际合成设备，保留日志并要求正常退出。只作用于工作进程，不另存母版。

[同帧实测](../data/metadata/xiasha73-compositing.json)比较 57417 与 57449 两个时刻，CPU FULL 与 GPU AUTO 重新出图，逐通道最大差均为 1/255。整机负载、进程线程数和批次长度不同，结果不能解释为单个算子的精确误差。1920 像素宽的测量也不能代表全部 4K 镜头。第 73 版的 4K 正式缓存单独用 `scratch/xiasha73-arbor-3840-s96-host`，不接受旧批次的临时帧。

在本机使用工程根目录、`.geo` 环境和带 OpenCV 的 `scratch/recon` 环境。用 `PY` 和 `POST` 可以分别指定两个 Python。恢复已有渲染先核验配方和帧记录。以下命令用于在副本中重做试验，`pilot` 每次尝试下一批中的第一帧，请勿循环当作全段渲染。

```bash
bash scripts/vine_take.sh sample
bash scripts/vine_take.sh check-grade
.geo/bin/python scripts/vine_composite_check.py
bash scripts/vine_take.sh pilot
```

执行前检查磁盘与交换空间。一次只运行一个整校任务。首个 4K 单帧试验的观测显存峰值为 7490 MiB，约每 12 秒记录一次，可能漏过更短的峰值。内存受限时避免与另一个 Blender、整校网格压缩或 WebGL 试阅同时运行。进程返回后检查 `status.json`、`blender.log`、图像和 `frames.json`。日志、设备、画幅、图像签名或采样条件不符时不要手动拼帧。

### 第 73 版 D15 的正式段落

先按上面的试拍流程核对场景与设备。运行目录为项目根。沿用试拍的 OptiX、CUDA OIDN、CPU 全精度合成、3840 × 2160、96 采样和 0.44 帧快门。生产阶段每个进程最多六帧，首帧试拍已通过时会先补齐其余五帧。失败重试时缩短批次。当前设备每个 Blender 工作进程设置 10500 MiB 内存上限和 6750 MiB 交换空间上限。它们不保证同机其他程序拥有足够资源。

```bash
bash scripts/vine_take.sh render
bash scripts/vine_take.sh verify
bash scripts/vine_take.sh post
bash scripts/vine_take.sh encode
bash scripts/vine_take.sh readback
```

`render` 在输出目录上加锁，验证已有配方、日志、摘要和图像后跳过已完成部分。中断后用相同母版和配方重新运行。通过检查的帧放在 `scratch/xiasha73-arbor-3840-s96-host/`。不要把批次内临时图直接搬进序列。画面发生变化时换新版本名和新路径。

`post` 仅对 D15 做镜内时间稳定化，并保存光流跟踪、细节变化与两端保留记录。新序列在 `renders/xiasha73-arbor-post-3840/`。此操作需要已准备好相同版本的带 OpenCV 的环境。不要把旧版 PNG 作为后期的相邻帧。

`encode` 在工作机上另读 72 版相同帧号的后期 PNG，生成独立 4K 单镜及左右拼接的 3840 × 1080 对照。首发前要求目标目录、校验记录都不存在。重复检查用 `readback`，保留旧文件。两种文件都回读帧数、时间、声画参数和像素。对照页的两侧还要分别比对原始来源，防止左右调换。复现对照时可从 72 版逐帧剪辑包恢复旧版 PNG，双版工作包内保留 73 版后期 PNG 与 72 版的成片、剪辑和校验资料。

有全部资源后，运行 `.geo/bin/python scripts/screening.py` 生成统一入口。原工作机有实拍页和历史对照时可以追加 `--local` 另建本机入口。浏览方式见[从一个镜头走进校园](EXPLORE.md)。

### 2026-12-21 · 藤廊成片回读

[单镜](../output/xiasha73-arbor/HDU%20Through%20the%20Lens%20-%20xiasha73%20-%20D15%20-%203840.mp4)与[并排对照](../output/xiasha73-arbor/D15-72-73.mp4)都连续解出 96 个时间戳、4 秒画面和 192,000 个立体声采样。第 57417 至 57512 帧对应《逐光》00:59:00 至 01:02:23。左右分别为 72、73。场景不同，镜头、时刻和音乐相同。未添加画面题字。母版和分镜位置见[单镜交付记录](../data/metadata/xiasha73-arbor-film.json)。

| 检查部位 | 读回结果 | 如何理解 |
| --- | --- | --- |
| 73 版稳定化前后 | 94 组相邻三帧共匹配 27,589 处，亮度偏离的第 95 百分位按帧取中位为 1.700 → 1.210 级。 | 采用原生分辨率小窗跟踪。快速掠过和被遮挡位置常被剔除，仅表示可配准的部分。 |
| 边缘局部对比 | 强、中两档梯度均方根分别保留约 99.92% 和 99.58%。首尾帧逐字节不变。 | 取滤前的边缘坐标复查滤后图像。此项衡量局部梯度，不能判断主观清晰度。 |
| 73 版 PNG 到 H.264 | 换用 BT.709 亮度重新配准，共 28,831 处，亮度偏离的第 95 百分位按帧取中位为 1.223 → 1.230 级。 | 有少量编码变化。采样点与上一组不同，不能拿两组绝对数值相减。 |
| 72 和 73 的近黑面积 | 展开视频范围后低于 6/255 的像素占比中位数为 3.26% → 1.68%。两版低反差暗格的中位数为 9 → 10 格，总共 576 格。 | 改造后暗部仍有大块近景柱脚与背光面。换了几何和采样条件，不能把差异全部归结于光照。 |

[分区回读](../data/metadata/xiasha73-encoded-signal.json)把画面分成三行四列。第 57422 帧的全幅亮度偏离两侧相邻帧均值约 +4.15 级，旧版全段峰值为 2.43 级。此帧中间一行的中央两格仅 +0.10 级，左右两列平均 +6.55 级。连看前后帧，白柱快速移向边缘，阳光照到的地面露出。保留此处日照起伏。第 57493 帧的跟踪局部变化仍较明显，不能据统计断言全画面无闪烁。

回读可以在带 OpenCV 5.1.0、NumPy 2.5.5、Pillow 和 FFmpeg 的独立环境运行 `python scripts/arbor_signal.py`。默认与随附结果逐项复核。不同编码器或 OpenCV 构建的跟踪结果可能略异，可用 `--save scratch/another-read.json` 单独留存。原始第 57489 至 57494 帧的控制进程曾中断。渲染进程完成并退回 0，核对了进程退出、配置、源文件、日志及六张 PNG。该批部分资源采样缺失，未把缺项当成零负载。大作业请按上文分批、串行执行。

### 高分辨率整镜取样

原生 4K 只用于已能显示收益的镜头。D13 先取 192 帧，D14 取 72 帧。每组先用相邻三帧验证旧的 1080p 后期能逐像素重现，再在 1920 × 1080 以相同强度做时域处理。D14 的 70 个相邻三帧全部通过。共同稠密轨迹把 D14 的局部第 95 百分位中位数从 2.35 降到 1.94，底部树冠和窗格仍是最大扰动区。原生帧、缩小方法和测量脚本均写入 data/metadata/xiasha76-d14-study.json、data/metadata/xiasha76-d14-motion.json。

月雅湖先选第 57911 帧和扰动较高的第 57849 帧作试拍。水面细频段会增加，天空细噪声从约 0.148 降到约 0.103，试拍的跟踪残差中位数从 1.05 降到 0.82。藤廊先取第 57493 帧，quarter 方法在不改变光比的情况下改善了共同轨迹。D18、D15 的整镜会在相同参数完成后才进入精细版。scripts/native_compare.py 的窗口统计会把水面、天空、树冠或拱顶分开，不能当作真实材质测量。

### 无损精剪

docs/EDITING-76.md 对应的逐帧时间线把精细图像和树荫节点分开。它适合后期加字、调色和改节奏。第 3 轨可整体或逐个关闭林荫、藤廊效果，关闭后取样帧逐像素回到原图。MP4 精细版只在完整片段和全部音频包通过读回后发布。

## 《风起下沙》的高效出片路线

新版先以 1920 × 1080、72 采样完成四台新摄影机的有限重拍，保留同一校园场景、0.44 帧快门、OptiX 和 CPU 全精度合成。每批只写入完成并签名的 PNG，失败批次不会进入下一轮。新版不使用 DLSS 或插帧替代真实画面，避免镜头间产生不一致的几何和时域细节。

W06 的暗部曲线只作用于固定树荫范围，图书馆的暖色通过场景光照和原材质保留。时域检查排除剪点，逐镜检查同镜头首中尾和相邻三帧。新版正片的电影压制使用无损帧或同一版本的原片，音轨由 48 kHz 双声道母带一次混合，不在镜头剪点重复编码。

新版 4K 只从第 46–82 秒的七个完整镜头开始试拍。D 镜的原生素材和 W16 的新素材分别出具摘要。改拍镜头先经过逐帧时域处理，再用同样的 BT.709 转换和 CRF 13 编码。音频从混音第 46 秒截取，采样边界为半开区间，前后淡变不改变中间剪点。
