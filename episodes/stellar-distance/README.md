# 人类是怎么测出恒星距离的？

本集采用 SF 天文混合渲染流程。片长 05:50.25，原画 1080×1920，24 fps。

[成片](output/人类是怎么测出恒星距离的.mp4) · [封面](output/cover-3x4.png) · [逐段讲稿与分镜](STORYBOARD.md) · [科学与制作复核](REVIEW.md) · [115 帧检查图](output/final-contact.jpg)

## 核心片段

| 起点 | 内容 |
|---|---|
| 00:13 | 铅笔与窗框的相对位移 |
| 00:43 | 望远镜随地球换位，00:57.58 进入镜内重放 |
| 01:19 | 雷达回波和天文单位 |
| 01:39 | 形成基线，02:08.46 折叠两个直角三角形 |
| 03:16 | 四个像元如何换算出 32.6 光年 |
| 03:45 | 自行与视差，04:17.62 开始消除漂移 |
| 04:29 | 测量不确定度 |
| 04:47 | 造父变星和光度标定 |

## 源码

完整动画由 scene.py 调度。observatory.py 管理望远镜、恒星、太阳系和观测视场，workshop.py 管理其余模型和镜头，astrometry.py 集中存放数值例题。天文通用组件在 ../../scienceframe/domains/astronomy 下。ne_110m_land.shp 是地球海陆矢量数据。

project.json 是成片清单。timeline.json 记录以帧为单位的旁白边界。captions.ass 是烧录字幕和标注，captions.srt 单列旁白。voice_segments 中的 38 段云健原声允许离线重建。voice.wav 为带停顿的整轨。narration.py 可重新生成清单及缺失的语音，修改文案后须让对应的旧 WAV 失效再合成，之后重新审查定帧。只调整既有清单时无需调用 narration.py。

## 重建

在解压后的工程根目录操作。需要可用的 Blender、OpenGL、带 libass 和 libx264 的 FFmpeg、ffprobe 及中文字体。制作环境为 Python 3.12、Blender 5.3.1、ModernGL 5.13、FFmpeg 7.0，Apple M1 Pro。源码包不含这些软件及系统字体。安装 Python 依赖后，以下过程不请求云端语音。包含的授权音乐供本项目重建使用。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m scienceframe doctor
d=episodes/stellar-distance
python -m scienceframe prepare "$d" --voice-dir "$d/voice_segments"
python -m scienceframe validate "$d"
python -m scienceframe preview "$d"
```

检查 .work/preview/contact.jpg 和各章安全区原尺寸画面后，再执行正式构建。单进程标准命令如下。也可用本集 render_batches.py --preview-reviewed 代替第一行，它并行调度相同的 SF 分段并调用标准构建。

```sh
python -m scienceframe build "$d" --preview-reviewed
python -m scienceframe verify "$d"
python "$d/audit.py"
python "$d/check_delivery.py"
python "$d/check_camera.py" --export
python -m unittest discover -s tests -v
SCIENCEFRAME_TEST_HYBRID=1 python -m unittest discover -s tests -v
```

check_camera.py 会在 .work/matrices 保留分批导出矩阵，约 1 GB。重建时使用当前源码的版本指纹。打包时排除缓存和成片 MP4，单独提供成片。

## 在 Blender 中检查某一帧

[第 1214 帧的模型](output/SF-1214.blend) 可直接打开编辑。此文件是静态快照，显示原画相机空间，不带发布安全区、画面字幕、配乐或 ModernGL 棚拍效果。完整时间轴保存在 Python 工程中。将下列命令的末尾参数替换为 0 至 8405 之间任意帧号，可独立导出相应布景。

```sh
blender -b --factory-startup --python-exit-code 1 --python episodes/stellar-distance/export_pose.py -- 1214
```
