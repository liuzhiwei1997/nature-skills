# SCI Figure Skills

**liuzhiwei1997 维护的科研作图工具集。** 主 skill 为 `sci-figure-studio`：
先理解数据与研究问题，用 OpenAI API 提出设计方案，再用真实数据和可复现代码出图。
强调投稿规范核验、可编辑文件和统计诚实；按证据选择图型和布局，避免重复套模板。

**文献学习范围限定：中科院大类一区，或大类二区 Top。** 先核验期刊、打开具体图号与图注，
再设计完整 figure。其他期刊和未核验来源不进入学习库。

**用户偏好：以后禁止散点、配对点线、点误差棒、森林图与带点折线。** 当前样例采用矩阵、无点密度、面积、数值区间表和状态流。

![放疗剂量比较：模拟队列](skills/sci-figure-studio/assets/previews/dose-envelopes-density.png)

![影像分割评估：模拟队列](skills/sci-figure-studio/assets/previews/imaging-matrix-density.png)

![毒性状态迁移与完整队列构成](skills/sci-figure-studio/assets/previews/toxicity-state-flows.png)

以上均为原创模拟设计样例，不含论文原图、患者影像或临床研究结果。

> 仓库计划改名为 `sci-figure-skills`。目前远端仍为 `nature-skills`：
> 当前 GitHub 集成无仓库设置管理权限，仓库所有者可在 Settings → General → Repository name 改名。
> 改名不改变 skill 名称或目录；安装时使用 GitHub 显示的实际仓库地址。

## 主入口

- [Skill 指令](skills/sci-figure-studio/SKILL.md)
- [安装、API 与绘图命令](skills/sci-figure-studio/README.md)
- [设计与统计判断](skills/sci-figure-studio/references/design.md)
- [顶刊原文图形图谱](skills/sci-figure-studio/references/literature-atlas.md)
- [系统检索覆盖报告与可下载清单](skills/sci-figure-studio/references/corpus/README.md)
- [实际读图笔记与设计取舍](skills/sci-figure-studio/references/learned-design-rules.md)
- [期刊/DOI 白名单与分区依据](skills/sci-figure-studio/references/journal-policy.json)
- [期刊核验单](skills/sci-figure-studio/references/journal-check.md)
- [GitHub 检索来源](skills/sci-figure-studio/references/sources.md)
- [更新流程](skills/sci-figure-studio/references/maintenance.md)
- [验证记录](skills/sci-figure-studio/validation.json)

## 能力

| 环节 | 行为 |
|---|---|
| 选图 | OpenAI Responses API 生成带理由、备选和待核验项的结构化方案 |
| 数据 | 本地 CSV 校验；保留配对、缺失和标识符；不自动平均或编造统计量 |
| 成图 | 无点密度与热图；矩阵、构成和状态迁移等按研究问题编写代码 |
| 设计 | editorial / clinical / technical 为可调整起点，支持有依据的不同表达 |
| 导出 | PDF、可编辑文本 SVG、PNG、RGB TIFF、灰度预览、图注草稿与 provenance |
| 医学 | 指导患者级统计、ROC/PR、校准、生存、Bland–Altman、DVH 与医学图像检查 |
| 更新 | 月度完整检查与每周机会检查；可靠且验证通过的改进才提交 |

SCI 没有统一作图标准。自动检查不能证明统计有效性或期刊合规。
真实 API 调用需要用户自己的可用密钥；[验证记录](skills/sci-figure-studio/validation.json)
区分本地验证与真实 API 验证，不把合成样例冒充 API 输出或科研结果。

## 安装

将整个 `skills/sci-figure-studio` 目录复制到 Codex 的 skills 目录，重启/刷新后使用。
完整步骤见 [skill README](skills/sci-figure-studio/README.md)。

示例请求：

> 使用 $sci-figure-studio，根据我的患者级 CSV，为目标期刊制作一张比较图。
> 先提出几个合适方案，检查配对、误差定义和单位，输出 PDF/SVG 及检查记录。

## 来源与许可

本仓库从 [Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills) fork 而来。
本次新增的 `sci-figure-studio` 与当前项目首页由 liuzhiwei1997 维护。
原有其他 skills、作者署名、[MIT 许可证](LICENSE)与[上游 README](UPSTREAM_README.md)
均保留，便于追溯；它们不代表全部由当前维护者原创。
新增 skill 的许可见其 [LICENSE](skills/sci-figure-studio/LICENSE)。
