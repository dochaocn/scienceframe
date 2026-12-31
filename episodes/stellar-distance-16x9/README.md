# 人类是怎么测出恒星距离的？ · 16:9

[1920×1080 成片](output/人类是怎么测出恒星距离的-16x9.mp4) · [代表镜头](output/shots.jpg) · [3:4 封面](output/cover-3x4.png) · [分镜与逐段讲稿](STORYBOARD.md) · [验收记录](REVIEW.md)

本版沿用 [stellar-distance](../stellar-distance) 的天文模型、台词、语音和节奏。两版工程并列保存。横屏机位、相机移轴、参照星与仪器布局由 [scene.py](scene.py) 定义。源模型和地貌数据引用相邻工程并参与版本指纹。横屏采用原竖屏成片的 AAC 音轨，所有视频帧由本版原生渲染。

## 重建

在 SF 根目录启用 Python 环境，确保可以运行 Blender、FFmpeg 和 ffprobe。横屏使用 PingFang SC。横屏字幕需要本集的 [landscape.py](landscape.py) 入口，公共命令默认生成竖屏 ASS。该入口沿用 SF 的语音时间、SRT、预览和构建逻辑，在本次进程中排版全宽字幕、公式和分区文字。

```sh
d=episodes/stellar-distance-16x9
python "$d/landscape.py" prepare
python "$d/landscape.py" validate
python "$d/landscape.py" preview
python "$d/check_text.py"
```

检查 .work/preview 下的合成图。确认本次修改的取景、方位与字幕后，用下列命令渲染。分批脚本使用 SF 原生导出和编码，保留实际投影矩阵并执行本集的 build --preview-reviewed。build 包含全片解码和 verify。

```sh
python "$d/render_batches.py" --preview-reviewed
python "$d/check_camera.py" --export
# 仅在语音、章节时长和配乐设定与原版完全相同时沿用原有 AAC。
src=episodes/stellar-distance
film="$d/output/人类是怎么测出恒星距离的-16x9.mp4"
cmp "$d/voice.wav" "$src/voice.wav" && cmp "$d/captions.srt" "$src/captions.srt" &&
  ffmpeg -v error -y -i "$film" -i "$src/output/人类是怎么测出恒星距离的.mp4" -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart "$d/.work/same-audio.mp4" &&
  mv "$d/.work/same-audio.mp4" "$film"
python "$d/landscape.py" verify
python "$d/check_delivery.py"
python "$d/audit.py"
```

单进程可改用 `python "$d/landscape.py" build --preview-reviewed`。矩阵文件缺失时，check_camera.py --export 会再次从 Blender 求值。原始语音分段在 voice_segments，字幕与时间轴在 captions.ass、captions.srt 和 timeline.json，分批渲染缓存放在 .work。
