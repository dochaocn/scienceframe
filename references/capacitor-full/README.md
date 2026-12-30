# 电容器：为什么充电时电路中仍有电流？
高中电磁学完整三维科普，真空理想平行板模型，所有尺寸、运动距离、电荷符号数量与时间均为教学示意。独立项目，不修改LF。
- render.py：可编辑程序化三维几何、真实深度测试、各章节固定相机、逐帧RC状态。64×40球、128边圆柱、8段连续圆角，4×MSAA；softbox中性金属材质、无任何投影。
- shader.py：无阴影三维GGX物理材质；screen-space深蓝柔和背景。
- script.json：旁白文本、章节；timeline.json：实际合成后的逐句边界；voice.wav：云健+5%统一语速完整旁白。voice.py可重新合成（需edge-tts网络）。
- captions.py/.ass/.srt：竖屏标签、旁白字幕；旁白段落边界按真实TTS长度，较长句内按字数分配显示时间。
- periodic.mp3：用户授权的LF原背景音乐，固定0.7，不duck；voice.wav +1 dB。mix.sh重建混音；render_all.sh使用同一尺寸渲染断点。compose.sh高质量编码。
- 源控不需要Blender；render.py 中几何、材质、空间位置、模型关键状态和机位可直接编辑。依赖 Python3+NumPy+Pillow+ModernGL+glcontext、EGL、FFmpeg/libass、Noto Sans CJK SC。默认共享依赖目录可替换为已安装的本地环境。
