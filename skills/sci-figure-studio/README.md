# SCI Figure Studio

**1.2.0：按用户要求禁用散点、配对点线、点误差棒、森林图与带点折线。** 当前展示采用矩阵、无点密度、面积、数值区间表和状态流。

这是可安装的 Codex skill，也包含可独立运行的 Python CLI。
默认只在本地读取数据；`plan` 和文献构图命令在明确允许后各向 OpenAI 发起一次请求。

主工作流为“阅读合格期刊原文图 → 设计完整多面板 figure”。
**只学习经核验的中科院大类一区，或大类二区 Top 期刊**；不使用 JCR Q1、影响因子
或出版社品牌替代分区证据，未核验期刊排除。[文献图谱](references/literature-atlas.md)
和[白名单](references/journal-policy.json)记录原文、图号、版本与实际访问范围。

## 系统检索经验库

现已增加 [检索与学习协议](references/corpus-protocol.md)、可断点续跑的 Europe PMC/PubMed
检索器和[已精读图形的设计规则](references/learned-design-rules.md)。
逐篇题录、图形定位与实际查看状态保存在 `references/corpus/` 的可检索压缩 CSV 与覆盖报告中。
这些候选记录还需主题筛选；没有访问或未实际看图的部分不计为完成学习。
检索器的 source registry 是有依据的可核验子集，仍需扩展，不能冒充所有合格期刊全集。

![放疗剂量区间面积与分布布局研究](assets/previews/dose-envelopes-density.png)

![多中心影像分割的原创模拟数据布局研究](assets/previews/imaging-matrix-density.png)

上图使用模拟队列，不是患者影像、临床证据或真实 API 输出。

## 用文献指导多面板构图（首选）

先看具体图和图注，确认来源期刊符合门槛，记录 DOI、图号和可借鉴/不可借鉴的部分。
用户已有密钥接入后运行：

```bash
python scripts/literature_design.py \
  --brief '为放疗剂量预测研究设计完整figure：同一患者CT和剂量对照、DVH、患者级配对效应。先列数据需求，不编造结果。' \
  --reference-notes references/literature-atlas.md \
  --allow-reference-upload --out outputs/figure-contract.json
```

可以成对传入 `--reference-image path/to/public-figure.png --reference-doi DOI`，
最多四张有权用于参考的公开图。DOI 必须在已核验期刊/文献白名单中；否则拒绝上传。
模型须支持图像输入和 Structured Outputs；确认笔记/图片/brief 不含私密患者资料。
不传图时仅按笔记提方案，输出应如实写 notes-only。
输出为 figure contract，不是自动完成的投稿图；据此审查并编写最终绘图代码。

复现本页完整布局研究：

```bash
python scripts/preference_examples.py --out outputs/preference-study
```

导出 PDF/SVG/400 dpi RGB TIFF/PNG、区间数值表、状态计数、图注和 manifest。
模拟源数据在 examples/review-data；本轮未调用真实 OpenAI API。
布局和统计层次可参考；真实数据、结果和期刊参数须重新核验。
当前基础 CLI 允许无点密度分布和热图；paired/scatter/trend 旧方案会被拒绝。

## 安装 skill

在自己的电脑上 clone 本仓库，然后复制整个目录（不要只复制 SKILL.md）：

```bash
mkdir -p ~/.codex/skills
cp -R skills/sci-figure-studio ~/.codex/skills/
```

重启或刷新 Codex 后，用 `$sci-figure-studio` 或自然语言调用。
本 skill 独立于原来的 `nature-figure`；明确使用新名称即可。
更新时拉取本仓库，再复制整个目录；保留自己的输出和项目环境。

## Python 环境

从本 skill 目录运行下列命令。Python 3.11+：

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

requirements.txt 是已验证的直接依赖快照，不能替代项目完整 lock 文件。
如果原项目环境已有这些依赖，可用该环境的 Python。

## 接入用户已有 API 密钥

通过运行环境的 Secret 管理器注入 `OPENAI_API_KEY`，例如 Codex Cloud 的环境设置。
设置 `OPENAI_MODEL` 为该项目可用、支持 Structured Outputs 的模型 ID，或用 `--model`。
不要在聊天、命令行参数、截图、代码或 GitHub 文件中填写密钥。
CLI 不读取 .env 文件，也不会创建密钥；使用运行环境注入的变量。

[OpenAI Platform](https://platform.openai.com/home) 是管理入口；
程序实际调用 `https://api.openai.com/v1/responses`，使用 `text.format` JSON schema。
`store=false` 不是零保留或完全匿名化保证；按账户数据政策处理敏感数据。

## 用自己的数据

1. 从数据中移除患者身份信息。独立样本/配对关系使用匿名 ID。
2. 在本地查看 schema/count 结果，并核对单位和研究目标。
3. 允许上传汇总后生成方案，再审阅和渲染。

```bash
python scripts/figure_studio.py profile data.csv --out outputs/profile.json
python scripts/figure_studio.py plan data.csv \
  --brief '比较同一患者治疗前后指标；condition=时间点，response=指标，subject=匿名患者ID。单位为mm；pre早于post。先关注个体变化。期刊尚未确定。' \
  --allow-summary-upload --out outputs/plan.json
python scripts/figure_studio.py render data.csv outputs/plan.json \
  --design 0 --width-mm 89 --height-mm 65 --dpi 600 \
  --out outputs/figure-v1
```

先查看 `plan.json` 中的 designs、rationale、review_flags。`--design 0` 为第一个方案。
如模型提出不适合数据的图型，本地校验会拒绝；修订问题描述或人工审阅方案，不自动凑数。
渲染参数只是通用草稿默认值，应按期刊要求覆盖。
修改数据后，重新生成/核验方案；输入哈希不一致会停止渲染。

CSV 按 UTF-8 读取；空字段为缺失，保留 `0001` ID 与文字类别 `NA`。
数值列按方案严格转换；无穷大、缺失类别/ID、重复键、缺失配对均不能静默处理。
趋势图保留显式 NaN 为断点；完全不存在的时间点需要先在项目脚本中补为明确缺失，
CLI 无法从缺席的行推断采样计划。散点和分布的缺失值在记录中列出。
热图默认顺序色标 cividis；有有意义的零中心/周期结构时使用专门脚本设置适当映射。

API 只接收列名、类型、numeric-compatible 标记、行数、非空/缺失数、唯一值数和 brief。
不会上传逐行数据、数值统计量或类别取值；列名和 brief 仍需去标识。
numeric-compatible 不代表变量语义是连续值；数字 ID 应在 brief 中说明。
一个 `plan` 命令最多一次请求，无自动重试。API 产生的费用计入用户 Platform 账户。

## 文件与审查

输出目录必须是新的或空目录；不覆盖已有图。
包含 `figure.pdf/.svg/.png/.tiff`、`figure-grayscale.png`、`source-data.csv`、
`design.json`、图注/alt text 草稿和 `manifest.json`。
PDF 保留物理尺寸、TrueType 嵌入；SVG 保留可编辑文本但不嵌入字体。
TIFF 为 RGB LZW。项目间字号与字体应保持一致；中文图可指定已安装 CJK 字体：
`--font-family 'Noto Sans CJK SC'`。缺少字体时不静默替代；缺字进入检查记录。

机器检查包括画布外文本、绘图警告和 PDF 尺寸，仍需打开最终图检查遮挡、图例、
色觉可区分性、数据含义、统计、期刊和 AI 使用披露。CLI 总是保留这些人工审查为 pending；
机器无警告并不等于投稿通过。`source-data.csv` 可能含匿名 ID；输出不会自动公开。

## 无网络合成示例

```bash
python scripts/demo.py --out outputs/synthetic-demo
```

生成无点密度与热图两种明确标有 SYNTHETIC DEMO 的图。示例方案为手写测试夹具，**没有调用 API**。
可用于检查安装、导出、字体与不同设计路径，不是研究数据。

## 自动维护

[维护流程](references/maintenance.md) 说明评估准则。定时任务由 Codex automation 执行，
不依赖 GitHub Actions Secret。每月整体检查；每周机会检查发现可靠改进即可更新。
任务若遇到访问/凭据问题须真实报告，不能保证任何未来第三方服务始终可用。
