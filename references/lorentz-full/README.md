# 洛伦兹力：为什么磁场能让电子转弯，却不能改变它的速率？
独立可复现三维科普工程，原生 1080×1920，24fps，4×MSAA，无投影；全片自然时间轴由统一云健 +5% 配音实测，原讲解字幕 52 条。
## 生成
- Python 3.12、NumPy/Pillow、ModernGL 5.13/glcontext 3.0、EGL (OpenGL 3.3)、FFmpeg/libass、Noto Sans CJK SC。
- 真实高精度三维网格在 render.py 中程序化创建、有独立材质和相机、深度测试及多重采样；并非以二维图层模拟空间。64×40球、128边圆柱、64边箭头、8段圆角机械台、32侧面/高采样迹线。
- 本工作为真正的可编辑代码原工程，未生成 Blender .blend。所有运动轨迹、色彩、机位、故事和几何可独立修改。
- 含原始语音与授权 LF periodic.mp3；若需要重新配音，安装 edge-tts 并在网络可用时运行 voice.py。原始故事 story.json；词边界时间轴 timeline.json。captions.py 重建 ASS/SRT。shader.py 为无投影金属材质，所有场景为独立示意；模型时间和单位不代表真实电子的实验尺度。
- export PYTHONPATH=/path/to/deps LP_NUM_THREADS=2 XDG_CACHE_HOME="$PWD/cache"
- python verify.py；python render.py test；python render_all.py。render_all 每240帧完成独立分段、自动续跑。
- 原始配音直接用于混音；见 compose.sh。mix.m4a 如果已存在则不需重新混音。合成保留音轨，最终 CRF8 tune grain，gradfun，AAC48kHz双声道。
## 科学复核
见 科学复核.md 及 physics-check.json。磁场静态且匀强，理想单粒子经典非相对论运动，不计重力/辐射损失。电场对照为另外一个实验。地面圆线是真实三维投影示意，球心始终位于其正上方；三维螺旋踪迹止于球之前，避免穿模。场方向标志放置于运动扫掠区外，非真实机械物件。
- 支持重新生成配乐：bash mix.sh；真实三维封面：python render.py cover && python cover.py。
- visual-clearance.json 额外独立检查全部动态物件的安全视口边界，以及螺旋线与所有运动箭头的间隙。所有值为示意模型坐标。
- 双台静态台面补渲染：extent_patch.py 在同相机中心/相同像素比例下，仅扩大局部视口，提取未覆盖原区域的静态边缘；patches/dual.png 为四个双台场景逐像素一致的真实三维边缘补图。所有动态位置已经在原视口内（见动态安全边界校验）。compose.sh 逐帧只在对应章节加上该真实边缘，无缩放、无裁切或挪动轨迹；上下台标签和旁白字幕适配。
