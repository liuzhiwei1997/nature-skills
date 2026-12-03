# 放疗与医学影像：从原文图形建立设计依据

检索和图像查看日期：2026-12-02。这里记录实际访问范围，不用“看过摘要”代替看过图。
原图只用于阅读设计结构，不随本 skill 重新分发。示例图是原创解析体模和模拟队列，
不包含论文图、患者影像或论文数值。不要把示例效果当作临床或发表质量认证。

**学习范围：只允许中科院大类一区，或大类二区 Top。** 初版下列四篇使用的三个来源期刊
Nature Medicine、Nature Communications、Radiology 在绍兴文理学院图书馆公布的
[2025 中科院大类分区表列](https://lib.usx.edu.cn/info/1904/4774.htm)中均为一区 Top，
对应行 105、100、126。该表是高校公开整理的分区记录，不冒充本项目拥有中科院数据库订阅。
期刊与 DOI 白名单见 journal-policy.json。任何未核验的二区期刊均不得纳入。
分区来源网站不是图形学习来源；仅用于资格核验。

## 系统扩展入口

1.1.0 起的完整检索快照与缺口见 [覆盖报告](corpus/README.md)，逐图的新增原创分析见
[figure-lessons.json](figure-lessons.json) 和 [设计取舍](learned-design-rules.md)。
下列初版案例保留；不能把这几篇或已精读的少量图称为全部文献学习完毕。

## 1. 放疗计划的临床证据链

**McIntosh et al., Nature Medicine (2021)**

[Clinical integration of machine learning for curative-intent radiation treatment of patients with prostate cancer](https://www.nature.com/articles/s41591-021-01359-w)
— DOI: 10.1038/s41591-021-01359-w

实际查看：原图 Fig. 2、3、4（出版社图像资源，1200 px）。
观察：流程/时间、临床选择、病例剂量图与量化证据分层；对照关系在整幅图中保持一致，
病例和总体结论互相解释。借鉴证据层次、病例配准比较与整体布局，不复制旧图的
装饰图标、彩色外框、特定配色或临床结果，也不照搬其诊断曲线。
应用：放疗示例将同一体模的两份计划和差值排成一行；下方以 DVH、靶区覆盖与
患者级器官剂量变化回答三个不同问题。

## 2. 影像分割：定量比较与匹配图像并置

**Ma et al., Nature Communications (2024)**

[Segment anything in medical images](https://www.nature.com/articles/s41467-024-44824-z)
— DOI: 10.1038/s41467-024-44824-z

实际查看：Fig. 3、4 原图；正文及图注。
观察：上方统计分布/对应关系，下方以一致视野展示方法间可见差异；方法身份贯穿面板。
借鉴“病例—群体—外部验证”的阅读链条和匹配视野，允许按任务改变布局方向。
不要求每个新问题都画 podium plot，不复制背景样式或组织轮廓。
应用：分割示例中列表示方法、行表示解析体模情况；下方展示独立模拟队列的
分布、器官/中心差异和体积一致性。

## 3. 临床影像：对应断面与一致性轴

**Kashyap et al., Radiology (2025)**

[Automated Deep Learning–based Detection and Segmentation of Lung Tumors at CT Imaging](https://pubs.rsna.org/doi/10.1148/radiol.233029)
— DOI: 10.1148/radiol.233029

访问范围：出版社摘要、Fig. 3/4 图注；检索工具可访问 Fig. 3 图像链接，
但本地高清图下载返回 HTTP 403，Fig. 4 图像未成功读取。因此没有宣称已完成这两张图的
高清视觉审查。图注确认 Fig. 3 比较临床与模型分割、Fig. 4 以 identity line 比较体积。
应用依据限于这些已核实的比较关系：同断面、相同显示条件、体积 y=x 参考线。
本项目额外使用对数等尺度处理模拟体积跨量级；这是本项目选择，不归因于原文。

## 4. 临床转化：不同证据需要不同面板

**Zhao et al., Nature Medicine (2026)**

[Generative AI-based low-dose digital subtraction angiography for intra-operative radiation dose reduction: a randomized controlled trial](https://www.nature.com/articles/s41591-025-04042-6)
— DOI: 10.1038/s41591-025-04042-6；正式出版日期 2026-01-02（不能按 DOI 中的 2025 猜年份）。

实际查看：Fig. 3 原图（1200 px）与出版社图注/文献信息。
观察：不同问题使用条图、矩阵、图像、点和箱线等表达，面板字母、留白和视觉秩序把
复杂证据组织起来。借鉴这种任务驱动的面板选择，不照搬其研究流程、显著性或结果。

## 从参考到成图的强制步骤

1. 先按中科院一区/二区 Top 门槛核验期刊，再选直接相关的 2–4 篇原始研究；不能只搜“Nature 风”。
2. 打开具体图和图注，记录 DOI、图号、实际访问范围、值得借鉴与不适用的部分。
3. 写 figure contract：每个面板回答的问题、数据来源、独立 n、图型、尺寸/位置与阅读顺序。
4. 先定 evidence hierarchy，再定细节；同一病例的比较必须统一断面、视野、窗宽窗位、
   显示范围、色标、zoom ROI 和物理比例。不同医学模态不能套相同显示参数。
5. 默认交付完整 publication plate。单张散点/折线可作局部证据，不再作为设计水平展示的主样例。
6. 查看原图和最终导出图，逐项比较：阅读路径、信息密度、对齐、文字层级、图例位置、
   图像/统计权重、同一变量的视觉一致性；不以“加了一层颜色”当作改进。
7. 统计与数据诚实优先于模仿。论文的呈现方式不是其方法在当前数据上有效的证明。

## 当前可运行布局研究

2026-12-03：用户禁止点线类表达，下列初版布局说明仅作历史记录，旧函数已禁用。
当前复现入口生成矩阵/无点密度、剂量区间面积/数值表和状态流/构成三张图。

```bash
python scripts/preference_examples.py --out outputs/preference-study
```

- radiotherapy-composite：183 × 146 mm，体模/剂量/差值 + DVH + 配对覆盖 + 95% CI 效应。
- imaging-composite：183 × 157 mm，匹配分割图像 + 队列分布 + 中心/器官差异 + 体积一致性。

模拟队列与体模是不同数据来源，图注明确区分；不把它们拼接成真实临床研究证据。
原始数组、ROI、逐个模拟受试者、DVH 与图注均可复现。不使用任何论文的病人数据。
真实研究应替换为用户提供并有权使用的数据，重新计算全部统计，核验目标期刊。
