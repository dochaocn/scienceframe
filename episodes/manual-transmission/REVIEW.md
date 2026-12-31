# 汽车手动变速箱是如何工作的？ 科学与制作复核
- 日期：2026-12-30；SF v0.4.1；engineering；默认 hybrid 1080×1920/24fps。
- 受众：初高中及零基础观众。采用两轴、两组示例前进挡的常啮合原理模型，另展示摩擦离合器与惰轮倒挡。真实手动变速箱可有三轴、多个同步器、斜齿轮、不同倒挡和挡位布局，省略壳体、拨叉内部细节、弹簧和具体液压机构。不用于车辆设计/维修、强度、加工、摩擦热或安全认证。
- 参考资料：
  - Brigham Young University–Idaho, Introduction to Drivetrains: https://books.byui.edu/auto_366_textbook/automotive_drivetrai
  - Brigham Young University–Idaho, Manual & Dual Clutch Transmissions: https://books.byui.edu/auto_366_textbook/manual__dual_clutch_transmissions
  - MIT 2.972, How a Manual Transmission Works: https://web.mit.edu/2.972/www/reports/manual_transmission/manual_transmission.html
  - Universitat Politècnica de Catalunya, Synchronization processes and synchronizer mechanisms in manual transmissions: https://upcommons.upc.edu/server/api/core/bitstreams/f044f664-b95c-41e3-b715-5e885395d2ed/content
- 物理与结构：同模数外啮合齿轮节圆切向速度相等，角速度带符号比为负齿数反比。示意低档 20→40（输出速率 1/2，理想无损转矩2倍），高档36→24（输出速率1.5，理想转矩2/3），并非任一具体车的挡位参数。同一输入速度比较，效率忽略仅用于能量关系。两对齿轮常啮合，输出轴的齿轮有真实内孔并与轴有间隙，空挡以车静止示意，非空挡输出一定静止的普遍规律。选挡由与轴同速的花键毂、可轴移的接合套锁住某一从动齿轮；同步环通过摩擦使目标齿轮及轴转速匹配，阻挡机构的实物键/弹簧细节未模拟。同步速度通过连续积分示意，不模拟实际摩擦动力学。同步完成前接合套不越过接合齿边界；同步后校验配对角度、速度。离合器三片模型以轴向分离/重新夹紧示意发动机侧与变速箱输入轴可不同速，并非操作指导。倒挡惰轮使两次外啮合反向，比较同一布局前进挡的一次反向；实际某些变速箱使用不同机构。
- 数据：5178帧全轴时间检查。两档中心距误差4.44e-16，50个齿轮啮合样本无意外重叠，轴/孔径向间隙0.015、同步前最小轴向净隙0.005、花键匹配径向间隙0.045（示意单位）；已接合角度误差3.55e-15、速率误差0、同步后相对速率差0，提前接合0次。连接/摩擦的有意接触允许，非实际加工公差。
- 动画与预览：40个实际 Blender→ModernGL 预览帧，固定机位为主，近景仅展示输出轴及同步器。原生 Blender 模型、精细齿面、金属材质、轴承座、齿轮组、滑动套剖面、离合器和倒挡惰轮，全程非PPT。实际预览修订：提高整体框架留白与同步器剖视开口、降低特写机位；刚性齿轮原生 evaluated 网格预先冻结修改器，保留 Blender 真实拓扑与连续法线以提升逐帧渲染速度。
- 语音/配乐：13段云健 zh-CN-YunjianNeural +5%，真实文本时间轴 215.750秒；固定0.7授权配乐，+1dB旁白，无duck。句内字幕仍随SF默认字数比例拆分。
- 组件沉淀：检索已有工程 SpurGear、GearPair、GearModel 和齿轮轮廓碰撞函数；全部复用，不重写齿轮学建模与传动比。复用通用 Blender 形体、材质和可见性。
  - 新增 transmission.TransmissionState、steady_state、upshift_state、speed_mismatch，工程专属运动学。
  - 新增 transmission_models.bored_spur_gear、FreeGearModel、SynchronizerModel、ConstantMeshModel、FrictionClutchModel、ReverseIdlerModel，分别作为真实孔齿轮、自由齿轮、花键接合、常啮合、多片机械连接和倒挡教学组件；仅工程学科使用。冻结刚性网格为本模块内辅助函数，避免修改公共引擎。
  - 新课题调用这些组件，专属相机、章节及时间轴保留 scene.py / project.json；目录更新 docs/COMPONENT_CATALOG.md。3项专项测试位于 tests/test_manual_transmission.py，真实建模及全帧检查由本集验证。完整 46 项测试（包括新变速箱专项、五学科隔离及实际 Blender/ModernGL/Eevee）全部通过。
- 正式输出规格和最终复核见下。

## 正式成片（2026-12-30 15:47 本地）
- 1080×1920、24fps、5178帧、215.750秒、H.264 yuv420p/AAC48kHz双声道，202,848,049字节，视频码率约7.35Mb/s。实际 SF hybrid 构建11分43秒，所有音视频流完整解码通过。
- 抽查40个实际成片帧，常啮合、套筒、离合器分离、同步特写及倒挡画面均清楚，未见明显意外穿模、裁切和标题字幕遮挡。3:4封面为1200×1600，调整完整题目的自然分行。
- 混合音轨平均 -20.1dBFS、峰值 -1.8dBFS；实际云健+5%合成，尚未人工逐字听审或逐帧观看。保留源码、字幕、时间轴、旁白、复核报告和成片；成片媒体与中间产物不进入 Git。

## 发布压缩版（2026-12-30）
保持原始 CRF8 成片与源工程；从已渲染中间素材重新编码 CRF18（tune grain），使用原始 ASS 与复制原成片 AAC 码流，无需重新建模。发布版 output/manual-transmission-publish.mp4，202,848,049→59,858,942 字节，减少70.5%。实测尺寸、帧率、帧数、时长一致，音频包SHA256一致，全片解码通过；全片结构相似度 SSIM 0.997126，抽样画面无明显视觉差异。CRF18 为有损编码。


## 竖屏发布安全区适配（2026-12-30，当前成片）
此前容量及编码数据作为历史记录。基于本集既有未经合成的真实三维原始渲染段与原ASS字幕，使用公共 `scienceframe.publish_layout.composition_filter` 重新合成，未重新建模或改动画。整幅内容等比缩至756×1344，1080×1920画布左120、右204、上228、下348像素，原画面背景延展。全部视频帧数、尺寸、帧率和时长保持，并直接复制原AAC音频，音频包SHA256核对一致。独立3:4封面不变。
- `output/manual-transmission.mp4`：CRF8，1080×1920/24fps，5178帧，时长215.750秒，202,848,049→119,765,430字节，完整解码通过；原音轨一致。
- `output/manual-transmission-publish.mp4`：CRF18，1080×1920/24fps，5178帧，时长215.750秒，59,858,942→34,244,670字节，完整解码通过；原音轨一致。
- 检查本集安全区正式片各章节抽样帧，内容与字幕整体进入安全区、未裁剪，实际平台UI遮盖情况仍需手机实测。旧版媒体及核验记录留在忽略的 `.work/pre-safe-area/`；Git 只提交源工程与规范。


## 最终发布版整理（2026-12-30）
按用户要求仅保留安全区 CRF18 发布版 `output/manual-transmission.mp4`（34,244,670 字节），原配音及帧数不变；再次完整解码通过。旧无安全区成片与重复高画质母版移入废纸篓，不留在本工程。封面、源代码、字幕、原始渲染缓存和复核记录保留；源项目编码配置统一CRF18，以便后续重新构建也只生成发布规格。
