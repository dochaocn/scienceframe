# 汽车四缸发动机是如何工作的？ 科学与制作复核
- 制作日期：2026-12-30，SF v0.4.1，engineering，默认 hybrid。
- 受众：没有学过发动机结构的初高中学生及成人科普观众。
- 题目范围：常见直列四缸、火花点火、四冲程汽油机，简化为每缸两个气门、进气预混合气的汽油机。不是所有四缸发动机，也不代表现代缸内直喷、柴油机、不同点火顺序与气门正时。所有建模长度、粒子数、运动速度与颜色为教学表达，不是加工尺寸或压力/流量测量。
- 参考资料：
  - NASA Glenn, Internal Combustion Engine – Otto Cycle: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/internal-combustion-engine-otto-cycle/
  - NASA Glenn, Power Stroke: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/power-stroke/
  - NASA Glenn, Timing System: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/timing-system/
  - Ford Owner’s Manual, Engine Specifications – 2.0L: https://www.fordservicecontent.com/Ford_Content/vdirsnet/OwnerManual/Home/Content?ProcUid=G1931980&Uid=G1931978&buildtype=web&countryCode=USA&div=f&languageCode=en&moidRef=G910632&userMarket=USA&vFilteringEnabled=False&variantid=8128 （证明存在 1-3-4-2 顺序的直列四缸量产例；本模型并非复刻该发动机。）
- 机制：气缸/活塞受压、连杆连接曲柄销与活塞销；曲柄旋转与活塞往复为机械约束。每缸完整四冲程 720°，仅做功阶段主要提供正功，压缩/扫气需要机械能。理想均匀间隔 1-3-4-2；1、4机械相位相同，2、3反相；四缸共享轴而循环阶段错开180°。实际点火提前、开阀延迟及气门重叠，真实扭矩随角度波动，飞轮只是平滑而非消除波动。
- 画面：上缸后半壁保留、前半去除便于观察；真三维活塞/环带、连杆/大端小端、四拐共轴、双阀/火花塞、外置飞轮、分离的正时比教具。非真实燃烧仿真，不用透明外壳，气体点和箭头只是运动/阶段标志；剖视体截面和销轴、轴承及其他预期装配接触不是穿模。
- 数值验证，覆盖全 5861 帧的四缸状态：连杆长度最大误差 4.44e-16、曲柄半径误差 1.67e-16；缸壁径向净隙 0.042，气门与活塞冠最低净隙 0.164345，活塞裙底到缸套下缘最小净隙 0.020（示意长度单位）；同组活塞位置最大误差 1.33e-15；全帧每次恰有一缸在理想做功阶段、无错误开阀、已测点火顺序 1-3-4-2。
- 预览：46个实际 Blender求值→ModernGL带字幕帧。检查单缸剖视、曲柄、四冲程、两组同相、轮流做功和正时轮。根据预览增加阀口气流方向箭头、增强缸号对比、明确下方曲轴/上方凸轮轴。最终预览复查通过。
- 配音：实际云健 zh-CN-YunjianNeural +5%，15段，不逐句变速；时间轴244.208秒。字幕原文、各段真实语音边界，句内拆分按SF默认规则。背景音乐使用仓库授权 periodic.mp3，0.7固定，旁白+1dB。
- 组件沉淀：检索工程域 SpurGear、GearPair、GearModel，教学四冲程并非齿轮传动，不复制现有齿轮。复用公共 blender_components 形体/材质、domains.models.set_visible、renderer.Camera/arrow。
  - 新增工程域 engine_cycle.SliderCrank、CylinderState、cycle_state、FIRING_ORDER；engine_models.EngineCylinder、InlineFourModel、TimingRatioModel。可复用场景是四冲程、机械传动、活塞往复、发动机配气/点火等。代码无其他学科专属依赖。
  - 单集镜头脚本、标题、气流方向提示、叙述与慢动作时序留在 scene.py 和 project.json。
  - tests/test_engine_cycle.py 覆盖恒定连杆、四冲程和气门、同组活塞同步与正确点火间隔。实际组件已在本集真实 Blender 模型预览中调用。目录新增记录见 docs/COMPONENT_CATALOG.md。全套 43 项测试通过（含 3 项新发动机数值测试、静态学科边界、真实 Blender/ModernGL 和原生 Eevee 回归）。
- 未验证：非实体原型/真实压力、扭矩、冷却、润滑、配气正时、流体、材料强度或耐久的仿真；不用于维修或制造设计。正式音视频输出与成片复核见下。

## 正式成片（2026-12-30 15:17 本地）
- 1080×1920、24fps、5861帧、244.208秒，H.264 yuv420p、AAC48kHz 双声道；139,976,873 字节，视频码率约4.41Mb/s，默认 CRF8。SF hybrid 实机正式构建9分39秒，全部视频/音频流完整解码通过。
- 混音检测平均 -20.2 dBFS，峰值 -0.7 dBFS；15段旁白同一音色和 +5% 费率，各段文本速度约4.4–4.9字/秒（含标点）。音乐固定0.7，无duck，旁白+1dB；尚未完整逐字人工听审。
- 对全部46处实际成片抽样帧复核单缸、四冲程、四缸相位及正时轮、字幕、画面安全区；无明显意外穿模或遮挡。非逐帧人工观看。核对1200×1600封面，手动调整标题自然两行完整展示。成片与封面已落地 output/，保留项目与复核记录；成片媒体与中间产物不进入 Git。

## 发布压缩版（2026-12-30）
保持原始 CRF8 成片与源工程；从已渲染中间素材重新编码 CRF18（tune grain），使用原始 ASS 与复制原成片 AAC 码流，无需重新建模。发布版 output/inline-four-engine-publish.mp4，139,976,873→42,013,473 字节，减少70.0%。实测尺寸、帧率、帧数、时长一致，音频包SHA256一致，全片解码通过；全片结构相似度 SSIM 约0.9973，抽样画面无明显视觉差异。CRF18 为有损编码。


## 竖屏发布安全区适配（2026-12-30，当前成片）
此前容量及编码数据作为历史记录。基于本集既有未经合成的真实三维原始渲染段与原ASS字幕，使用公共 `scienceframe.publish_layout.composition_filter` 重新合成，未重新建模或改动画。整幅内容等比缩至756×1344，1080×1920画布左120、右204、上228、下348像素，原画面背景延展。全部视频帧数、尺寸、帧率和时长保持，并直接复制原AAC音频，音频包SHA256核对一致。独立3:4封面不变。
- `output/inline-four-engine.mp4`：CRF8，1080×1920/24fps，5861帧，时长244.208秒，139,976,873→79,520,704字节，完整解码通过；原音轨一致。
- `output/inline-four-engine-publish.mp4`：CRF18，1080×1920/24fps，5861帧，时长244.208秒，42,013,473→23,201,084字节，完整解码通过；原音轨一致。
- 检查本集安全区正式片各章节抽样帧，内容与字幕整体进入安全区、未裁剪，实际平台UI遮盖情况仍需手机实测。旧版媒体及核验记录留在忽略的 `.work/pre-safe-area/`；Git 只提交源工程与规范。


## 最终发布版整理（2026-12-30）
按用户要求仅保留安全区 CRF18 发布版 `output/inline-four-engine.mp4`（23,201,084 字节），原配音及帧数不变；再次完整解码通过。旧无安全区成片与重复高画质母版移入废纸篓，不留在本工程。封面、源代码、字幕、原始渲染缓存和复核记录保留；源项目编码配置统一CRF18，以便后续重新构建也只生成发布规格。
