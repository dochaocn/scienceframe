---
name: sf-physics
description: 用 ScienceFrame 制作真实三维物理实验、力学、电磁学、光学与微观机制科普视频。
---
# 物理
使用公共 AGENTS.md、docs/PRODUCTION_STANDARD.md。数值、方向、适用条件必须与画面同源；不要将示意比例误作真实单位。优先阅读 scienceframe/domains/physics/{__init__.py,models.py,materials.py}、examples/physics/lorentz-force、examples/physics/capacitor。先保留力/速度/场量符号约定，再实现实际 trajectory、geometry clearance、守恒/方向测试。光学射线与波动模型需区分；复杂透射或纹理显式选 Blender 原生模式。完成 prepare、validate、preview、build、verify，人工复核字幕与科学逻辑。

物理专属器件、RC充电和磁场圆运动状态均从 physics 域获取；共享球体、曲线、杆件、台座只在公共核心实现一次。新的课题必须使用 blender_setup、blender_frame 和 validate，并用真正的 bpy 模型渲染。

每集执行 docs/COMPONENT_STANDARD.md：先查 docs/COMPONENT_CATALOG.md 的公共与本学科条目，抽取可复用新增能力并验收登记；仅依赖本学科和公共核心。
