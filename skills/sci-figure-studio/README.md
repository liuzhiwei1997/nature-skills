# SCI Figure Studio — 使用说明

## 用户要的工作流

**批量结果数据 → 多种适用的统计候选图 → 用户选择 → 精修；每张图同时提供完整代码。**
只模仿已实际查看的中科院大类一区/二区 Top 论文中的具体统计面板，不自由创造版式。
配对点线、散点叠加、点误差棒/森林和带点折线等禁用要求继续有效。

详见 [批量数据与代码交付协议](references/data-to-gallery.md)。
收到数据后先检查文件与统计结构；不要求用户先把数据硬改成固定模板。
通常提供 3–6 个适用候选，不强凑数量。每个候选附原文 DOI/图号、适用理由、差异、
完整分析/绘图脚本、绘图数据、依赖、运行命令、图注及 PDF/SVG/PNG；选定后再精修。
Python 为默认语言，用户指定 R 时沿用 R。真实数据与结果默认只在任务输出中交付，不自动提交 GitHub。

## 现有版式目录与示例

[source-layouts.json](references/source-layouts.json) 是起始来源目录，不是只允许三种图的永久上限。
新数据需要其他图型时，先找合格期刊的真实原图，实际查看后登记并扩充目录。

- 分组柱状：Nature Medicine 2021，DOI 10.1038/s41591-021-01359-w，Fig.3a。
- 横向分组柱状：Nature Medicine 2026，DOI 10.1038/s41591-025-04042-6，Fig.3a–b。
- 混淆矩阵：同篇 Fig.3c–d。

查看 [当前图例](../../README.md)、[用户偏好](references/owner-preferences.json)和 [期刊/文献资格](references/journal-policy.json)。
这些图仅使用模拟数据；没有复制论文数值或研究结论。已知版式偏离写在 caption/manifest。

## 安装

复制整个目录到 Codex 的 skills 路径，例如 `~/.codex/skills/sci-figure-studio`，刷新或重启。
独立运行示例前，在自己的环境安装依赖：

```bash
python -m pip install -r requirements.txt
python scripts/source_layout_examples.py --out outputs/source-layout-study
```

输出目录需为空或新建。导出 PDF、保留文字的 SVG、400 dpi PNG/RGB TIFF、原始模拟数据、
计算汇总、图注与 provenance；不要把模拟样例当作用户真实研究分析。
每批真实数据的脚本应随实际图一并交付，不依赖助手未交付的私有目录。

## OpenAI API

用户已选择复用已有密钥；安全检查 `OPENAI_API_KEY`，不要求聊天明文、不自行新建密钥。
管理页面不是密钥，不能凭页面链接读取已有密钥。密钥不可用时继续独立的本地工作，
不声称真实 API 调用。本轮示例 API 调用次数为 0。

可用时，先实际看参考图，再用官方 `https://api.openai.com/v1/responses` 做版式匹配：

```bash
python scripts/literature_design.py \
  --brief '根据已查看的具体论文统计面板，为我的结果数据匹配适用版式；不要创造新图。' \
  --reference-notes references/source-layouts.json \
  --model "$OPENAI_MODEL" \
  --allow-reference-upload --out outputs/source-contract.json
```

模型必须是用户项目可用、支持 Structured Outputs 的模型。可显式提供有权参考的原文图和对应 DOI；
只有笔记时访问范围必须写 notes-only。输出为待核查契约，不能执行模型返回的任意代码。
统计计算和最终数值由本地可审查代码产生；不把私密患者数据混进参考笔记/图片。

## 已停用入口

旧的无文献来源 `figure_studio.py plan/render`、`demo.py`、`publication_examples.py` 和
自由组合的 `preference_examples.py` 画廊已停止推荐/运行。底层数据完整性与传输测试仍保留。
`figure_studio.py profile` 可用于本地字段/计数检查，不代替真正的数据语义审查。

## 检查与文献维护

```bash
python -m unittest discover -s tests -v
```

检查数据语义、独立 n、缺失、配对、误差定义、原文版式对应、字体/尺寸/分辨率和可编辑文本。
没有目标期刊时只交候选稿，不宣称投稿达标。
文献库见 [覆盖报告](references/corpus/README.md)，恢复与续检见 [检索协议](references/corpus-protocol.md)。
检索命中、图形索引、原图获取和实际视觉学习分开报告；维护时优先遵循最新用户偏好。
