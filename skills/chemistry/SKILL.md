---
name: sf-chemistry
description: 用 SF 创建分子结构、化学方程式、反应前后原子守恒与晶体结构的真实三维科普。
---
# 化学
以公开教材/可靠文献核实反应、物态、条件和结构，写入每集 REVIEW.md。先配平方程并校验元素与电荷，再画原子和键；反应计量不等于反应机理、动力学或真实路径。不得用任意分子碰撞和成键动画暗示未经证实的机理；不制作危险化学品的制备/优化教程。

- scienceframe.domains.chemistry 中 Atom、Bond、Molecule 描述有元素、坐标、键级的分子图；Reaction 校验精确整数计量、元素和电荷守恒。公式从原子计数导出；氧化数、电子转移等须另写对应专项校验。
- 内置 CH4、O2、CO2、H2O、H2、N2 教学构型；可自定义其他分子，先核实实际结构和键级。坐标与球棍半径是教学示意，不能冒充实测键长、原子尺寸或电子云。
- chemistry.models.MoleculeModel 使用 Blender 原生球体、单/双/三键杆、分子整体刚体组；明显区分元素颜色、键级和分子数。模型原子不重叠，键与对应原子接合是有意连接。
- 示例 examples/chemistry/methane-conservation 使用配平的前后快照并保持同色标；不是燃烧反应轨迹。其他课题逐一补充文献、结构与守恒测试。
- 遵循公共 prepare/validate/preview/build/verify 流程；默认 hybrid。透明电子云、复杂体积或材质需原生 Blender。

每集执行 docs/COMPONENT_STANDARD.md：先查 docs/COMPONENT_CATALOG.md 的公共与本学科条目，抽取可复用新增能力并验收登记；仅依赖本学科和公共核心。
