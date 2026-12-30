# Scene API：Blender 建模 + ModernGL 渲染
v0.4.1 默认以 Blender 原生 bpy 建模、ModernGL 渲染为主，公共参数化几何描述仍可直接转换成 Blender Mesh。AI 编写脚本和运行命令即可完成全流程。需要更复杂几何时直接使用 bpy、曲线、修改器及可复用材质；不要要求用户手动建模。

```python
from scienceframe.renderer import Camera
from scienceframe import blender_components as bc, materials as m
class Episode:
    def blender_setup(self, studio):
        self.base = bc.rounded_box(studio,(0,0,0),(5,3,.3),.1,m.STAGE)
        self.sphere = bc.sphere(studio,(-2,0,.75),.23)
    def blender_frame(self, studio, cue, progress, local_frame, cue_frames):
        studio.camera(Camera())
        self.sphere.location = (-2+4*progress,0,.75)
    def validate(self,timeline):
        return [{"name":"先写真实物理与间距测试","pass":False}]
```
- `blender_setup(studio)` 在每个 Blender 建模/求值批次开始时执行一次；`blender_frame(...)` 按全局帧/当前镜头时间设置状态。必须支持任意帧独立求值，不能依赖上一帧，保证预览与断点一致。
- `blender_components.py` 提供原生 UV 球、倒角盒、圆柱、曲线导线。物理专属磁铁、极板、电池、电阻在 scienceframe/domains/physics/models.py。公共参数化网格可经 studio.draw 转为真实 bpy Mesh。新课题复杂模型直接使用 bpy，再 `studio.native(obj)` 关闭投影；`studio.material(m)` 提供共享 Principled 材质。应用精细倒角、曲面和平滑法线。
- `Camera` 控制实际正交 3D 相机与留白。混合模式采用 Blender 实际 evaluated 相机的投影/视图矩阵，支持正交、透视；GL 使用 SF 公共棚拍着色器，不复刻 Blender 自定义灯光、色调映射与自定义节点。原生 Blender 模式可定制灯光与复杂材质。必须验证构图、物理和无意外投影。
- 只有 Blender 进程内才导入 bpy/mathutils：`validate` 与科学计算在外部 Python 运行，因此文件顶层不得无条件 import bpy。
- 默认 engine: "hybrid"：Blender 后台运行 blender_setup / blender_frame，按批逐帧求值真实网格/曲线、修改器、角法线、材质 slot、对象 world matrix 和相机矩阵。同步常见渲染专用修改器开关、细分级别和曲线分辨率；网格以内容哈希去重、批次临时 NPZ + manifest，ModernGL 使用 4×MSAA、深度测试和 SF PBR 棚拍着色器，不调用 Blender 图像渲染。模型源在 scene.py，批次临时数据不提交 Git。
- 混合模式的常量不透明 Principled BSDF 支持 base color、metallic、roughness、与 base color 同色的 emission，使用 studio.material(...)。材质纹理/链接节点、透明折射、独立发光色、体积等不能无损转换，导出会明确报错；此时选择 engine: "blender"，而不是悄悄降级。原生 Blender 支持完整材质图与自定义布光；GL 是统一快速棚拍效果，非像素级等同。
- 高画质可选 engine: "blender"、blender_render_engine: "CYCLES"、blender_samples: 64、blender_device: "CPU"。GPU 可显式选 METAL/CUDA/OPTIX/HIP 等，经实机验证才启用；Eevee 可选 BLENDER_EEVEE_NEXT 或 BLENDER_EEVEE，依版本自动适配。仅支持上述两种基于 Blender 的模式。云端 Blender 无 OIDN 时应增加采样或使用官方完整版。
- FFmpeg 合成、混音、字幕、3:4封面和验证完全沿用现有工具。竖屏自动发布安全区由 `scienceframe.publish_layout.composition_filter` 在 ASS 后应用，预览与正片共用。原生1080×1920 内框756×1344，偏移(120,228)；其他竖屏按比例偶数对齐。场景/@label 坐标仍使用原始全画幅，不提前缩小；横屏/方形及封面不执行。

## 公共几何与学科模块
- 新课题必须实现 Episode.blender_setup(studio)、Episode.blender_frame(studio,cue,progress,local_frame,cue_frames)、Episode.validate(timeline)。不能用直接 ModernGL 渲染跳过 Blender。
- scienceframe.blender_components 提供原生 UV sphere、倒角 box、rod、wire；materials 提供通用色板（ACCENT_VIOLET 等为中性颜色）；geometry 提供 sphere/cylinder/cone/rounded_box/ring/tube 等解析网格。需程序化精细几何时使用 renderer.Object3D 或 renderer.box/ball/rod/arrow/curve，并在 blender_frame 内调用 studio.draw。Blender 会创建真实 mesh 数据，再由当前引擎求值渲染。
- scienceframe.domains.<domain> 保存学科专属科学函数和 models.py；例如 physics.models 提供 native_plates、magnet、battery、resistor、field_grid、charge_mark 等物理装置，physics.materials 提供电子、速度、力和磁场的语义色标。其他学科不导入 physics。
- Camera 的 viewport 是相对于画布的归一坐标；默认留白供标题和字幕。实际混合后端直接使用 Blender 求值后的相机矩阵。
- 导线连接的接触端与支撑体允许物理正确接触；任何意外相交必须专项测试。validate 必须返回非空可 JSON 序列化的实际测量检查列表；校验失败阻止正式渲染，不得使用常量通过标志替代实际测量。
- 通用关节、杆、球、几何与渲染只实现一份；学科模块按需组合或添加自己的数值模型，避免复制引擎。当前示例路径统一为 examples/<domain>/<topic>/。

## Manifest
`title` 与封面/片头共用；`cues` 是有序镜头，每个包含 id/heading/narration/details，必要时 `tts_text` 独立读法、`labels: [{"text":...,"pos":[x,y]}]`（ASS标准分辨率1080×1920）。`duration` 仅供 silent 测试；正式帧数由实测 TTS 决定。
`scene_assets` 置为 scene.py 依赖的本地文件列表，确保这些素材变化使断点失效。默认发布编码 crf:18；需高画质母版时显式设置 crf:8。尺寸、声音、crf、bgm等可覆盖默认配置，但未经用户要求不改变默认标准。
