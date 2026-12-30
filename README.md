# ScienceFrame (SF)
**面向 AI Agent 的独立高精度三维科普制作框架。**  
不是一个预制视频，也不是仅靠提示词生成视频的模型。ScienceFrame 把已确认的画面、材质、三维建模、配音与验收规范固化为源代码和文档。新模型只需设计新主题、科学分镜与具体三维行为，复用统一生产基础。v0.4.1 默认 Blender 原生自动建模 + ModernGL 高速渲染。AI Agent 自动编写和执行 bpy 脚本，用户无需参与建模。保留 Blender 原生高画质模式。

## 目录
```
AGENTS.md                    # 所有制作 Agent 从这里开始
skills/<domain>/SKILL.md     # 各学科制作技能
scienceframe/domains/        # 专属数学/科学计算及 Blender 模型
docs/PRODUCTION_STANDARD.md  # 制作技术、科学、穿模检查与交付规范
docs/AGENT_PROMPT.md         # 新模型 / 新会话复用提示词
docs/SCENE_API.md            # 项目配置和三维 API
docs/REVIEW_TEMPLATE.md      # 每集科学/画面/组件沉淀复核模板
docs/COMPONENT_STANDARD.md   # 每集强制组件沉淀与学科依赖边界
docs/COMPONENT_CATALOG.md    # 公共及五学科现有组件目录
scienceframe/                # 公共几何、组件、材质、真3D渲染、TTS/字幕/混音、CLI
assets/music/periodic.mp3    # 所有者授权的 LF 原音乐，固定0.7
examples/physics/            # 洛伦兹力、电容器，唯一规范入口
examples/mathematics/        # 数学示例
examples/chemistry/          # 化学示例
examples/engineering/        # 工程示例
examples/astronomy/          # 天文示例
examples/template/          # 每个新课题的空白模板
tests/                      # 无声与数值/框架测试
```

## 环境
Python 3.10+、NumPy、Pillow、ModernGL 5.12+ / glcontext 3+（OpenGL 3.3+、4×MSAA）、Blender 4.3+、FFmpeg（libx264、libass、gradfun、fillborders）、Noto Sans CJK SC 中文字体。TTS 使用 Edge TTS，需网络。Blender 由 Python 自动后台运行，内置 bpy，无需安装 bpy 到外部 Python。默认混合模式仅由 Blender 创建/求值模型并导出几何，不调用 Blender 图像渲染；正式帧由 ModernGL 生成。Linux 可走 EGL，macOS 用系统 GL 驱动，实际用 doctor 与预览检查。
```bash
cd scienceframe
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[voice]'
# Blender 若不在 PATH，设置 SCIENCEFRAME_BLENDER；Mac 默认自动探测 /Applications/Blender.app/Contents/MacOS/Blender
# macOS 如需要：brew install ffmpeg；安装 Noto Sans CJK SC 字体
python -m scienceframe doctor            # 同时检查 Blender 和 ModernGL
python -m scienceframe doctor --engine blender # 可选原生 Blender 模式
```
Linux 云端 TTS证书异常时按实际系统路径配置 `SCIENCEFRAME_CA_FILE`。中文字体路径可用 `SCIENCEFRAME_FONT` 指定（ASS建议安装同名 Noto Sans CJK SC）。
不要通过安装脚本修改用户系统软件，除非明确授权；环境安装仅限你自己的虚拟环境。

## 渲染模式
在课题 project.json 中选择：
| engine | 建模 | 正式渲染 | 适用 |
|---|---|---|---|
| hybrid（默认） | Blender 原生 bpy | ModernGL 4×MSAA | 日常科普的速度与质感 |
| blender | Blender 原生 bpy | Cycles/Eevee | 复杂材质、透射、纹理及高品质布光 |

混合桥接读取 Blender 求值后的三角网格、逐角法线、材质分组、每帧对象/world 与相机投影矩阵。常量 Principled PBR 输入保留，光照与色调由统一 SF GL shader 实现；不承诺与原生 Blender 像素级一致。纹理、透明、体积等不支持的材质会明确报错，需选原生 Blender。详情见 [SCENE_API](docs/SCENE_API.md)。

## 从可运行示例开始
```bash
python -m scienceframe prepare examples/physics/lorentz-force --tts
python -m scienceframe validate examples/physics/lorentz-force
python -m scienceframe preview examples/physics/lorentz-force
# 打开 examples/physics/lorentz-force/.work/preview/contact.jpg 人工检查
python -m scienceframe build examples/physics/lorentz-force --preview-reviewed
python -m scienceframe verify examples/physics/lorentz-force
```
正式生成：`examples/physics/lorentz-force/output/demo.mp4`、`cover-3x4.png`、`verification.json`，源目录有 captions.ass/SRT、timeline.json、voice.wav。默认 BGM 使用仓库内授权素材，使用 `--no-bgm` 可以无配乐。可运行例只演示学科接口和真实渲染、科学校验，不是正式发布用完整课程或后续视频模板。新课题必须重新设计论证、讲解和三维场景。
如离线，请提供每段对应 id 名的 WAV（`prepare --voice-dir /path/to/wavs`）；`--silent` 仅用于无声测试，不是正式配音成片。

## 学科支持
运行 python -m scienceframe domains 查看学科、技能和示例。物理专属器件、语义材料和科学函数统一归入 scienceframe/domains/physics；数学提供有限圆柱完整斜截线解析与原生 Blender 场景；化学提供分子图、球棍模型、整数计量及元素/电荷守恒；工程提供普通齿轮教学模型、节圆传动比、相位与轮廓碰撞检查；天文提供理想椭圆轨道、开普勒时间求值、等面积与天体组件。每个学科逐步新增有科学验收的可运行组件，默认共用 hybrid 渲染。用 --domain 选择学科，AI 需先读相应 SKILL.md。

公共核心只提供无学科依赖的通用几何、材质、原生建模、渲染与视频合成。物理专属磁铁、极板、电池、电阻、场方向和粒子语义色标均由 physics 域实现。所有五学科示例遵循 examples/<domain>/<topic>/，空白模板独立保留；生成的字幕、时间轴、视频和音轨不跟踪。只支持基于 Blender 建模的 hybrid 和 blender 两种模式，旧直接参数化 GL 路线和历史课程摘录已移除。

## 组件沉淀
每次新制作由 Agent 主动检索公共与本学科组件、抽取有复用价值的新能力、独立测试、实际预览、更新目录和复核记录；不需要用户逐集提醒。学科组件隔离，仅共享无学科语义的公共基础。见 [沉淀规范](docs/COMPONENT_STANDARD.md) 和 [组件目录](docs/COMPONENT_CATALOG.md)。

## 输出编码
竖屏正式成片及带字幕预览自动应用保守播放安全区（默认1080×1920内框756×1344，左120/右204/上228/下348px，连续背景延展）；防止常见播放端铺满手机屏幕时裁切或互动栏遮挡。不改变视频比例、帧率及音轨；横屏/方形、3:4封面不应用。实际效果需实机验证，场景不要重复缩放。

正式成片默认 H.264 CRF18，保持原生1080×1920/24fps、字幕与声音规格；需要高画质母版可以在 project.json 中显式填写 `"crf": 8`。已有成片无需重新建模，可从原始渲染分段和既有音轨直接重新编码发布版。

## 新课题
```bash
python -m scienceframe new episodes/another-topic --domain physics --title "新的科普问题？"
# 按 AGENTS.md 修改新目录 project.json、scene.py，写专项校验
python -m scienceframe prepare episodes/another-topic --tts
python -m scienceframe preview episodes/another-topic
# 自查并审阅关键帧
python -m scienceframe build episodes/another-topic --preview-reviewed
```
编写 `Episode.validate()` 是必须的；空白模板故意阻止未完成的科学复核。完整流程中实际内容的正确性、镜头设计、读音以及碰撞等需逐课题审查，自动框架不是万能物理模拟器。断点按源码、配置、时间轴、声明场景素材的哈希失效和复用。大体量渲染产物、临时音频缓存与工作目录被 Git 忽略。

## 更换模型
把项目目录给任意能够读文件和运行代码的模型，让它读 AGENTS.md、docs/AGENT_PROMPT.md，然后给新题目即可。Blender 建模、材质、相机、动画由 Agent 编写脚本完成，ModernGL 自动渲染，无需用户手动操作；画风与渲染引擎不必重写；科学论证、物理模型与分镜仍需按主题开发。
