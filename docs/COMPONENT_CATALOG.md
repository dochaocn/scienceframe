# SF 组件目录
以源代码为准。按 [组件沉淀规范](COMPONENT_STANDARD.md) 在每次生产中核对并更新本页；条目不等同于所有参数都已验收。初始条目为 v0.4.1 现存组件，测试范围见相应测试/示例 REVIEW.md。组件名指公开 Python 符号，不是固定图片或 .blend 文件。

## 公共基础（五学科共用，无学科语义）
| 模块 | 组件/能力 | 参数与边界 | 验证入口 |
|---|---|---|---|
| scienceframe.geometry | sphere、rounded_box、cylinder、cone、axial、arrow_mesh、tube、ring、unit、orientation、transform、lookat、ortho、point_to_segment | 形状、尺寸、路径、坐标变换；网格计算，不含具体科学语义 | tests/test_core.py |
| scienceframe.blender_components | finish、sphere、rounded_box、rod、wire | 原生 bpy 对象、中心/端点、半径、材料、闭合路径 | tests/test_hybrid.py；六个学科示例 |
| scienceframe.renderer | Camera、Object3D、box、ball、rod、arrow、curve | 通用几何描述，正式 hybrid 经 Blender 求值；不是独立直接 GL 制作路线 | tests/test_core.py、tests/test_hybrid.py |
| scienceframe.materials | Material、hexmat、STEEL、BRASS、COPPER、BASE、CERAMIC、RUBBER、STAGE、INLAY、PATH、通用颜色及 ACCENT_* | 通用 PBR 常量材质；复杂节点/透明选原生 Blender | tests/test_hybrid.py |
| scienceframe.publish_layout | portrait_rect、safety_filter、composition_filter | 所有竖屏自动完整内容安全区尺寸和FFmpeg预览/正式合成；横屏/方形不改变，不影响源模型或单独封面 | tests/test_publish_layout.py、实际短片回归 |
| scienceframe.domains.models | set_wire_points、set_rod_between、set_visible | 更新已有曲线、杆件和可见性；非零长度、固定控制点数 | 数学、天文、化学、工程示例 |
| scienceframe.blender_export | snapshot 的 sf_immutable_geometry 网格选项 | 仅显式标记、无修改器、无形态键、无网格动画的刚性网格按 Blender session_uid 在同批次复用求值结果。对象变换和材质逐帧读取；不得标记变形网格 | tests/test_immutable_export.py 逐帧 RGB 和动态对照；episodes/stellar-distance 全集预览 |

## 物理
| 模块 | 组件/能力 | 参数与边界 | 验证入口 |
|---|---|---|---|
| scienceframe.domains.physics | circular_magnetic_state、rc_charge_fraction | 理想静磁场电子圆运动、理想 RC 阶跃充电；半径、相位、高度或 t/RC | tests/test_physics.py、两个物理示例 |
| scienceframe.domains.physics.models | magnet、native_plates、plates、battery、resistor、charge_mark、field_grid | 条形磁铁、电容极板及接线端、教学电池/电阻、正负标记、场箭头；构造尺寸与间距；箭头不是自动场求解 | tests/test_physics.py；capacitor 实际预览验证极板/标记/场箭头；其余器件在新课题中重新核验 |
| scienceframe.domains.physics.materials | ELECTRON、VELOCITY、FORCE、MAGNETIC | 由通用色标映射到物理语义；箭头含义仍须标注 | tests/test_physics.py；lorentz-force |

## 数学
| 模块 | 组件/能力 | 参数与边界 | 验证入口 |
|---|---|---|---|
| scienceframe.domains.mathematics | CylinderSection | 有限直圆柱完整斜截线、半轴和正交主轴；不含端盖截断 | tests/test_mathematics.py |
| scienceframe.domains.mathematics.models | cylinder_cage、SectionModel | 原生圆柱笼架及截线/主轴动态更新；数学数据同源 | examples/mathematics/cylinder-section |

## 化学
| 模块 | 组件/能力 | 参数与边界 | 验证入口 |
|---|---|---|---|
| scienceframe.domains.chemistry | Atom、Bond、Molecule、Reaction；METHANE、OXYGEN、CARBON_DIOXIDE、WATER、HYDROGEN、NITROGEN | 分子图、键级、计量数/元素/电荷守恒；预置教学构型而非反应机理 | tests/test_chemistry.py |
| scienceframe.domains.chemistry.models | appearance、MoleculeModel | 元素外观、球棍/单双三键、刚体位姿；尺寸示意 | examples/chemistry/methane-conservation |

## 工程
| 模块 | 组件/能力 | 参数与边界 | 验证入口 |
|---|---|---|---|
| scienceframe.domains.engineering | SpurGear、GearPair、polygons_overlap | 民用教学外啮合直齿轮轮廓、同模数齿数比及相位；非加工、强度或安全认证 | tests/test_engineering.py |
| scienceframe.domains.engineering.models | gear_body、GearModel | 实体齿轮、轴毂、节圆、旋转标记；教学间隙 | examples/engineering/spur-gear-ratio |
| scienceframe.domains.engineering.engine_cycle | SliderCrank、CylinderState、cycle_state、FIRING_ORDER | 曲柄连杆几何、理想四冲程720°、常见直列四缸1-3-4-2相位及气门状态；尺寸不是发动机设计数据 | tests/test_engine_cycle.py、episodes/inline-four-engine |
| scienceframe.domains.engineering.engine_models | EngineCylinder、InlineFourModel、TimingRatioModel | 原生剖视活塞、连杆、曲轴、气门、气体标记、飞轮和正时轮；教学模型非燃烧/流体/制造仿真 | episodes/inline-four-engine/REVIEW.md；真实预览及全帧数值校验 |
| scienceframe.domains.engineering.transmission | TransmissionState、steady_state、upshift_state、speed_mismatch | 两轴双示例前进挡常啮合、低高挡理想速比、空挡、连续示意摩擦同步和接合；非力学动力学/实车维修设计 | tests/test_manual_transmission.py、episodes/manual-transmission/REVIEW.md |
| scienceframe.domains.engineering.transmission_models | bored_spur_gear、FreeGearModel、SynchronizerModel、ConstantMeshModel、FrictionClutchModel、ReverseIdlerModel | 原生有内孔齿轮、自由轮、花键接合套、两轴常啮合、离合器及惰轮；教学剖视与尺寸，不代表实际加工/摩擦模型 | episodes/manual-transmission/REVIEW.md；实际 Blender/ModernGL 预览及全帧检查 |

| scienceframe.domains.engineering.ct | Ellipse、projection、transmission、scan、reconstruct、attenuation_map | 理想单能平行束二维椭圆合成体模；解析路径积分、透射率、等角采集、简单及滤波反投影；非临床算法/设备设计 | tests/test_ct.py、episodes/ct-reconstruction/REVIEW.md |
| scienceframe.domains.engineering.ct_models | GantryModel、annulus、gray_panel | 原生 Blender 教学机架与旋转源/探测器、检查床、灰度数据网格；尺寸非实际机型参数，灰度非临床 HU 窗宽窗位 | episodes/ct-reconstruction 实际混合预览与专项定量复核 |

## 天文
| 模块 | 组件/能力 | 参数与边界 | 验证入口 |
|---|---|---|---|
| scienceframe.domains.astronomy | KeplerOrbit | 理想束缚两体椭圆；a、e、T、位置速度与扫掠面积；非精密星历 | tests/test_astronomy.py |
| scienceframe.domains.astronomy.models | OrbitModel、sector_model | 恒星/行星教学球体、椭圆轨道、径向线、实际数值扫过扇形；半径安全间距及比例限制 | examples/astronomy/kepler-areas |
| scienceframe.domains.astronomy.parallax | AnnualParallax | 正视差（角秒）、黄纬（度）、自行（角秒/年）→ 观测点、切平面周年偏移、合成星位、秒差距。圆轨道、小角近似，非精密星历或含噪星表反演 | tests/test_parallax.py；episodes/stellar-distance 观测轨道、极区星像与测距例 |
| scienceframe.domains.astronomy.models | ParallaxSightlines、ParallaxSightlines.segments | 两个三维观测位置和同一目标中心，按半径截断双视线。球体不得重叠，零半径可表示入口瞳中心 | tests/test_parallax.py；episodes/stellar-distance 外景与三角形逐帧截断视线 |
| scienceframe.domains.astronomy.parallax | PolarField.project | 固定朝 +Z 的正立针孔投影，画面向右 +X、向上 −Y，观察点和光源同单位，焦距决定输出单位；须为正深度。非仪器畸变解算 | tests/test_astro_observer.py；episodes/stellar-distance 镜内双星位移，数值与 Blender 透视相机对照；[16:9 同步对照](../episodes/stellar-distance-16x9/REVIEW.md)核对移轴及长焦下的星位投影 |
| scienceframe.domains.astronomy.telescope | SpaceTelescope、pose、show | 原生镜筒、口径、消光环、热控舱、阵列翼。length 正，局部 +Z 光轴，wing 不能与光轴共线，涂层为不透明 PBR 近似，非光学追迹 | tests/test_astro_observer.py 实际导出尺寸、姿态、GL 出图；episodes/stellar-distance 近景及公转预览 |
| scienceframe.domains.astronomy.photospheres | globe、surface_tiles、land_mask | 地球、金星、太阳与恒星的原生多材质球面。地球需经度接缝已切开的经纬度面 shp，最少 64×40；云带、色调、光球纹理为程序化教学示意 | tests/test_astro_observer.py；episodes/stellar-distance 地球近景 928×464、金星示意云层 384×192、日地全景混合预览 |
| scienceframe.domains.astronomy.parallax | fit_positions | 给定黄纬、至少三个历元（年）和两轴星位（角秒），联合求起始位置、自行和带符号的视差。等权、圆轨道，要求满秩；单一季节不可解 | tests/test_astro_distance.py；episodes/stellar-distance 三年 13 次采样、年度差及扣除自行预览 |
| scienceframe.domains.astronomy.photometry | irradiance、luminosity_from_flux、luminosity_distance | 各向同性点光源、消光已校正，光度、辐照度与距离须为同一单位体系下的正有限数。未处理宇宙学红移 | tests/test_astro_distance.py；episodes/stellar-distance 等立体角球面扩展与等光度测距例 |
