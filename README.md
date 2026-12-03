# SCI Figure Skills

liuzhiwei1997 的科研统计作图 skill。主入口为 `skills/sci-figure-studio`。

**主流程：提供一批结果数据 → 生成多种适用候选图及代码 → 用户选择 → 精修。**
每种候选都要对应已实际查看的顶刊论文、图号与子面板，沿用其现成版式；不自由发明新图型。
只学习经核验的中科院大类一区，或大类二区且明确 Top 的期刊。保留用户对点线类表达的禁用要求。

## 数据和代码交付

读取 CSV、Excel 或统计结果表，核对字段、单位、独立样本、分组、配对、缺失及误差含义。
按数据适用性提供候选预览、原文依据、完整可运行代码、绘图数据、统计说明、依赖及重现命令；
一般 3–6 个候选，不强凑不适合的图。选定后才做最终精修。真实数据不自动发布到此仓库。

- [批量数据到候选图协议](skills/sci-figure-studio/references/data-to-gallery.md)
- [Skill 指令](skills/sci-figure-studio/SKILL.md)
- [安装与命令](skills/sci-figure-studio/README.md)
- [用户偏好](skills/sci-figure-studio/references/owner-preferences.json)
- [原文版式目录](skills/sci-figure-studio/references/source-layouts.json)

## 当前起始版式示例

以下只用于说明原文版式复现；均为模拟数据，不是论文结果。目录可继续扩展，不能把用户所有数据硬塞进这三种图。

**Nature Medicine (2021), Fig. 3a：分组柱状图。**
[原文图页](https://www.nature.com/articles/s41591-021-01359-w/figures/3)

![按 Fig.3a 仿制的模拟分组柱状图](skills/sci-figure-studio/assets/previews/01-source-grouped-bars.png)

**Nature Medicine (2026), Fig. 3a–b：横向分组柱状图。**
[原文图页](https://www.nature.com/articles/s41591-025-04042-6/figures/3)

![按 Fig.3a–b 仿制的模拟横向柱状图](skills/sci-figure-studio/assets/previews/02-source-horizontal-bars.png)

**同篇 Fig. 3c–d：混淆矩阵。**

![按 Fig.3c–d 仿制的模拟混淆矩阵](skills/sci-figure-studio/assets/previews/03-source-confusion-matrices.png)

原文形状、布局和视觉编码作为依据；不复制原文数值、p 值、患者图像或研究结论。
字体替代、组别标签、数值与原图的差异记录在各图 caption/manifest，不声称像素级一致。

## 文献库与维护

[检索快照、可下载题录和覆盖缺口](skills/sci-figure-studio/references/corpus/README.md)。
题录收录和图形索引不等于实际读图；按 [维护流程](skills/sci-figure-studio/references/maintenance.md)续检并登记具体来源。
OpenAI API 可在已有密钥安全接入后辅助版式匹配，本轮示例通过本地代码生成，未调用真实 API。
当前验证见 [validation.json](skills/sci-figure-studio/validation.json)。投稿规范需结合目标期刊单独核验。

## 安装与来源

复制整个 `skills/sci-figure-studio` 到 Codex 的 skills 目录。步骤见 skill README。
远端仓库目前仍名为 `nature-skills`，计划名为 `sci-figure-skills`；当前集成缺少仓库改名管理权限。

本仓库从 [Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills) fork 而来。
原有其他 skills、作者署名、[MIT 许可证](LICENSE)与[上游 README](UPSTREAM_README.md)保留。
新增 skill 的许可见其 [LICENSE](skills/sci-figure-studio/LICENSE)。
