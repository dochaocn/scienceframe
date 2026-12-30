---
name: sf-physics
description: 用 ScienceFrame 制作真实三维物理实验、力学、电磁学、光学与微观机制科普视频。
---
# 物理
使用公共 AGENTS.md、docs/PRODUCTION_STANDARD.md。数值、方向、适用条件必须与画面同源；不要将示意比例误作真实单位。优先阅读 scienceframe/components.py、blender_components.py、examples/blender-native-demo、examples/capacitor-demo。先保留力/速度/场量符号约定，再实现实际 trajectory、geometry clearance、守恒/方向测试。光学射线与波动模型需区分；复杂透射或纹理显式选 Blender 原生模式。完成 prepare、validate、preview、build、verify，人工复核字幕与科学逻辑。
