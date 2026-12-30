# Scene API
每个课题仅需 `project.json` 与 `scene.py`（以及可选本地素材）。运行目录为仓库根，模块通过项目位置加载。

```python
from scienceframe.renderer import Scene,Camera,ball,arrow,box
from scienceframe import geometry as g,materials as m,components as c
class Episode(Scene):
    def static(self,studio,cue):
        studio.camera(Camera(eye=(1,-11,9),target=(0,0,1),width=7.5))
        studio.draw_all(c.platform())
    def dynamic(self,studio,cue,progress,local_frame,cue_frames):
        studio.camera(Camera(eye=(1,-11,9),target=(0,0,1),width=7.5))
        studio.draw(ball((-2+4*progress,0,.8),.2,m.ELECTRON))
    def validate(self,timeline):
        return [{"name":"示例规则，请换成物理和碰撞实测","pass":False}]
```

- `static_key(cue)`：默认 cue ID，每个镜头独立缓存固定模型与背景；同样相机/模型可显式用相同 key（不相同的实体/相机不可共用）。返回 None 禁用缓存，可制作连续摄像机运动。
- `static(studio,cue)`：真正稳定的物体；`dynamic(...)`：每帧运动状态。每次需要 `studio.camera(...)`。标题行 ID 是 `__title__`，其余自定义字段继承第一镜。
- `progress` 是当前旁白段落 0–1（定义和定量参数必须由物理模型决定，分镜间连续的轨迹要根据全局帧或自定义阶段）。
- `Camera` 的 viewport 是相对整个画布的左上归一坐标(x,y,w,h)，默认(.0,.21,1,.60)给标题/字幕留空间。4:3/3:4封面务必人工检查并适配。
- `geometry.sphere(), cylinder(), cone(), rounded_box(dims,bevel), ring(), tube(points,radius,segments), arrow_mesh()` 返回CPU Mesh；`renderer.Object3D(mesh,matrix,material,factor,name)` 可直接构造。几何本身与GPU环境无关。
- `renderer.box,ball,rod,arrow,curve` 简化常见建模；`components.platform,wire,strip_magnet,plates,battery,resistor,field_grid,charge_mark` 组合器件；`materials` 保存共享色标及机器材质。
- `geometry.transform()` 以Z为局部轴，`g.orientation(direction)` 生成正交坐标，`g.point_to_segment` 可用于专项碰撞检查。模型尺寸采用示意坐标，不能自动认作真实单位。
- 导线连接的接触端与支撑体允许物理正确接触；任何意外相交必须专项测试，必要时自行编写网格距离计算。
- Renderer: ModernGL 3.3+，深度测试，4×MSAA framebuffer；柔光 shader 统一。只需真实3D对象和数据；不依赖大模型生成图像或LF运行时。
- `validate(timeline)` 返回非空列表，每项 `{"name": ...,"actual": ...,"pass": bool,"details": ...}`。失败直接阻止正式渲染。公共构建器不能自动理解科学问题，因此测试不可空实现。

## Manifest
`title` 与封面/片头共用；`cues` 是有序镜头，每个包含 id/heading/narration/details，必要时 `tts_text` 独立读法、`labels: [{"text":...,"pos":[x,y]}]`（ASS标准分辨率1080×1920）。`duration` 仅供 silent 测试；正式帧数由实测 TTS 决定。
`scene_assets` 置为 scene.py 依赖的本地文件列表，确保这些素材变化使断点失效。尺寸、声音、crf、bgm等可覆盖默认配置，但未经用户要求不改变默认标准。
