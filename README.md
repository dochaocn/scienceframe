# ScienceFrame (SF)
**面向 AI Agent 的独立高精度三维科普制作框架。**  
不是一个预制视频，也不是仅靠提示词生成视频的模型。ScienceFrame 把已确认的画面、材质、三维建模、配音与验收规范固化为源代码和文档。新模型只需设计新主题、科学分镜与具体三维行为，复用统一生产基础。

## 目录
```
AGENTS.md                    # 所有制作 Agent 从这里开始
docs/PRODUCTION_STANDARD.md  # 制作技术、科学、穿模检查与交付规范
docs/AGENT_PROMPT.md         # 新模型 / 新会话复用提示词
docs/SCENE_API.md            # 项目配置和三维 API
docs/REVIEW_TEMPLATE.md      # 每集科学/画面复核记录模板
scienceframe/                # 公共几何、组件、材质、真3D渲染、TTS/字幕/混音、CLI
assets/music/periodic.mp3    # 所有者授权的 LF 原音乐，固定0.7
examples/lorentz-demo/       # 使用新公共引擎的短可运行示例
examples/capacitor-demo/     # 第二个独立短示例
examples/template/          # 每个新课题的空白模板
references/                 # 此前完整成片的代码摘录（不参与默认运行）
tests/                      # 无声与数值/框架测试
```

## 环境
Python 3.10+、NumPy、Pillow、ModernGL/glcontext、OpenGL 3.3+离屏上下文、FFmpeg（libx264、libass、gradfun）、Noto Sans CJK SC 中文字体；TTS使用Edge TTS，需网络。
已在 Linux/EGL CPU llvmpipe 上真实运行。macOS/Apple Silicon 的 native headless OpenGL 上下文未实测；可先在 Mac 运行 doctor，若本机驱动不支持则用 Linux/EGL 环境渲染。Mac 也可以直接开发源码，不需要连接原LF。
```bash
cd scienceframe
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[voice]'
# macOS 如需要：brew install ffmpeg；安装 Noto Sans CJK SC 字体
python -m scienceframe doctor
```
Linux 云端可以设置 `export LP_NUM_THREADS=4`，TTS证书异常时按实际系统路径配置 `SCIENCEFRAME_CA_FILE`。中文字体路径可用 `SCIENCEFRAME_FONT` 指定（ASS建议安装同名 Noto Sans CJK SC）。
不要通过安装脚本修改用户系统软件，除非明确授权；环境安装仅限你自己的虚拟环境。

## 从可运行示例开始
```bash
python -m scienceframe prepare examples/lorentz-demo --tts
python -m scienceframe validate examples/lorentz-demo
python -m scienceframe preview examples/lorentz-demo
# 打开 examples/lorentz-demo/.work/preview/contact.jpg 人工检查
python -m scienceframe build examples/lorentz-demo --preview-reviewed
python -m scienceframe verify examples/lorentz-demo
```
正式生成：`examples/lorentz-demo/output/demo.mp4`、`cover-3x4.png`、`verification.json`，源目录有 captions.ass/SRT、timeline.json、voice.wav。默认 BGM 使用仓库内授权素材，使用 `--no-bgm` 可以无配乐。可运行例是短示范，而非完整4:50已交付的课程（完整课源码参照 references）。
如离线，请提供每段对应 id 名的 WAV（`prepare --voice-dir /path/to/wavs`）；`--silent` 仅用于无声测试，不是正式配音成片。

## 新课题
```bash
python -m scienceframe new episodes/another-topic --title "新的科普问题？"
# 按 AGENTS.md 修改新目录 project.json、scene.py，写专项校验
python -m scienceframe prepare episodes/another-topic --tts
python -m scienceframe preview episodes/another-topic
# 自查并审阅关键帧
python -m scienceframe build episodes/another-topic --preview-reviewed
```
编写 `Episode.validate()` 是必须的；空白模板故意阻止未完成的科学复核。完整流程中实际内容的正确性、镜头设计、读音以及碰撞等需逐课题审查，自动框架不是万能物理模拟器。断点按源码、配置、时间轴、声明场景素材的哈希失效和复用。大体量渲染产物、临时音频缓存与工作目录被 Git 忽略。

## 更换模型
把项目目录给任意能够读文件和运行代码的模型，让它读 AGENTS.md、docs/AGENT_PROMPT.md，然后给新题目即可。画风与渲染引擎不必重写；科学论证、物理模型与分镜仍需按主题开发。
