# 人类是怎么测出恒星距离的？

面向第一次接触视差的观众，SF 天文。依据已确认的连续样片制作长片。

## 组件检索与分工

- 公共层复用 blender_components、materials、domains.models、hybrid_backend、production、publish_layout 处理网格、材质、刚体变换、导出、配音、合成和安全区。原生 bpy 建模，混合渲染。
- 学科层复用 astronomy.KeplerOrbit，使用 parallax.AnnualParallax 和 PolarField、models.ParallaxSightlines、telescope.SpaceTelescope、photospheres.globe。OrbitModel 的基本球体不足以区分大洲及云带，保留轨道求解，另做地貌与光球。
- 新增候选为天球坐标的五参数求解、光度及辐照度换算。望远镜、地貌、光球和视差建模已用于连续样片，长片再验。
- 课堂铅笔、窗户、假设的探测器板尺度、镜头编排、光束分块、轨迹取样和折叠演示留在本集。它们的细节针对本片机位及例题。

## 定稿与复核范围

2026-12-31，制作与画面复核由 Codex 执行。长片版本 `dff7a93cd8a9adb5`，题目、时间码、逐段旁白和画面证据见 [分镜稿](STORYBOARD.md)。本期先完成 29.125 秒连续样片，699 帧。样片工程记录了确认继续制作的结果。长片单独生成 38 个解说段落和片头，根据长片内的实际语音重新排定停顿及镜头，未剪入旧课片。

| 片中位置 | 要核实的机制 | 复核结论与前提 |
|---|---|---|
| 00:01–00:36 | 观测者向右，近物相对远景向左 | 以窗框平面为参考，取相同眼距和焦距。两次换眼的笔尖相对位移由 185.31 降至 47.83 个原画像素。笔和楼的大小及眼距为示意值。 |
| 00:36–01:19 | 圆轨道、观测方向与视差 | 取轨道半径 1 au，参考历元位于 −X，季度位于 −Y，半年位于 +X。外景金线从望远镜口径中心指向目标，镜筒轴保持平行。镜内右为 +X，上为 −Y，视轴 +Z。三维光源投影为 (fΔX/ΔZ, −fΔY/ΔZ)。上方观测图与下方轨道模型共用历元，各自有独立尺度。白色星群代表远方固定参考方向。金色和蓝色作辨认色。 |
| 01:10–01:19 | 换方向后周年轨迹为何变扁 | 理想圆轨道、小角条件下，椭圆半长轴 p，半短轴 p×abs(sin β)。依次看黄纬 +90°、+28°、0°，切换时取相同轨道相位。三个示意目标的距离相同。 |
| 01:19–01:39 | 已知基线怎样得到 | 静止反射面的一程距离约为 cΔt/2，假设传播期间行星位置不变。实测还需考虑时延、反射面、行星半径、台站和行星运动，结合相对轨道求长度尺度。金星示意轨道半径 0.723 au，周期取 0.723 的 3/2 次方年，初相为演示选取。现代 au 已定义为 149 597 870 700 米。 |
| 01:39–02:47 | 为什么除以二 | 暂时排除自行。横向基线是轨道直径 2 au，且垂直于太阳到目标的方向。三角形顶角等于两条观测方向夹角。沿中线翻转左侧几何轮廓后重合，底各 1 au，高均为日星距离 d，所以总角差为 2p。翻转的是辅助轮廓，地球和恒星保持原位。随后更换对称观测日期，仍看黄极。任意两次曝光通常不满足此条件。 |
| 02:36–03:45 | 从像元到距离 | tan p = 1 au / d。p 很小时 tan p ≈ p，仅此近似用弧度。1° = 3600″，1 pc = (648000/π) au ≈ 3.26156 光年，按儒略年 365.25 日换算。对齐背景并扣除自身运动后，4 像素 × 0.05″/像素 = 0.20″，p = 0.10″。d(pc) ≈ 1/p(″) = 10，约 32.6 光年。模型正切反算为 0.099999999999992″。板尺度是假设值。 |
| 03:45–04:29 | 自行与周年视差 | 三年按季度采样，含首末共 13 次。拟合两轴初始位置、两轴匀速自行、一个视差。示例得到向右 0.06″/年、另一轴约零、视差 0.10″。同相位相减可见自行，只有每年同一天的观测不能单独确定视差。固定参照方向扣掉漂移，13 个点回到 4 个季节位置，连续重放呈圆。真实处理使用星历、误差模型和更多校正。 |
| 04:29–04:47 | 反演精度 | 固定假设视差不确定度 0.01″，对比 0.10″ 和 0.01″，信噪比分别为 10、1。散点是按同一尺度画出的误差示意，没有把单次位置噪声当成真实任务的视差精度。低信噪比下需结合误差分布与先验信息。 |
| 04:47–05:50 | 由视差校准变星 | 各向同性、消光已校正，平均光度 L = 4πd²F，F 为完整周期的平均辐照度。相同立体角的球面片半径从 2.94 升至 5.88 个模型单位，面积为原来的 4 倍。相同光度下，辐照度为四分之一意味着距离是两倍。比较同类、同波段的造父变星，实际标定还需考虑金属丰度和拥挤等。光球、受光板亮度和白点用于说明，不能从色值还原光度。 |

### 科学与素材依据

- [ESA，Charting the heavens with Gaia](https://blogs.esa.int/rocketscience/2013/06/19/charting-the-heavens-with-gaia/) 对照双眼实验、半年基线与总角差。[F. Mignard，Astronomical distance scales in the Gaia era，第 3 节](https://ned.ipac.caltech.edu/level5/March19/Mignard/Mignard3.html) 对照周年椭圆、黄纬和退化情形。
- [NASA，Basics of Space Flight 第一章](https://science.nasa.gov/learn/basics-of-space-flight/chapter1-1/) 说明金星雷达回波与太阳系距离标定。[JPL 表 1](https://ssd.jpl.nasa.gov/planets/approx_pos.html) 给出金星轨道半长轴近似值。[NASA 金星资料](https://science.nasa.gov/venus/venus-facts/) 用于云层表现。
- [JPL 天文常数](https://ssd.jpl.nasa.gov/astro_par.html)、[IAU 2015 B2 注 4](https://www.iau.org/static/resolutions/IAU2015_English.pdf#page=5) 和 [ESA，Cosmic distances](https://www.esa.int/nb/articles/about-us/directorates/science/gaia/cosmic-distances) 对照天文单位、秒差距与光年。
- [ESA，Gaia 常见问题](https://www.esa.int/ga/articles/about-us/directorates/science/frequently-asked-questions-about-gaia) 对照位置、自行、视差联合解算。[Luri 等，2018，A&A 616 A9，§3.2–4](https://arxiv.org/pdf/1804.09376) 讨论视差取倒数的局限。
- [NASA，亮度与距离](https://imagine.gsfc.nasa.gov/features/yba/M31_velocity/lightcurve/more.html)、[造父变星的周光关系](https://science.nasa.gov/photojournal/cepheids-as-cosmology-tools/) 与 [Hubble 和 Gaia 的标定实例](https://science.nasa.gov/missions/hubble/hubble-and-gaia-team-up-to-fuel-cosmic-conundrum/) 对照定量关系和实际应用。
- 地球海陆来自 [Natural Earth 1:110m Land](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/) 的[公有领域矢量数据](https://www.naturalearthdata.com/about/terms-of-use/)。云、冰、地貌颜色、金星云带、恒星光球和日珥为程序化外观，未使用实测天图。配乐采用仓库中已授权的 [periodic.mp3](../../assets/music/README.md)，依据资产说明核过文件摘要。

## 模型与组件验收

- 由 [scene.py](scene.py) 调度七组布景。[observatory.py](observatory.py) 调用天文模块中的 SpaceTelescope、globe、PolarField.project 和 ParallaxSightlines.segments。[workshop.py](workshop.py) 调用轨道、视线及新增的金星云层。望远镜镜筒和安装环为 128 段旋转面，倒角 8 段，双翼、遮光环、物镜和热控舱不共用单块外壳。地球近景 928×464，日地远景分别 348×174 和 352×176，金星 384×192。星像由三维亮核与衰减光晕近似表示。
- [astrometry.py](astrometry.py) 使用 [parallax.fit_positions](../../scienceframe/domains/astronomy/parallax.py) 求解曝光数据，三维星位校正使用拟合结果。[photometry.py](../../scienceframe/domains/astronomy/photometry.py) 的 irradiance、luminosity_from_flux 和 luminosity_distance 在本集用来复算标定与反推。参数和局限已写入 [组件目录](../../docs/COMPONENT_CATALOG.md) 的天文段。
- 沿用中断前在 SF 公共导出器加入的刚性网格显式缓存。只复用同一批次内标记为静态的网格，逐帧读相机、物体矩阵和材质。动态对照测试核对开、关两种路径的实际 RGB。预览 115 帧实际导出 452 个独立网格分组，正式分为 18 批。公共着色器、字幕、安全区与混音管线按 SF 原流程运行。
- 组件测试见 tests 下的 test_astro_observer.py、test_parallax.py、test_astro_distance.py、test_immutable_export.py 及 test_component_boundaries.py。常规套件共 68 项，64 项通过、4 项按环境跳过。开启 SCIENCEFRAME_TEST_HYBRID=1 后 68 项全部通过，含真实 Blender 求值、ModernGL 出图及跨学科依赖检查。本集 validate 的 23 项均通过。

## 画面、运动与音频复核

1. 先检查已确认样片的安全区合成与连续位移，再看完整讲稿与长片。初次长片的三角形正面停留过长，探测器复制像元的倒角不统一，自行消除会引入整组平移。修订后增加基线形成、侧向翻折、换季和球面片连续扩展，统一求值后再复制像元，保留零历元固定。补上金星云层和轨迹缺口，雷达往返采用单个脉冲。完成 prepare、validate、preview，逐章审看安全区后重新构建。
2. [导出矩阵检查](output/camera-check.json) 覆盖 8,406 帧。望远镜与地球轴向间距下界约 0.462 个场景单位。金线起点与口径中心、方向与目标中心的最大误差低于 0.000001。镜内星像投影最大差 0.000086 个原画像素。探测器实测间隔 4.00000004 个像元。折叠轮廓最大误差低于 0.000001 个场景单位。两片受光面的面积比为 4。地球、金星与太阳、笔尖与窗、受光器与光球的专项检查最小净距下界 0.626。视线与天体的示意相接、翻折后的轮廓重合、同季曝光点重合均为预期关系。
3. [成片逐帧检查](output/motion-audit.json) 在 315 个镜内重放帧上从压缩成片提取星像亮核。前半年地球向右约 462 像素，金色星像向左 296.79 像素，蓝星像向左 118.72 像素，幅度比 2.49985。这里的金色目标是示例恒星。回到年初时两星误差分别约 0.029 和 0.065 像素，预测与实测亮核最大差 0.210 像素。受检公转镜头日地投影净距保守下界 12.1 像素。报告中的帧差计数只作大面积变化筛查，小脉冲、细线、亮边移动可低于阈值。
4. 检阅 [成片分镜抽帧](output/final-contact.jpg) 共 115 帧，并加查地球绕行、双星复位、基线形成、轮廓翻转、季度位置回退、球面受光片等连续采样。字幕和标注与主要物体分开。安全框左 120、上 228、宽 756、高 1344，右留 204、底留 348。整个画幅只应用一次安全区，封面独立渲染。没有发现关键模型越过安全框或可见的非预期穿模。
5. 全部 38 段旁白分段核听，抽听成片中的观测、测距和光度段。云健 zh-CN-YunjianNeural，统一 +5%。38 个 WAV 与总旁白逐样本匹配，未逐段变速。69 条 SRT 的文字和每组首尾时间均核对，字幕段内仍按字数分配时间。旁白增益 +1 dB，授权配乐 0.7，不启用闪避。24 个时间窗从 AAC 估算出配乐增益 0.692–0.699，包含有损压缩与总线限幅的影响。音频样本峰值 −0.46 dBFS。详见 [交付检查](output/delivery-check.json)。
6. [成片验证](output/verification.json) 确认 1080×1920，24 fps，8,406 帧，350.25 秒，H.264 yuv420p，CRF18、tune grain、gradfun 1.4:32，视频均码率 1.011 Mb/s，AAC 48 kHz 双声道约 168 kb/s。视频和音频时长相同，完整解码成功。封面 1200×1600，完整题目，无顶标及页脚。另将第 1214 帧导出为可编辑静态 Blender 检查文件，重新载入后有 354 个对象，完整动画以 Python 为准。

## 边界与未验证项

模型压缩天文空间、放大天体和视差角，省略自转、台站视差、光行差、星际光行时修正、多体摄动等。照明用中性棚拍，不能据明暗判断天体昼夜。仪器是定向观测平台示意，未模拟实际卫星轨道、镜像与光学畸变。所有示例数值为教学设定。画面采用分镜及连续帧抽查，未做逐帧人工回放、逐字强制对齐、所有网格任意面片的相交穷举或手机发布平台实机检测。
