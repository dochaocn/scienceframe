# ScienceFrame (SF) — 给制作 Agent 的入口
本仓库是独立的真实三维科学可视化制作工程，与 LessonFrame（LF）分开。**使用者可直接给题目，Agent 必须阅读本文件和 docs/PRODUCTION_STANDARD.md，再设计具体教学与三维场景。**

## 选择学科
先执行 python -m scienceframe domains 或查看 scienceframe/domains/__init__.py，按题目主动选学科，阅读对应 skills/<domain>/SKILL.md、学科组件及示例。物理是兼容默认；新课题用 --domain 显式选择。学科数值、建模及专项验收必须同源；公共建模、渲染和合成保持一套。没有对应学科或模型时，诚实补充和验证，不虚构自动能力。

## 必须执行
1. 核实题目、受众、科学定律与适用条件。以可靠教材、论文或权威资料支撑非显然事实，记录来源。不能为了通俗而牺牲正确性。
2. 先写完整讲解和分镜。每个镜头明确要回答的“为什么”、视觉证据、物理量/方向、前提；不要只陈述结论，不把公式当作机制。
3. 使用 `python -m scienceframe new episodes/<slug> --domain <domain> --title "题目"` 建独立工程。写 `project.json`（旁白、章节、标注）和 `scene.py`（原生 Blender bpy 自动建模、材质、相机、动画、物理/几何专项测试）。参考 examples，不直接把旧成片裁切或用PPT替代。
4. 默认原生9:16，1080×1920，24fps，engine: "hybrid"（Blender 原生建模/求值 → ModernGL 4×MSAA 正式渲染），柔和中性棚拍、物体自身明暗与金属反光、无投影；球体64×40、圆柱128段、圆角8段连续法线、轨迹管32边或更高；明确每一根箭头/标志含义。
5. 配音云健 zh-CN-YunjianNeural +5%，不逐句变速。动画按真实语音时长做，不因短视频牺牲讲解深度。分量读 fēn liàng；可使用单独 `tts_text` 校音，字幕保持准确文字。授权 LF periodic.mp3 背景音乐固定0.7，不自动降低，旁白+1dB。
6. `prepare` -> `validate` -> `preview`；人工检查各章节代表帧和安全区，包括意外穿模、视野裁切、遮挡、清晰度和时序。**不通过就修，不提前宣称通过。** 然后 `build --preview-reviewed`。
7. 输出 H.264 CRF8、tune grain，gradfun 抑制渐变色带；原生尺寸，不后期裁横屏。核对全部帧解码、关键帧、音轨、文字和物理数值。记录任何未验证项。
8. 交付 MP4 和3:4 1200×1600封面（完整题目、无顶标/页脚），保存工作源码、时间轴、旁白与复核记录。原始 LF/Mac/Git 仅按用户明确要求修改。

## 默认画面风格
参阅 docs/PRODUCTION_STANDARD.md、docs/SCENE_API.md 和 examples/blender-native-demo。**制作由 Agent 编写、执行 bpy 脚本完成，不要求用户手动打开 Blender、建模、布光或渲染。** 默认混合后端必须真实由 Blender 后台建立并求值模型；导出实际三角网格、角法线、材质分组、对象矩阵和相机矩阵，再由 ModernGL 渲染。不允许直接绕过 Blender 来冒充混合后端。复杂节点材质、透明折射、体积等不能由公共 GL 棚拍 shader 表达时显式采用 engine: "blender" 高画质模式（Cycles 64采样，可用时降噪；Eevee 可实测后选择）。engine: "moderngl" 仅兼容旧的直接参数化课题。公共材质、形状和渲染设施应优先复用 `scienceframe`，不要为每期新复制引擎。针对科普题目设计不同机位，避免频繁拉近拉远、过度透视。使用固定机位、合理切镜，动画过程清楚，给学生足够观察时间。

## 禁止
- 材质粗糙、面数不足、压缩色带；把二维插画冒充实际三维。
- 不明方向的箭头、带误导性的接触/穿模、过度符号化、不解释单位/模型局限。
- 缩短解说到只剩结论，声画不同步，随意更换音色或配乐。
- 未经授权下载音乐、提交其他私人素材、推送仓库、改动其他项目。
