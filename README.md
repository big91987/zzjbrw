# 红狼历险记（Red Wolf）

![红狼战车停在绿洲水库西岸，远处是北岸电厂](godot/assets/start/overlook.png)

> 重装机兵题材开放世界 3D 动作驾驶项目归档。仓库同时保留 **Godot 4.7.2 主工程（0.9.13）**、**Unreal Engine 5.9 水库画质/物理验证工程**、**资产构建与自动化验证脚本**，以及早期 **Web 2D / 3D 原型**。

---

## 仓库目录结构

| 目录 / 文件 | 说明 |
| --- | --- |
| [`godot/`](godot/) | **主游戏工程（Godot 4.7.2 · Forward+ · 0.9.13）**：完整开放世界（绿洲水库、拉多镇、波布、旧城、红沙光热电站、西岬渡口等）、战车/摩托/徒步切换、战斗、任务、照相馆、读档与自动化测试。详见 [游玩指南](godot/README.md)。 |
| [`unreal-natural/`](unreal-natural/) | **UE 5.9 水库自然版（C++）**：基于 USGS 实测山谷地形，集成软件/硬件 Lumen、Single Layer Water、FFT 风浪谱、Chaos 物理破坏与车载武器实景验证。详见 [自然版说明](unreal-natural/README.md)。 |
| [`unreal/`](unreal/) | **UE 5.9 水库基础对照版（C++）**：与 Godot 0.9.13 保持同机位、同路线的画质与帧率对照工程。详见 [基础版说明](unreal/README.md)。 |
| [`tools/`](tools/) | Python 构建、打包、模型/音频生成与离屏自动化验收脚本（`macos.py`、`check_world.py`、`archive.py`、`album.py` 等）。 |
| [`docs/`](docs/) | 制作与验证文档、红狼角色设定与印刷图集说明，以及 [`docs/media/`](docs/media/) 下的实机截图与演示视频。 |
| [`src/`](src/) · [`v3d/`](v3d/) · [`v4d/`](v4d/) | 早期 HTML5 / WebGL 原型与静态打包脚本（根目录 `build.sh`、`index.html`、`红狼历险记.html` 对应早期网页版）。 |

> 注：本地引擎运行时（`.runtime/`）、各版本独立 Mac 应用与压缩包归档（`versions/`）、Godot 导入缓存（`godot/.godot/`）及 UE 编译/烘培中间产物均已列入 `.gitignore`，不随代码仓库提交，可按下方说明从源码完整复现。

---

## 关键实机截图

### Godot 4.7.2 主工程（0.9.13）

| 绿洲水库与拉多镇实机 | 角色神态与驾驶档案 |
| :---: | :---: |
| ![绿洲水库远眺](godot/assets/start/overlook.png)<br>绿洲水库西岸与北岸电厂 | ![拉多镇街区与邮运摩托](docs/media/godot/ready_to_ride.png)<br>拉多镇街区徒步与邮运摩托 |
| ![驾驶操作手册与战车](docs/media/godot/driving_manual.png)<br>战车驾驶视角与操作指南 | ![红狼神态六连](docs/media/godot/hunter_expressions.png)<br>0.9.13 重制面部与神态表情 |
| ![红狼浅笑近景](docs/media/godot/hunter_smile.png)<br>档案头肩近景（浅笑神态） | ![旧城实景明信片](godot/assets/guide/dispatch/oldcity.jpg)<br>灰港旧城实景（更多地区明信片见 [`godot/assets/guide/dispatch/`](godot/assets/guide/dispatch/)） |

### Unreal Engine 5.9 水库自然版（`unreal-natural/`）

| 实机场景与水体光照 | 武器特效与角色实景 |
| :---: | :---: |
| ![UE 5.9 山脊战车开场](docs/media/unreal-natural/ridge.png)<br>南岸山脊战车开场视角 | ![UE 5.9 水库黄昏倒影](docs/media/unreal-natural/water_sunset.png)<br>水库黄昏倒影与电厂远景（Lumen + Single Layer Water） |
| ![UE 5.9 晴朗午后水体](docs/media/unreal-natural/water_noon.png)<br>晴朗午后近岸水体折射与岸线 | ![UE 5.9 湖畔晨雾](docs/media/unreal-natural/mist.png)<br>湖畔晨雾与大气散射 |
| ![UE 5.9 主炮轰击](docs/media/unreal-natural/cannon_explosion.png)<br>主炮轰击、火光与 Chaos 破坏 | ![UE 5.9 红狼近景](docs/media/unreal-natural/hunter.png)<br>UE 5.9 实机红狼与战车近景 |

### Unreal Engine 5.9 水库基础版（`unreal/`）

| 水库雪山光照与水体 | 车载武器与战斗特效 |
| :---: | :---: |
| ![UE 5.9 基础版黄昏倒影](docs/media/unreal/water_sunset.png)<br>水库黄昏倒影与远景雪山电厂 | ![UE 5.9 基础版晴朗午后](docs/media/unreal/water_noon.png)<br>晴朗午后水库与岸线视角 |
| ![UE 5.9 基础版导弹齐射](docs/media/unreal/missile_salvo.png)<br>多联装导弹齐射与烟迹 | ![UE 5.9 基础版激光雷电](docs/media/unreal/laser_thunder.png)<br>战车激光与雷电武器实机特效 |
| ![UE 5.9 基础版主炮爆炸](docs/media/unreal/cannon_explosion.png)<br>主炮命中爆炸与火光 | ![UE 5.9 基础版山脊堡垒资产](docs/media/unreal/ridge_assets.png)<br>南岸山脊掩体与林地材质细节 |

---

## 实机演示视频

所有关键演示视频已归档在 [`docs/media/`](docs/media/)（点击即可在 GitHub 查看或下载原视频）：

- **Godot 0.9.13 实机录屏（6 分钟 · 1600×900 · 89 MB）**：[`docs/media/godot/gameplay_demo.mp4`](docs/media/godot/gameplay_demo.mp4)
- **Godot 0.9.13 徒步环视与瞄准实测（23 MB）**：[`docs/media/godot/gameplay_walk_aim.mp4`](docs/media/godot/gameplay_walk_aim.mp4)
- **Godot 0.9.13 红狼神态近景演示（11 MB）**：[`docs/media/godot/hunter_closeup.mp4`](docs/media/godot/hunter_closeup.mp4)
- **Godot 0.9.13 档案手账角色旋转（8.7 MB）**：[`docs/media/godot/manual_turntable.mp4`](docs/media/godot/manual_turntable.mp4)
- **UE 5.9 水库自然版实机短片（33 MB）**：[`docs/media/unreal-natural/reservoir_natural_demo.mp4`](docs/media/unreal-natural/reservoir_natural_demo.mp4)

---

## 0.9.13 版本亮点与上手操作

0.9.13 重做了红狼的眼眶、上下眼皮、鼻梁、下颌和发束，护额下能看见完整的眉心红纹。档案近景拉近到头肩，浅笑时眉梢、下眼睑和嘴角会一起动。进游戏依次按 **F1 → 2 → 回车**，或在「徒步」页点击人物近照；按住鼠标左键拖动、滚轮拉近拉远，**空格** 切换近景和全身，**W / S** 在冷峻、自然、浅笑之间切换，按 **Esc** 回到指南，**F1** 返回游戏。

想看动作中的表情，下车后空手站定，转动镜头到人物正面，滚轮向上再按住右键拉近观察。冲刺后停下，红狼会逐渐平复呼吸。去灰港旧城的照相馆，走到圆凳旁按 **E**，用 **A / D** 转身、**W / S** 选神态，按回车拍照，确认冲印后才会换掉旧照片。

### 第一次开车

拿到 Mac 试玩包后，解压并打开 **RedWolf.app**（应用包含游戏和素材，使用本地签名）。

- **驾驶**：移动鼠标看向想去的方向，按住 **W** 自动转向画面前方并巡航（战车约 24 km/h，摩托约 32 km/h）；按住 **Shift** 加速，松开 Shift 回到巡航；**S** 沿车身倒车，**A / D** 手动转向，**空格** 刹停。按住 **Alt / Z** 移动鼠标独立环顾。
- **开火与视角**：默认移动鼠标直接转镜，按住右键瞄准，左键或 **J** 开火；按 **Esc** 释放鼠标（如需旧版按住拖动视角，在 **Esc → 操作与画面 → 鼠标视角** 中切换）。
- **探索与徒步**：按 **N** 查看地图，向南开到拉多镇刹停后按 **F** 下车。下车默认空手，**W** 走路、**Shift** 跑步、右键拉近观察；按 **Z / G** 拔枪，左键或 **J** 射击。靠近设施按 **E** 交互。
- **存档与帮助**：**F1** 查看当前操作，**Esc** 调整画质/视野/灵敏度，**F5** 手动记录，**F9** 查看记录。Mac 触控板支持双指滚动和捏合。完整键鼠、触控板与手柄说明见 [游玩指南](godot/README.md)。

---

## 从源码构建与运行

### 1. Godot 4.7.2 主工程（macOS Apple Silicon）

在仓库根目录执行以下命令（首次运行会下载并校验项目专用的 Godot 4.7.2，首次导入素材耗时较长）：

```sh
python3 tools/macos.py
python3 tools/check_world.py
.runtime/4.7.2/Godot.app/Contents/MacOS/Godot --path godot
```

构建独立 Mac 应用（`RedWolf.app`）：

```sh
python3 tools/macos.py --export "$PWD/versions/local-build/RedWolf.app"
```

### 2. Unreal Engine 5.9 水库自然版（`unreal-natural/`，macOS Apple Silicon）

需要本机已安装 **Unreal Engine 5.9**、完整 **Xcode** 与 **Metal Toolchain**（无发行包时给 `prepare` 加 `--source` 从当前 Godot 源码导入）：

```sh
python3 -m pip install Pillow
python3 unreal-natural/Tools/reservoir.py doctor
python3 unreal-natural/Tools/reservoir.py prepare --source
python3 unreal-natural/Tools/reservoir.py build
python3 unreal-natural/Tools/reservoir.py play
```

### 3. Unreal Engine 5.9 水库基础版（`unreal/`，macOS Apple Silicon）

```sh
python3 unreal/Tools/reservoir.py doctor
python3 unreal/Tools/reservoir.py prepare --source
python3 unreal/Tools/reservoir.py build
python3 unreal/Tools/reservoir.py play
```

---

## 延伸文档

- [红狼角色制作](docs/art/hunter/README.md)：设定图、模型、表情和动作制作方法
- [制作与验证](docs/制作与验证.md)：离屏截图、自动化测试路线、独立包导出与素材说明
- [印刷图集](docs/印刷图集.md)：店铺包装、海报和织物制作方式
- [UE 5.9 水库自然版说明](unreal-natural/README.md) · [UE 5.9 水库基础对照版说明](unreal/README.md)
