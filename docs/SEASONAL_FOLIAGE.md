# 季节植被校准

## 证据边界

用户在 2026-12-31 拍摄的 9–12 教和图书馆对面绿化照片记录于
`scratch/repository-sync/checks/nine12-library-reference-20261231.json`。原图留在用户下载目录，不进入仓库。它们用于核对红砖院落、低层连廊、深色玻璃带、铺装、弧形花坛、水体边线、树干位置和视线开口。

拍摄季节是冬季。照片中的稀疏树冠和休眠灌木不能直接作为影片春夏植被密度。建筑轮廓、硬质边界和树干按照片检查，春夏冠幅由同一套共享几何配合季节材质遮罩恢复繁茂度。

## 实现

`scripts/seasonal_foliage.py` 保存可追溯的密度曲线。相对冠幅为春 1.08、夏 1.18、秋 0.92、冬 0.62。这些是受照片约束的艺术化控制值，不是测绘结果。`scripts/seasons.py` 在需要休眠的共享叶片材质上加入位置噪声遮罩，完全休眠时最多隐藏 24% 的叶片面片。松类、橄榄类和共享亮叶常绿原型不参与遮罩，树干、枝条、坐标和镜头保持不变。春夏不启用该遮罩，因此不会把冬季实拍的荒芜状态复制到成片。

该方法的优点是所有镜头、网页漫游和季节切换继续引用同一套网格，避免为某个镜头制作独立树群，也避免因重复实例导致显存和渲染时间失控。渲染恢复后先用 1440px 试拍检查 9–12 教院落、图书馆前读书园和树荫段，再决定是否需要调整密度上限。

## 验证

```bash
python scripts/test_seasonal_foliage.py
python -m py_compile scripts/seasonal_foliage.py scripts/phenology.py scripts/seasons.py scripts/axis_year.py scripts/east_plan.py scripts/east_life.py scripts/reading_grove.py scripts/green_edge.py
```

未得到用户明确恢复前，不启动 Blender、渲染 worker 或任何影片渲染。

## 已保存的非渲染派生场景

在停机状态下从 `scenes/xiasha76.blend` 另存了 `scenes/xiasha76-seasonal-foliage-v2.blend`。命令如下，目标文件必须不存在以免覆盖已有版本。

```bash
blender -b scenes/xiasha76.blend --python scripts/patch_foliage_scene.py -- scenes/xiasha76-seasonal-foliage-v2.blend
```

派生场景保留 `revision=xiasha76`，只是材质校准副本。原版不变，未生成任何帧或影片。
