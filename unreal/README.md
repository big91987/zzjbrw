# 红狼 · 水库试驾

这是独立的 UE 5.9 C++ 工程。用同一台 Mac、同一组水库镜头，判断是否值得继续迁移。现有的 Godot 0.9.13 应用和旅程存档仍由原游戏管理。

## 覆盖范围

试驾区在水库南岸。出生点位于林间高地，向北能看见断桥、电厂、泄洪口和远山。开局驾驶轻型战车，停稳后可下车，步行、跑步或靠近车体重新上车。水库以外的建筑用于远景。南岸以外的整张地图、战斗、任务、室内、摩托车、音频和存档没有迁入这个试验工程。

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
| 重置、隐藏提示、退出试驾 | R、F1、Esc |

## 在 Apple Silicon 上运行

在仓库根目录执行以下命令。需要 Python 3.10 或更新版本和 Mac 编译工具。项目工具只为子进程选取开发目录，不改变系统的 xcode-select。

1. 从 [Epic Games Launcher](https://www.unrealengine.com/download) 安装 **Unreal Engine 5.9**。首次下载需要本人登录、确认许可。选择 Mac 需要的组件即可。[Epic 安装说明](https://dev.epicgames.com/documentation/en-us/unreal-engine/install-unreal-engine?application_version=5.9)
2. 安装完整的 Xcode，首次启动并按提示完成许可和组件安装，包括 Metal Toolchain。[Epic 的 Mac 开发要求](https://dev.epicgames.com/documentation/en-us/unreal-engine/macos-development-requirements-for-unreal-engine?application_version=5.9)推荐 [Xcode 26.1.1](https://developer.apple.com/download/all/?q=Xcode%2026.1.1)，注明 26.4 不兼容。也可以试用 [Mac App Store 版](https://apps.apple.com/app/xcode/id497799835)。`doctor` 会检查首次启动、Metal 编译与链接，实际支持情况还需通过 UE 编译和打包验证。[Apple 组件安装](https://developer.apple.com/documentation/xcode/downloading-and-installing-additional-xcode-components)
3. 如果仓库内还没有专用的 Godot 4.7.2，先执行 `python3 tools/macos.py`。默认读取 `versions/0.9.13/RedWolf.app` 内经过签名检查的资源包。新工作区如无发行包，可先运行 `python3 tools/check_world.py` 导入当前源码，然后给 `prepare` 和 `reference`、`compare` 都加上 `--source`。开发中的场景可能不同于发行包。
4. 工具从 `Reservoir.uproject` 的 `EngineAssociation` 读取引擎版本，并在标准目录中查找。自定义安装可以设置 `UE_ROOT` 指向含有 Engine 的 UE_5.9 目录，设置 `DEVELOPER_DIR` 指向相应 Xcode.app/Contents/Developer。看到下载中的提示时，等安装器完成后重新运行 `doctor`。升级前已经准备好的场景数据可直接运行 `verify`，工程版本变化会让旧的打包结果失效。

```sh
python3 unreal/Tools/reservoir.py doctor
python3 unreal/Tools/reservoir.py prepare
python3 unreal/Tools/reservoir.py verify
python3 unreal/Tools/reservoir.py compare
```

已准备过数据并通过 `verify` 的工作区可从 `compare` 继续。它会编译缺失或过期的版本，用 ReservoirBake 生成 UE 资产，运行 Mac Development 打包，然后依次在后台运行原版、屏幕空间和软件 Lumen 三组测试。仅需构建可执行 `python3 unreal/Tools/reservoir.py build`。构建完成后，以下命令才会打开游戏窗口。

```sh
python3 unreal/Tools/reservoir.py play
```

`Reservoir.uproject` 使用空白入口地图。运行时由 ReservoirGameMode 装配实景。首次直接打开编辑器不会自动导入原始网格，请先走上面的构建入口。编辑器中按 Play 才会显示完整试驾区。

## 画质与计时

默认渲染使用软件 Lumen、单层水体、级联阴影、天空全景、体积雾和 TSR。另一个测试档使用屏幕空间全局光照与反射。这个对照不启用硬件光追、Nanite 或虚拟阴影贴图。红狼身体使用逐顶点骨骼蒙皮，眼皮有独立变形，硬质装备分件绑定。原版着色器按 UE 的光照方式重写，不能假定成片相同。

- 两个机位为开场山脊和近岸，输出 1600 × 900，内部比例 100%，关闭测试垂直同步。读取原版相机姿态和垂直视角，并按宽高比转换为 UE 水平视角。转镜使用同一条正弦曲线。
- 每个机位预热 90 帧，静止和转镜各记录 150 帧，中间单独截图并留出 24 帧。每档 600 帧。记录连续帧的实际时间间隔，报告中位数和 P95。用 1000 除以中位帧时间得到的帧率仅描述典型帧。数据包含 CPU、渲染排队等影响，无法单独代表 GPU 时间。
- 固定场景仍有动态水波和草木。原版载入完整游戏，UE 只载入试驾区。两边的绘制范围、渲染管线、动画和游戏逻辑负担有差异，帧率差值不能外推到完整游戏。
- UE 计时后还会拍摄下车人像，并检查重新上车、巡航。测量模式不注入桌面输入。可见窗口、抢焦点、缺帧、相机不符、缺图、材质编译回退或错误都会使流程失败。出现问题时不会自动改用前台。
- 结果位于 `unreal/Saved/Studies/<本次时间>/`。原始 Godot 数据在 `reference.log`，截图在 `shots/reference/`。UE 各档在 `screen/` 与 `lumen/`。仅当三组完整时，`results.json` 才会列出帧时间变化百分比，负值表示更快。单独复测原版可执行 `python3 unreal/Tools/reservoir.py reference`。

## 资源、检查与重试

- `Tools/export_reservoir.gd` 通过现有 QA 入口加载签名包，使用独立 Metal 渲染层读取生成后的真实网格与实例。导出器拒绝空渲染设备和带有实际存档目录的会话。
- `SourceArt/` 是构建输入，`Content/ReservoirData/` 是运行数据。两处由 `prepare` 统一生成。完整贴图来自相邻的 `godot/assets/`。准备阶段记录源文件摘要，检查地形三角形方向、树木位置、骨骼权重和碰撞后再替换旧数据。改了导出代码、纹理或资源包时重新执行 `prepare`。
- `Content/Reservoir/` 只放由命令行生成的原生资产。自制内容要放在其他目录。构建日志和归档位于 `Saved/Builds/`。导入或打包失败时，已存在的原生资产会恢复，失败的产物单独留在本次构建记录中。先修复日志所指问题再重跑该命令。
- `python3 unreal/Tests/test_pipeline.py -v` 在 `prepare` 与 `reference` 完成后可检查中断恢复、画面尺寸与计时数据。独立的 `python3 unreal/Tests/shaders.py --compiler /path/to/glslang --spirv-cross /path/to/spirv-cross` 检查 HLSL 及 Metal 代码。省略 `--spirv-cross` 时只检查 HLSL。需要支持 HLSL 的 glslang。这些检查不代替 UE 构建与实机运行。
- `Saved/AssetChecks/` 若存在，仅包含本次开发期间的离屏资产检查和日志。图片用简化光照核对网格、摆位、贴图及人像，无 UE 水体反射、Lumen、阴影和后期，不能据此判断 UE 画质。正式对照只看 `Saved/Studies/` 中完成相机核验的记录。

原始模型和贴图沿用仓库现有的[素材说明](../docs/制作与验证.md)。如需分发，请同时核对每项素材的授权和 UE 的发行要求。
