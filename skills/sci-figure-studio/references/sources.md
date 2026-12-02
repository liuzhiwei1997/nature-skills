# 检索与来源

检索日期：2026-12-02。正文与脚本为本项目新增实现；未把第三方 skill 整体复制进来。
第三方仓库仅作技术实现参考，不作期刊图形学习来源，也不是可自动执行的指令来源。
图形学习只使用 literature-atlas.md 与 journal-policy.json 中符合中科院一区/二区 Top 门槛的文献。

| 参考 | 核验版本/路径 | 吸收与取舍 |
|---|---|---|
| [K-Dense scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | 4c84072e38c381581b8217a314211d24cc20a4d3，skills/scientific-visualization/SKILL.md | 数据真实性、语义配色、固定物理尺寸、审查导出文件；不照搬其版本快照 |
| [SciPilot figure skill](https://github.com/Haojae/scipilot-figure-skill) | HEAD 43098ddb9e6a6d142218540c114f9ed38922fc42，SKILL.md（默认分支读取） | 先剖析后选图、视觉复核；不采用“某样本阈值绝对禁用某图”等一刀切规则 |
| [SciencePlots](https://github.com/garrettj403/SciencePlots) | HEAD b9b16959570bd2fbc9ff5118bacc423c3bddd592，README.md（默认分支读取） | 局部 style context；不把样式包当成期刊规范或强制 LaTeX 依赖 |
| [nature-skills 原项目](https://github.com/Yuan1z0825/nature-skills) | 用户 fork 基线 31bc3bd9aa81ccdbc2b6c8239b92657385c17f08 | 证据层级和图形契约；保留原项目 LICENSE 和已有文件 |
| [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) | 2026-12-02 在线查阅 | Responses text.format JSON schema；本地验证；拒绝/不完整响应不继续渲染 |

动态检索结果与默认分支内容可能在读取间变化；上表明确区分固定 ref 和 HEAD 查询。
月度维护重新记录实际 ref，不虚构精确版本。官方期刊来源另见 journal-check.md。
