# 红狼的角色制作

## 从设定到实机

本次以提供的半身彩稿和两张像素图定角色。斜刘海压在金属护额上，颊侧各有三条窄纹，领子从下颌后方向外翻，红黑镜片垂在胸前。护绳放在角色左肩，护腕和枪套在右侧。原稿没有完整下装，靴子、膝甲和开衩后摆按骑车、攀梯和入座所需的活动范围补全。

用内置 OpenAI 图像工具做了两份造型参考，分别是[全身三视图](turnaround.png)和[头部转面](head.png)。[生成提示词](prompts.md)记下输入顺序和两次原始指令。全身图正面画出两道腰带，背面只有一道。实装统一成一条腰带加双弹袋。头部图的护额和脸纹也有出入，最终以彩稿和三个角度的实机投影校正。两张设定图保存在文档目录，游戏运行不读取它们。

0.9.13 的护额由一块浅色前板和两块深色侧板组成。额发从侧分处向外展开，给眉心的红纹留出空隙。颊纹沿脸部曲面绕到下颌，每侧三条。档案镜头围绕待机动作中头部的平均位置转动，避免角色每次呼吸都带动取景框。徒步和载具仍用各自的游戏相机。

1. 在 [hunter_face.py](../../../tools/hunter_face.py) 里用头骨局部坐标建立颅骨、鼻梁、耳廓、眼白和上下眼睑。嘴部在脸的网格上分出两圈唇缘，向内延伸到齿弓和舌面。微笑牵动嘴角和脸颊，换气带动下唇和下颌。闭眼时由眼睑挡住虹膜。
2. [hunter.py](../../../tools/hunter.py) 生成有截面的发束、内外双层立领、襟片、开衩衣摆和骑行靴。[build_field_kit.py](../../../tools/build_field_kit.py) 在 Blender 中生成护额、护目镜、肩绳、膝甲等随骨骼运动的装备。手掌抓握、袖口和鞋底复用已有动画的绑定坐标。
   翻领沿布料折线向外展开，里衬沿折面保持厚度。护目镜带从领口内侧绕过，镜片用[弧面玻璃着色器](../../../godot/shaders/goggles.gdshader)表现不同角度的反光。
3. [build_residents.py](../../../tools/build_residents.py) 导出带骨架和形态键的 [driver.gltf](../../../godot/assets/people/residents/driver.gltf)。[hunter.gdshader](../../../godot/shaders/hunter.gdshader) 在眼白曲面上控制虹膜和高光，在皮肤局部坐标绘制颊纹。发束和布料沿用场景里的雨水和水面参数。通用 glTF 查看器缺少这些着色器与独立挂件，最终效果请在 Godot 中检查。
4. [driver_pose.gd](../../../godot/scripts/driver_pose.gd) 控制视线、眨眼、表情和运动恢复。下颌靠近翻领时，颈部和头部会一起让开，枪口和相机沿用原来的方向。眼睑收紧与眨眼互相约束，瞄准时停止待机扫视，停止冲刺后下颌随呼吸逐步收回。[hunter_view.gd](../../../godot/scripts/hunter_view.gd) 让随车手册和离屏验收共用装备齐全的人物。

## 让光跟随头部

[头部姿势脚本](../../../godot/scripts/driver_pose.gd)在 [Skeleton3D 算完最终姿势](https://docs.godotengine.org/en/stable/classes/class_skeleton3d.html#class-skeleton3d-signal-skeleton-updated)后，把头部相对于绑定姿势的横轴与朝向传给着色器。眼眶与面颊共用一套明暗分界。移动虹膜时，眼眶的阴影留在原处。发束沿根部至发尖的方向计算反光，转身时亮点沿着各自的弧度移动。

外套在裁出肘部褶皱前细分一次。缝边共用位置与骨骼权重，纹理坐标保持独立。领片、胸带和外套一起烘焙接触阴影。右臂的皮带和护腕会收紧底下的袖子。改动挂件时，记得用同一套尺寸调整 [workwear.py](../../../tools/workwear.py) 和 [build_field_kit.py](../../../tools/build_field_kit.py)。

## 动作验收

从根目录按[制作与验证](../../制作与验证.md)准备 Godot 4.7.2 和美术依赖。普通游玩直接使用预制模型。重建时先保留当前成品，再按以下顺序运行。首次取得 MakeHuman 素材时给第一条命令加上 `--fetch`。

```sh
.venv-art/bin/python tools/build_residents.py --cache "$HOME/.cache/red-wolf" driver
.venv-art/bin/python tools/build_field_kit.py
python3 tools/check_world.py --verify-background --turnaround
python3 tools/check_world.py --verify-background --photos portrait ranger contact
python3 tools/check_world.py --verify-background --run guide studio
```

在 Apple Silicon 的 Mac 上，`--turnaround` 把正、左、背、右四个独立 PNG、正侧背拼图、头部转面、固定角度半身图、表情图和灯光图输出到本次日志目录的 `shots/turnaround`。其中 `head.png` 用同样的神态和光线依次拍正面、斜侧、侧面和背面。检查发梢有无裁切、眉眼间距、鼻唇侧面和下颌转折时，可以直接与上一版同机位对照。表情图上排依次为冷峻、自然、浅笑，下排为闭眼、跑动换气、瞄准。近看时注意上睑能遮住虹膜，鼻尖受侧光时保留明暗过渡，唇缘在闭口时相接，衣领转到侧面看不到穿空。骑行靴还要在斜坡、梯档和照相馆脚踏板上验收。

灯光图 `lighting.png` 固定头部和机位，主光依次从八个方向照过来。另取一组侧光，让身体在头部朝向不变的情况下转动。鼻梁、脸颊和眼眶区域的平均亮度变化不得超过 1/255。动作检查还会从臂带和护腕内侧的布料顶点径向向外检测，确认皮带能盖住布料，布料跟随同一根骨骼。

直接游玩时按 **F1 → 2 → 回车**。鼠标左键拖动可看正侧背和俯仰，滚轮或捏合缩放，空格切近景和全身，W / S 选神态。Esc 回到指南。灰港旧照相馆也可以选神态，确认冲印后才会更换橱窗里的照片。

## 查证过的制作方法

[米哈游的 GDC 分享](https://www.gdcvault.com/play/1027539/-Genshin-Impact-Crafting-an)及[演讲整理](https://www.gameres.com/887343.html)介绍了从角色三视图到 3D 模型和动作的过程。[Cygames 的访谈](https://magazine.cygames.co.jp/ja/archives/1294729290)和[《赛马娘》制作讲座报道](https://game.watch.impress.co.jp/docs/kikaku/1366154.html)讨论了眉、眼、口组合表演。红狼使用自己实现的网格和表情权重，具体数值依据本项目的镜头调试。

工具可以按工序选用。[Seedance](https://seed.bytedance.com/zh/blog/official-launch-of-seedance-2-0)可用来预演动作和镜头，[Seedream](https://docs.volcengine.com/docs/ark/seedream-5-5?lang=zh)支持多参考图生图。[混元 3D](https://cloud.tencent.com/document/product/1804/123447)和 [Meshy](https://docs.meshy.ai/en/api/multi-image-to-3d)支持用同一物体的不同视角分别输入生成模型。这些服务本次均未调用。本项目已有可用骨架、握枪姿势和步态，直接修改可重建的网格能保留这些约束。引擎端可查 [Godot 的 glTF 导入说明](https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html)和 [MeshInstance3D 形态键接口](https://docs.godotengine.org/en/stable/classes/class_meshinstance3d.html)。
