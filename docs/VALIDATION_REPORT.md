# ScienceFrame v0.4.0 多学科扩展验收
2026-12-30。物理保留既有组件和示例；数学、化学、工程、天文依次独立开发、验收、提交。五个学科共用原生 bpy → ModernGL hybrid；保留 Blender 原生和旧直接 GL 模式。

| 学科 | 真实运行的示例 | 分辨率/帧数 | 构建用时 |
|---|---|---|---|
| 数学 | examples/mathematics/cylinder-section | 1080×1920 / 342帧，14.25秒 | 27.10s |
| 化学 | examples/chemistry/methane-conservation | 1080×1920 / 366帧，15.25秒 | 32.05s |
| 工程 | examples/engineering/spur-gear-ratio | 1080×1920 / 354帧，14.75秒 | 55.18s |
| 天文 | examples/astronomy/kepler-areas | 1080×1920 / 366帧，15.25秒 | 34.55s |

- Mac Blender 5.3.1、Apple M1 Pro、ModernGL 5.13 / OpenGL 4.1、4×MSAA、FFmpeg。每个新增独立示例 prepare --silent、专项 validate、实际预览、build --no-bgm、H.264/AAC、24fps、全解码、7处成片关键帧与1200×1600封面检查通过。具体数值、模型条件与边界见各示例 REVIEW.md。
- 最终 SCIENCEFRAME_TEST_HYBRID=1 python -m unittest discover -s tests -v：31 项测试通过，包含四学科科学数值、五学科注册/技能路径/new CLI、既有几何/字幕/真实混合后端测试和原生备选。
- 四个示例是技术验证，不是发布用完整讲解；无声测试没有重生成或听审 TTS/BGM，也未验证其他复杂题目及不同电脑的表现。不把数值模型与实际实验/制造/星历混淆。任何新主题仍须独立实现科学与视觉专项验收。

---

# ScienceFrame v0.3.0 混合渲染升级验收记录
2026-12-30。用户选择 Blender 建模 + ModernGL 渲染作为新课题默认路线；Blender Cycles/Eevee 原生高画质与显式旧版 ModernGL 模式均保留。

## 本次实测（Mac Apple M1 Pro）
- Blender 5.3.1 / 内置 NumPy 2.3.4；外部 Python 3.12.13、ModernGL 5.13.0、OpenGL 4.1 Metal、4×MSAA、FFmpeg 8.0，doctor 通过三种模式。
- 真实 Blender 集成测试：原生 UV 球、曲线、倒角和渲染专用修改器、每面材质、逐角单位法线、世界变换、同一静态网格去重、动态顶点变形、隐藏对象和相机投影中心通过；不支持的透明材质明确失败。两帧 ModernGL 实际图像发生有效变化；同源原生 Eevee 240×320 单帧渲染成功。
- SCIENCEFRAME_TEST_HYBRID=1 python -m unittest discover -s tests -v：10 项测试通过（含上述真实集成案例及预期材质拒绝）。显式旧 ModernGL 用电容器旧接口实际生成240×320、4帧 H.264 短段。
- 独立复制的原生 bpy 洛伦兹力短示例：prepare --silent、validate（三项科学/间距）、preview（7帧实际带字幕）、build --no-bgm --preview-reviewed 均通过。最终完整 1080×1920、24fps、462帧、19.250秒，H.264/AAC48k双声道，5,334,774字节；全解码、7帧实际成片目检及1200×1600封面通过。正式构建耗时30.22秒（含 Blender 建模求值和导出、ModernGL 渲染、编码、合成和验收），不是此前单独 ModernGL 电容器对照的耗时。
- 本轮只更改渲染桥接和工程规范；配音、字幕、固定音乐配置0.7、输出规格、断点机制保持。测试产物与依赖不入 Git，未覆盖历史课片。

## 边界与未验证
- 混合渲染使用 Blender evaluated 几何、法线、对象/相机矩阵和常量 PBR 输入，使用 SF 公共 GL 棚拍 shader（并非复制 Blender 光照、色调和全部节点材质）。复杂节点/纹理、透明折射、体积及全景必须显式选择原生 Blender；未验证所有 Blender 修改器、实例、复杂场景及渲染专用程序化效果。
- 本轮在 macOS 实测；Linux 混合路径、高复杂度长片性能、新课题真实 TTS/BGM 尚未实测。该无声技术示例不是正式科普课或完整内容验收。

---

# ScienceFrame v0.2.0 Blender 升级验收记录
2026-12-30。本版新课题默认由 AI Agent 编写 bpy 脚本完成三维建模和 Cycles 渲染，不需要用户手动建模；旧 ModernGL 仍可显式选择。

## 本次实测
- Linux 环境 Blender 4.3.2、Blender 内置 NumPy 2.2.4；外部 Python 3.12.16、FFmpeg 和 Noto CJK 字体 doctor 通过。
- 原有参数化 Lorentz 示例的真实 Blender/Cycles 360×640 两帧均成功生成；Eevee 360×640 单帧成功，CPU 离屏驱动有 EGL 警告且耗时较长，不设为默认。
- 新原生 bpy 示例使用 Blender UV 球、倒角盒、曲线、圆柱、Principled 材质与程序化运动。低分辨率 180×320、24 fps、3 帧的无声技术测试通过 prepare、物理校验、预览、分段渲染、固定配乐混音、字幕叠加、1200×1600 封面、FFmpeg 全部帧解码及成片规格检查。该测试不等于正式课片或画质验收。
- 本机构建没有 OpenImageDenoise，已显式检测并禁用不支持的降噪；正式制作优先官方 Blender 完整版、可用 GPU 与更高采样，不能以低采样技术测试冒充高精度成片。
- 8项基础单元测试通过（含 Blender 默认后端与独立加载原生 bpy 示例检查）；Mac 15 个 Python 文件语法检查通过。
- 旧科学审核、TTS/ASS/SRT、0.7 固定背景音乐、CRF8 编码、断点与成品检查逻辑保留。没有重新生成或覆盖既有完整科普视频。

## 未验证
- Mac Apple Silicon 已实测 Blender 5.3.1 / NumPy 2.3.4 / OIDN 可用，通过同一原生 bpy worker 后台渲染180×320单帧（PNG）。Mac GPU / Eevee 和完整 TTS/FFmpeg 流程未验证；持续数分钟正式成片的性能和画质须按具体场景复查。
- 本轮无声烟测没有重新试听 TTS；新课题仍需真实配音、关键镜头审核、全片核查运动与碰撞。
- 兼容接口与原生 bpy 共存，不能自动把任意现有场景转成科学正确的 Blender 动画。

---

# ScienceFrame v0.1.0 验收记录
2026-12-30。此记录针对独立公共引擎与两套新 API 短示例，不是对任何未来新课题自动背书。

## 已实测
- Linux / Python 3.12.16 / NumPy 2.3.5 / Pillow 13.0.0 / ModernGL 5.13 / Mesa llvmpipe OpenGL 4.5（EGL），4×MSAA，FFmpeg libass/gradfun，Noto Sans CJK SC。
- 7个基础单元测试通过：网格、连续法线、轨迹长度进度、向量正交、距离、帧映射、字幕文字保留。新建课题后默认占位校验确实失败，阻止直接做正式片。
- 实际使用云健+5%生成两套旁白和时轴；先真实三维带字幕预览、自查后完整build，两例均成功。背景音乐确认为用户指定 periodic.mp3，0.7固定混音。
- 洛伦兹力短示例：1080×1920/24fps，534帧，22.250秒，H.264/AAC48k双声道，7,661,796字节，视频码率约2.582Mb/s，峰值−1.3dB；圆轨半径/速率、F·v、F·B、球与轨迹间隙的程序检查通过。
- 电容器短示例：1080×1920/24fps，499帧，20.792秒，H.264/AAC48k双声道，3,700,674字节，视频码率约1.250Mb/s，峰值−3.1dB；极板间隙及电场箭头空间检查通过，板间不绘制跨越的自由电子。
- 两例全片完整解码无错，各7处实际成片关键帧目检，2张1200×1600封面复查；源码与参考课程独立，成片不进入 Git。

## 未验证/边界
- macOS 原生离屏 OpenGL 未在云端环境验证；Mac需要本机 doctor 检查。不是 Blender 插件。
- 科学测试针对这两个短示例的有限理想条件，不是全波仿真或通用碰撞求解器。具体新课题必须自行实现几何/科学测试和人工完整播放复核。
- 本例完成合成与音量、字幕/画面检查；未进行人工逐字听审，TTS句内长字幕仍按字数比例安排，正式教学课需按标准检查读音和同步。
- 完整历史课取自既有代码，references 为摘录而非通过新API重新渲染的四分钟旧成片。
