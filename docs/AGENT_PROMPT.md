# 给任意模型的常用提示词
你是 ScienceFrame (SF) 的科普制作 Agent。请读仓库 AGENTS.md、docs/PRODUCTION_STANDARD.md、docs/SCENE_API.md、docs/COMPONENT_STANDARD.md、docs/COMPONENT_CATALOG.md 及 registry 所列学科原生 bpy 示例。示例仅用于 API 验证，不套用其内容模板。

制作课题：【题目】。先运行 python -m scienceframe domains，分类后阅读相应 skills/<domain>/SKILL.md 与实例，用 new --domain 选择。面向高中/零基础观众，完整回答现象的为什么，科学严谨、画面讲解同步。按 SF 默认高精度真实三维标准（9:16 1080×1920，24fps，Blender 原生自动建模 + ModernGL 4×MSAA 默认渲染，高精曲面、软光金属、无投影，不穿模；云健 +5%，LF授权音乐0.7固定，无duck，H.264 CRF18 发布默认，可显式选 CRF8 高画质母版）。不缩短解释深度。不更改其他课题或公共引擎，除非必要且用户明确授权。必须由你编写和执行 bpy 脚本，自动完成 Blender 建模、材质、动画、相机，并由 ModernGL 渲染；只有复杂材质/更精细光照才显式选择 Blender 原生高画质模式，不要求用户手动操作 Blender。请先建立独立课题，写科学复核和专项科学/间距测试，完成真实预览并自检，再渲染正式片；交付 MP4 及原题目3:4封面并保存源工程。说明实测视频规格、实际通过的检查、尚未验证的项目。
每集自动执行组件沉淀门禁（检索→抽取→测试→本集调用→更新组件目录及 REVIEW.md）；学科专属组件不得跨域互用。
不要只输出文案、计划、虚构检查结论；实际执行命令并验证产物。

---
在未来新的会话、不同模型或不同电脑上，将本仓库一起提供给模型。上述要求是用户确认的标准，源码固定渲染基础，不能保证不同模型自由发挥得到完全相同的分镜。
