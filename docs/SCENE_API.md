# Scene API：Blender 建模 + ModernGL 渲染
v0.3 默认以 Blender 原生 bpy 建模、ModernGL 渲染为主，公共参数化几何描述仍可直接转换成 Blender Mesh。AI 编写脚本和运行命令即可完成全流程。需要更复杂几何时直接使用 bpy、曲线、修改器及可复用材质；不要要求用户手动建模。

```python
from scienceframe.renderer import Camera
from scienceframe import blender_components as bc, materials as m
class Episode:
    def blender_setup(self, studio):
        self.base = bc.rounded_box(studio,(0,0,0),(5,3,.3),.1,m.STAGE)
        self.electron = bc.sphere(studio,(-2,0,.75),.23)
    def blender_frame(self, studio, cue, progress, local_frame, cue_frames):
        studio.camera(Camera())
        self.electron.location = (-2+4*progress,0,.75)
    def validate(self,timeline):
        return [{"name":"先写真实物理与间距测试","pass":False}]
```
- `blender_setup(studio)` 在每个 Blender 建模/求值批次开始时执行一次；`blender_frame(...)` 按全局帧/当前镜头时间设置状态。必须支持任意帧独立求值，不能依赖上一帧，保证预览与断点一致。
- `blender_components.py` 提供原生 UV 球、倒角盒、圆柱、曲线导线、磁铁。已有 `components.py` 的参数化器件亦可经 `studio.draw` 转为 bpy Mesh。新课题复杂模型直接使用 bpy，再 `studio.native(obj)` 关闭投影；`studio.material(m)` 提供共享 Principled 材质。应用精细倒角、曲面和平滑法线。
- `Camera` 控制实际正交 3D 相机与留白。混合模式采用 Blender 实际 evaluated 相机的投影/视图矩阵，支持正交、透视；GL 使用 SF 公共棚拍着色器，不复刻 Blender 自定义灯光、色调映射与自定义节点。原生 Blender 模式可定制灯光与复杂材质。必须验证构图、物理和无意外投影。
- 只有 Blender 进程内才导入 bpy/mathutils：`validate` 与科学计算在外部 Python 运行，因此文件顶层不得无条件 import bpy。
- 默认 engine: "hybrid"：Blender 后台运行 blender_setup / blender_frame（旧 static/dynamic 亦先转真实 bpy 对象），按批逐帧求值真实网格/曲线、修改器、角法线、材质 slot、对象 world matrix 和相机矩阵。同步常见渲染专用修改器开关、细分级别和曲线分辨率；网格以内容哈希去重、批次临时 NPZ + manifest，ModernGL 使用 4×MSAA、深度测试和 SF PBR 棚拍着色器，不调用 Blender 图像渲染。模型源在 scene.py，批次临时数据不提交 Git。
- 混合模式的常量不透明 Principled BSDF 支持 base color、metallic、roughness、与 base color 同色的 emission，使用 studio.material(...)。材质纹理/链接节点、透明折射、独立发光色、体积等不能无损转换，导出会明确报错；此时选择 engine: "blender"，而不是悄悄降级。原生 Blender 支持完整材质图与自定义布光；GL 是统一快速棚拍效果，非像素级等同。
- 高画质可选 engine: "blender"、blender_render_engine: "CYCLES"、blender_samples: 64、blender_device: "CPU"。GPU 可显式选 METAL/CUDA/OPTIX/HIP 等，经实机验证才启用；Eevee 可选 BLENDER_EEVEE_NEXT 或 BLENDER_EEVEE，依版本自动适配。旧项目可显式使用 engine: "moderngl"（直接参数化渲染，不使用 Blender，不作为新片默认）。云端 Blender 无 OIDN 时应增加采样或使用官方完整版。
- FFmpeg 合成、混音、字幕、3:4封面和验证完全沿用现有工具。

## 原通用几何接口（经 Blender 求值或显式旧 ModernGL）
每个课题仅需 project.json 与 scene.py（以及可选本地素材）。旧接口适用于已有课题；混合模式也将这些描述转换为实际 bpy 网格后导出。运行目录为仓库根，模块通过项目位置加载。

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

- `static_key(cue)`：仅直接旧 ModernGL 模式缓存，默认 cue ID，每个镜头独立缓存固定模型与背景；同样相机/模型可显式用相同 key（不相同的实体/相机不可共用）。返回 None 禁用缓存，可制作连续摄像机运动。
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
