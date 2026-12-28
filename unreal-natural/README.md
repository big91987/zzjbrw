# 红狼 · 水库自然版

`ReservoirNatural.uproject` 是独立的 UE 5.9 C++ 工程。应用名为 `ReservoirNatural.app`，macOS 标识为 `local.redwolf.ReservoirNatural`，游戏左上角显示“自然版”。UE 旧版仍在同级的 `unreal/`。两个工程各用自己的配置、生成资产、归档和应用容器。自然版从已有的 Godot 游戏与素材读取模型，不需要改写 UE 旧版或玩家存档。

## 试玩

从山脊开到水边，先横向转动镜头看倒影，再切到午后看近岸浅水与漂木。可以用主炮打水面，也可以靠近闸口观察落水、回流和泡沫。试驾区包含战车、下车步行、局部破坏、车载武器和音效。远景建筑供室外观察。完整任务、室内、其他载具和旅程存档仍在原游戏。

| 操作 | 默认按键 |
| --- | --- |
| 向视线方向转动车身并巡航 | W |
| 倒车、左右转向 | S、A / D |
| 手动加速、刹车 | Shift、空格 |
| 调整视角、改变跟车距离 | 鼠标、滚轮 |
| 独立环顾，不转炮塔 | 驾驶时按住 Alt |
| 缩放观察 | 按住右键 |
| 停车下车、靠近上车 | F |
| 徒步移动、奔跑、换肩 | WASD、Shift、Q |
| 选择武器、开火 | 1–5、鼠标左键 |
| 切换山谷斜阳、晴朗午后、湖畔晨雾 | T |
| 切换软件 Lumen 和受支持的硬件光追 | H |
| 切换跟随视线或独立驾驶 | V |
| 重置、隐藏提示、退出试驾 | R、F1、Esc |

## 在 Apple Silicon 上运行

在仓库根目录执行以下命令。需要 Python 3.10 或更新版本和 Mac 编译工具。项目工具只为子进程选取开发目录，不改变系统的 xcode-select。

1. 安装 Unreal Engine 5.9、完整 Xcode 和 Metal Toolchain。首次启动、许可和安装步骤由本机用户完成。用 `doctor` 检查已安装的工具链。
2. 离屏画面核验需要 Pillow。录制短片还需要带 libx264 的 FFmpeg 和 ffprobe。安装到运行命令所用的环境中即可。
3. 如果仓库内还没有专用的 Godot 4.7.2，先执行 `python3 tools/macos.py`。默认读取 `versions/0.9.13/RedWolf.app` 内经过签名检查的资源包。新工作区如无发行包，可先运行 `python3 tools/check_world.py` 导入当前源码，然后给 `prepare` 和 `reference`、`compare` 都加上 `--source`。开发中的场景可能不同于发行包。
4. 工具从 `ReservoirNatural.uproject` 的 `EngineAssociation` 读取引擎版本，并在标准目录中查找。自定义安装可以设置 `UE_ROOT` 指向含有 Engine 的 UE_5.9 目录，设置 `DEVELOPER_DIR` 指向相应 Xcode.app/Contents/Developer。看到下载中的提示时，等安装器完成后重新运行 `doctor`。升级前已经准备好的场景数据可直接运行 `verify`，工程版本变化会让旧的打包结果失效。

以下命令都在后台运行。第一次用 `prepare` 生成输入。只有修改源模型、导出器、测绘数据或 Godot 资源后才需要再执行它。

```sh
python3 -m pip install Pillow
python3 unreal-natural/Tools/reservoir.py doctor
python3 unreal-natural/Tools/reservoir.py prepare
python3 unreal-natural/Tools/reservoir.py verify
python3 unreal-natural/Tools/reservoir.py review
python3 unreal-natural/Tools/reservoir.py film
python3 unreal-natural/Tools/reservoir.py profile
```

`review` 根据源码和资产摘要复用合适的签名包，找不到时自动构建。只打包可用 `build`。执行 `python3 unreal-natural/Tools/reservoir.py play` **会打开游戏窗口**，且只启动与当前工程匹配的版本。每次复核通过并核验签名后，`unreal-natural/Saved/ReservoirNatural.app` 会指向最近通过复核的包，双击即可试玩。UE 使用空白入口地图，在游戏开始时由 ReservoirGameMode 装配。首次使用编辑器前请先构建。

## 光照、水体和地表

- 日照按测区纬度、场景方位和春秋分的当地太阳时计算，太阳光通过大气与体积云进入场景。天空光实时采集。三个时段共用同一套日照和相机测光模型，风速和气溶胶浓度随天气变化。镜头按画面亮度在 7.5 到 16.5 EV100 间自动适应。设备支持时，[Lumen](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine) 默认用硬件光追计算全局照明与反射的命中光照。间接光仍依赖缓存，直射阴影使用虚拟阴影贴图。按 H 可切换软件路径。界面帧率是实测值。
- 风源同时驱动树枝、草木和水面。两组方向波谱以 FFT 演化重力波和毛细波，按有效风程和水深调整。岸边的波动网格接收落水与闸口冲击。位移、表面斜率、细波方差和湿岸来自运行时状态。[Single Layer Water](https://dev.epicgames.com/documentation/en-us/unreal-engine/single-layer-water-shading-model-in-unreal-engine) 处理水体吸收、散射、折射和反射。水面没有预绘倒影、固定水纹或平面反射摄像机。
- 闸口按几何尺寸与入流生成水片，计算飞行轨迹、掺气和入水动量。飞溅体积中的一部分进入随风移动、重力沉降的雾滴体积场，用入射光计算散射。木材与混凝土交给 Chaos 刚体，按浸没体积和局部相对速度施加浮力与阻力。爆炸烟团由热粒子驱动体积密度，热辐射对环境的照明用随温度变化的局部光源近似。
- 保留扫描材料的基色、粗糙度和微表面法线。近处地形从扫描斜率重建起伏，落轮探测读取实际碰撞面。混凝土施工缝、树枝和针叶是网格。建筑油漆按非金属处理，基色与数据贴图分别按 sRGB 和线性通道读取。导入时检查 Nanite 简化网格的切线、法线和副法线，统计记录在生成日志内。
- 这是实时近似。风浪谱、浅水波动、泄流和热气体没有求解完整的三维流体方程。Lumen 会复用屏幕和历史信息，不能等同于离线路径追踪。风速、流量与烟团的参数用于模拟，没有现场测量校准。

## 山谷数据与复现

游玩区保留原水库。正方形边界以外逐渐过渡到美国华盛顿州 Cascade 山区 Gorge Lake 周边的测绘地形，最远半径 7.9 千米。游戏建筑、湖岸与电厂均为虚构。太阳时采用春秋分近似，太阳方向参照 [NOAA 太阳位置公式](https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF#page=1)。原始高程采用 [USGS 3DEP](https://www.usgs.gov/3d-elevation-program/about-3dep-products-services) 的[局部 1 米高程模型](https://www.sciencebase.gov/catalog/item/5ead01b782cefae35a2527ef)，覆盖不足的地方用 1/3 角秒区域数据补齐。现成的 `Survey/Range.bin` 已随工程提供，常规构建无需联网或安装 GIS 工具。

只在需要从源数据复现地形时下载 [局部高程](https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/WA_Western_North_2016/TIFF/USGS_one_meter_x63y540_WA_Western_North_2016.tif) 和 [区域高程](https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n49w122/USGS_13_n49w122.tif)。使用 Python 3.14、numpy 2.5.5 和 rasterio 1.5.2，在仓库根目录执行以下命令。工具检查两份输入的 SHA-256，若上游更新了数据则拒绝混用。默认输出写入 `Survey/Range.bin`，可用 `-o` 指定另一路径核对摘要。

```sh
python3 unreal-natural/Tools/import_range.py USGS_one_meter_x63y540_WA_Western_North_2016.tif USGS_13_n49w122.tif
```

## 离屏复核

输出在 `unreal-natural/Saved/Studies/<本次时间>/`。游戏用 Metal 离屏渲染，关闭声音，不移动鼠标。检查进程和子进程是否有可见窗口或取得前台焦点，失败时停止，不会切换到前台。

- `review` 先从玩家视口读取 28 张 PNG。检查转镜亮度、真实水面与光照通道、三组太阳方向、漂浮与下沉、湿岸、泄流和武器效果。详见 `shots/run.log` 和 `visuals.json`。随后独立运行未开启 GPU 分析的 600 帧计时，记录在 `play/frames.csv` 和 `results.json`。山脊和近岸各测静止、转动两个状态，每种 150 帧。输出 1600 × 900，内部比例 75%，关闭限帧、垂直同步和 HUD。典型帧率用 1000 除以中位帧时（毫秒）得到。
- `profile` 用签名包的真实开场，在 1600 × 900 和 1920 × 1080 两档窗口各采集 5 帧 Metal 计时及一张带界面的原始截图，结果写入本次目录的 `profile.json`。采样包含 GPU 诊断开销。日常游玩速度请看 `review` 的独立计时。
- `film` 仅使用已构建的当前包。五个机位各预热 45 帧，再各录 120 帧。固定步长 1/30 秒，无声，无后期调色。导出 `ReservoirNatural.mp4` 后检查分辨率、帧数和流信息，成功后清除录制的原始帧。视频播放帧率不能用来评估实时性能。帧文件会先写入应用容器的 `Data/Library/ReservoirCaptures`，再移至复核目录，避免被当作临时文件提前清理。保留 `film.json` 和 `frames/run.log` 供核对。
- `reference` 只运行 Godot 基准。`compare` 依次测量 Godot、UE 屏幕空间和 UE 软件 Lumen。对照模式使用原游戏的相机与参考天气，内部比例 100%。这几组负载和试玩不同，应分开看。它们不启动同级 UE 旧版。

## 资源、检查与重试

- `Tools/export_reservoir.gd` 通过现有 QA 入口加载签名包，使用独立 Metal 渲染层读取生成后的真实网格与实例。导出器拒绝空渲染设备和带有实际存档目录的会话。
- `SourceArt/` 是构建输入，`Content/ReservoirData/` 是运行数据。两处由 `prepare` 统一生成。完整贴图来自相邻的 `godot/assets/`。准备阶段记录源文件摘要，检查地形三角形方向、树木位置、骨骼权重和碰撞后再替换旧数据。改了导出代码、纹理或资源包时重新执行 `prepare`。
- `Content/Reservoir/` 只放由命令行生成的原生资产。自制内容要放在其他目录。构建日志和归档位于 `Saved/Builds/`。导入或打包失败时，已存在的原生资产会恢复，失败的产物单独留在本次构建记录中。先修复日志所指问题再重跑该命令。
- `python3 unreal-natural/Tests/test_pipeline.py -v` 在 `prepare`、`reference` 和 `review` 完成后可检查中断恢复、画面尺寸与计时数据。独立的 `python3 unreal-natural/Tests/shaders.py --compiler /path/to/glslang --spirv-cross /path/to/spirv-cross` 检查 HLSL 及 Metal 代码。省略 `--spirv-cross` 时只检查 HLSL。需要支持 HLSL 的 glslang。这些检查不代替 UE 构建与实机运行。

原始模型和贴图沿用仓库现有的[素材说明](../docs/制作与验证.md)。如需分发，请同时核对每项素材的授权和 UE 的发行要求。
