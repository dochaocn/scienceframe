---
name: sf-mathematics
description: 使用 SF 制作空间几何、立体截面、曲面、向量和几何推导的三维数学科普。
---
# 数学
先给出对象的精确定义、坐标、参数范围与结论，再画同一份数学数据。不要用拖动动画代替证明；先呈现直观猜想，再逐步解释公式和必要条件。

- 复用 scienceframe.domains.mathematics.CylinderSection：有限圆柱与平面 z=d+kx*x+ky*y 的完整截线；输出同源采样点、半轴长、平面内正交主轴。s=sqrt(kx²+ky²)，长半轴 r*sqrt(1+s²)，短半轴 r。端盖截断、平行于轴的平面不是本模型。
- Blender 组件：mathematics.models.cylinder_cage、SectionModel。原生曲线/圆柱杆，随数学参数更新；截线在笼架侧面、轴相交是有意数学构造。
- 其他课题如切平面、二次曲面、立体体积、空间向量应先写对应解析表达式和参数范围、极限/退化情形，不能把本截线类当万能求解器。
- 验收：抽样点代回约束方程、正交基/半轴/面积或所讲定理的误差、参数边界。把推导写进专项复核；不只说“看起来对”。
- 示例：examples/mathematics/cylinder-section。先按总规范 prepare、validate、preview，再 build；默认 Blender→ModernGL。

每集执行 docs/COMPONENT_STANDARD.md：先查 docs/COMPONENT_CATALOG.md 的公共与本学科条目，抽取可复用新增能力并验收登记；仅依赖本学科和公共核心。
