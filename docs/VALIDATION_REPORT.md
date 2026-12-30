# ScienceFrame v0.4.1 验收记录
2026-12-30。五学科独立组织，公共三维制作能力共用；移除历史课片参考源码、重复演示、旧直接 GL 兼容入口与生成产物。可运行示例仅作 API 与科学校验的技术回归，不是新课片内容模板。

## 实机回归
Mac Apple M1 Pro，Blender 5.3.1，Python 3.12，ModernGL 5.13 / OpenGL 4.1 Metal，4×MSAA，FFmpeg。
- `SCIENCEFRAME_TEST_HYBRID=1 python -m unittest discover -s tests -v`：36 项通过，无跳过。含五学科注册、项目创建、科学计算、几何、字幕、原生 Blender 网格求值、材质分组、角法线、相机矩阵、动态变化、真实 ModernGL 与原生 Eevee 帧；明确拒绝不支持的材质和旧直接 GL 路线。
- 五学科六例重新运行 prepare --silent、专项 validate 和实际 preview。两例物理迁移后正式 build --no-bgm --preview-reviewed，通过自动规格、全解码、各 7 个实际关键帧抽样及 1200×1600 封面检查。

| 学科 | API 技术示例 | 1080×1920/24fps 帧数 | 构建用时 |
|---|---|---|---|
| 物理 | physics/lorentz-force | 462，19.25秒 | 29.32s（v0.4.1） |
| 物理 | physics/capacitor | 438，18.25秒 | 16.53s（v0.4.1） |
| 数学 | mathematics/cylinder-section | 342，14.25秒 | 27.10s（v0.4.0） |
| 化学 | chemistry/methane-conservation | 366，15.25秒 | 32.05s（v0.4.0） |
| 工程 | engineering/spur-gear-ratio | 354，14.75秒 | 55.18s（v0.4.0） |
| 天文 | astronomy/kepler-areas | 366，15.25秒 | 34.55s（v0.4.0） |

后四例 v0.4.0 已实际完成整片渲染及全解码，v0.4.1 重新运行预览与专项科学校验。各示例 REVIEW.md 记录适用条件、具体科学数值与间距。上述是独立无声技术测试，并非正式内容验收。

## 保留能力与边界
- 默认 hybrid：Blender 原生求值后的几何、逐角法线、材质与相机变换交给 ModernGL。常量 PBR 输入保留，GL 公共棚拍 shader 不与 Blender 原生布光、色调逐像素等同。复杂节点/纹理、透明折射、体积需选择原生 Blender 渲染。
- 公共 TTS、字幕、固定背景音乐0.7、CRF8 编码、断点与成品检查仍保留。本轮未重新生成或听审 TTS/BGM，未进行整片编辑审核。Linux 混合路径、复杂新主题及长片性能还需按具体项目验证。
- 新题目必须单独设计科学论证、讲解和场景并完成专项验收；不得将本报告视为其他科普视频的物理或画质保证。

## 组件沉淀规范与学科隔离回归（2026-12-30）
新增 COMPONENT_STANDARD.md、COMPONENT_CATALOG.md 和每集组件沉淀记录；五学科技能和 Agent 入口统一指向规范。新增 4 项静态架构测试（绝对/相对 import 识别、公共核心/学科依赖隔离、课题 import 与所属学科一致、制作入口和目录）。40 项完整测试（含真实 Blender/ModernGL 与原生 Eevee）通过。此轮不改渲染器、模型/音频或既有课片；组件价值判断与科学/视觉验收仍由 Agent 按规范执行。

## 发布默认编码调整（2026-12-30）
默认 CRF18，显式 CRF8 可保留高画质母版；分辨率、帧率、建模渲染、gradfun、tune grain、字幕和音轨规格不变。两部正式机械科普发布版实测 140→42.0 MB、202.8→59.9 MB（十进制），各减约70%，全片解码、规格和音频码流一致，全片 SSIM 均约0.997。47 项测试通过。
