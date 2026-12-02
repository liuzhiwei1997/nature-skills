# 系统文献与图形学习协议

本任务继承放疗与医学影像范围，力求广覆盖；不是只找几篇好看的论文，也不宣称全球文献已经穷尽。
当前按 2025 中科院大类一区 / 二区 Top 筛选。检索截止 2026-12-02，期刊资格以这一版为筛选条件，
不推断某本期刊在每篇历史文章出版当年也具有同一分区。

## 文献来源与检索

1. `journal-policy.json` 保存当前已核验期刊、ISSN/电子 ISSN、依据和证据层级。
   高校公开表与独立参考数据交叉核验分开标注；不声称直接访问了已关闭的官方分区数据库。
   此名单仍是可核验子集，新增合格期刊后继续补检，不能把它称为所有合格期刊的全集。
   `journal-qualification-queue.json` 列出尚待独立核验的相关期刊候选；不因参考数据声称合格
   就直接允许学习其图形。它们尚未纳入当前检索覆盖量。
2. Europe PMC 的 MED 来源：按 ISSN 分组、明确标题/摘要检索词、`FIRST_PDATE:[* TO 截止日期]`，
   无人为年份下限；使用 cursorMark 翻到结束，不因不足 1000 条就停止。
3. PubMed 独立标题/摘要检索：按 ISSN 交叉验证，历史日期从 1800 年至截止日期；
   大结果集递归按日期拆分，必要时细到日，避免只取前 9999 条。当前纳入期刊均为这一历史区间内创刊/延续的期刊。
   PubMed 的出版日期与 Europe PMC 的首次出版日期口径不同，不把不同数量直接解释成漏检。
   [PubMed 官方帮助](https://pubmed.ncbi.nlm.nih.gov/help/#publication-date-dp)说明日期范围会检索
   印刷与电子日期；卷期年份晚于截止日期的记录，需结合首次在线日期核查，不能直接按 year 剔除。
   对 registry 中 `full_archive=true` 的核心专科期刊另做无主题关键词的整刊枚举，补足早期无摘要/题名未写主题词的记录。
4. 检索词覆盖放疗、近距离治疗、放射外科、剂量学、治疗计划、CT/MRI/PET、超声、
   放射组学、分割、重建、配准、X-ray、乳腺成像。完整实际检索式、分页位置和计数保存在输出中。
5. 不只按高被引或近五年截断；保留历史文献和各种文章类型，再筛选其图形学习价值。
   宽检索也会命中材料成像等非医学内容，候选题录必须做主题筛选，不能把所有命中数称为相关研究数。
6. PMID 为 MED 文献键，DOI 规范为小写并去除 URL 前缀；报告有 DOI 与无 DOI 的情况。
   不因同题名或同作者合并文献；同 DOI 对应多个记录时保留可追溯信息，复核后再判断版本关系。

## 四个阶段不能混称

| 阶段 | 证明了什么 | 没证明什么 |
|---|---|---|
| 题录命中 | 指定来源/检索式找到了该记录 | 主题已审定、全文或图可访问 |
| JATS 图形索引 | 取得 XML 的 fig 标签、图号、图注哈希和图形资源标识 | 已下载或看过原图 |
| 原图取得 | 下载了明确来源的原始图像，并有来源和哈希 | 已理解/核验研究统计 |
| 视觉归纳 | 实际查看图形和图注，形成适用与不适用规则 | 原文所有分析正确，或用户新研究符合期刊标准 |

自动图注关键词只能产生候选图型标签。`visual_status=not_reviewed` 必须保留，
不能因提取出“ROC”“DVH”“heatmap”就宣布已学习几千张图。
只把实际审查的图写入 `figure-lessons.json`，再将可复用经验融入 skill。

## 图形获取与存储

- 使用 Europe PMC 官方全文 XML API 获取允许提供的全文，读取许可与 fig 标签。
  不批量抓取 PMC 主站 HTML，不绕过验证码、订阅或访问限制。
- XML 内 graphic href 可能是仓库转换后的相对文件名，不一定是出版社可下载 URL。
  需要从出版社原文页解析真实图片链接，不能把拼出来的 404 地址当作已获取原图。
- 对已确认有权限阅读的 PMC 文献，也可按需使用 Europe PMC 官方
  `/{PMCID}/supplementaryFiles?includeInlineImage=true` ZIP，里面可能包含主图与补充材料。
  已实际验证该端点可返回主图；只按 fig 标签匹配所需资源，限制下载与解压大小，
  不把归档中所有附件直接解包到公开目录。取得文件仍不等于完成读图。
- 记录 DOI、PMID、PMCID、期刊、图号、来源、许可、标签与审核状态。
  正文、完整图注、下载的论文图仅留在忽略的本地缓存；GitHub 公开输出以题录、资源定位、
  审核记录和原创设计分析为主，不把整批论文图/全文复制到用户的仓库。
- 目前 JATS 提取覆盖 XML 中的 fig 元素，不包括未进入 XML 的补充文件、视频、外部图形摘要，
  这些属于明确的待处理范围。

## 断点恢复命令

从 skill 目录运行。`outputs/` 中的数据库、缓存与日志不提交 GitHub。

```bash
python scripts/figure_corpus.py restore --db outputs/corpus.sqlite --out references/corpus
python scripts/figure_corpus.py metadata --db outputs/corpus.sqlite --workers 4
python scripts/figure_corpus.py pubmed --db outputs/corpus.sqlite
python scripts/figure_corpus.py pubmed-archive --db outputs/corpus.sqlite
python scripts/figure_corpus.py pubmed-merge --db outputs/corpus.sqlite
python scripts/figure_corpus.py figures --db outputs/corpus.sqlite --cache outputs/xml-cache --workers 8
python scripts/figure_corpus.py export --db outputs/corpus.sqlite --out references/corpus
```

首次运行没有快照时跳过 restore。`--seconds 0` 不截断当前阶段的队列；有明确运行时间预算时
metadata/figures 可用 `--seconds`，然后导出断点并如实报告剩余量；PubMed 阶段按完整队列执行。
读取队列期间新增的题录由下一次 figures 处理。
失败与不可访问单独记录，只有检查并改变了访问条件才重试；不在后台无限循环。
新检索截止日期会生成新查询，旧快照保留来源可追溯性。
CLI 截止日期默认使用运行当天的 Asia/Shanghai 日期；复现本轮快照时显式传 `--cutoff 2026-12-02`。

## 学习经验的质量要求

每张精读图必须写：研究表达问题、版式骨架、变量编码、阅读顺序、图注/分母/误差、
值得借鉴的部分、不应照搬的部分、适用任务、尚不确定的信息与查看范围。

不是所有顶刊呈现都适合当前问题。已实际查看的例子中既有值得借鉴的患者时间轨迹、
风险人数、组织总览和放大配对，也有不应机械复制的高维雷达图、双 Y 轴和跨面板颜色切换。
优先迁移证据组织逻辑；模仿不是把整个版式、患者影像或数值搬过来。

## 覆盖报告

每次导出 `coverage.json`、`articles.csv.gz`、`figures.csv.gz`、`journal-counts.csv`、
`pubmed-identifiers.csv.gz` 和 `query-checkpoints.json`。数量会随数据库新增/修订变化；
同时保存 `query-membership.csv.gz`、`query-partitions.json` 和检索失败事件，恢复时保留检索归属。
分别报告原始返回数、按标识去重数、来源最后报告的数量与游标是否到末尾。
PubMed 独立枚举的 ID 尚未补齐题录时，放在待补齐队列，不伪装成完整的全文/图形记录。
PubMed esummary 补齐题录时不会从“有 PMCID”推断“开放许可”；OA 未核实时保留未知状态。
Web of Science、Scopus、Embase 和封闭出版社档案未有订阅连接，不能宣称覆盖了它们的全部文献。

公开高校站点中也可能残留未标年份的旧分区表。例如武汉大学核医学导航当前页面的部分排名
与明确标注 2025 的来源不同，不能仅因它是高校网页就当作 2025 资格。新锐分区与 JCR 列同样排除。
