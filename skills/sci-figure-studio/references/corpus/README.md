# 文献检索与图形学习快照

检索截止：2026-12-02。快照生成时间（UTC）：2026-12-02T16:01:56.715421+00:00。
方法与边界见 [检索协议](../corpus-protocol.md)，每张实际读图的原创分析见
[审查卡片](../figure-lessons.json) 和 [已提炼规则](../learned-design-rules.md)。

| 指标 | 数量 / 状态 |
|---|---:|
| 有分区核验记录的期刊名单 | 146 |
| 补做无主题关键词整刊历史目录的核心期刊 | 21 |
| 已合并完整基础题录（按 PMID 去重，含不同文章类型） | 358,497 |
| 其中 ISSN 与当前合格期刊名单一致 | 357,635 |
| 不同 DOI | 341,588 |
| PubMed 独立枚举的去重编号 | 356,604 |
| 其中尚待补齐基础题录 | 0 |
| PubMed 已完成的日期叶分片 | 94 |
| PubMed 未完成日期分片 | 0 |
| JATS fig 标签索引记录 | 4,250 |
| 本轮索引中已取得原图的记录 | 8 |
| 本轮索引中实际读图并写分析的记录 | 8 |
| 已知 OA/PMCID、尚未请求 JATS 的题录 | 32,133 |

**这些不是“已学习全部论文”的统计。** 题录是候选目录，尚需主题、文章类型和图形价值筛选；
宽主题检索可能命中非医学成像，整刊目录也可能包含社论、信件、勘误等。未匹配 ISSN 的记录
不进入图形学习。初版文献图谱的历史读图记录与本轮索引口径分开，不能直接相加冒称去重总量。

## 下载与复查

- [articles.csv.gz](articles.csv.gz)：题名、DOI/PMID/PMCID、期刊、年份、文章类型、许可与处理状态。
- [figures.csv.gz](figures.csv.gz)：图号、资源标识、来源定位、图注哈希、候选标签和实际查看状态。
- [coverage.json](coverage.json)：精确检索式、来源计数、唯一命中数、完成/错误状态与统计口径。
- [pubmed-identifiers.csv.gz](pubmed-identifiers.csv.gz)：独立检索的全部 PMID 与查询归属。
- [query-membership.csv.gz](query-membership.csv.gz)：Europe PMC 题录与查询归属。
- [query-checkpoints.json](query-checkpoints.json)、[query-partitions.json](query-partitions.json)：恢复游标与分片关系。
- [journal-counts.csv](journal-counts.csv)、[year-counts.csv](year-counts.csv)：来源显示名称和年份分布。
- [retrieval-events.csv.gz](retrieval-events.csv.gz)：历史错误事件；修复后的历史事件仍保留，不代表当前仍失败。

Gzip CSV 可用 Python/pandas 直接读取，或解压后在表格软件中按 DOI、题名、期刊和年份检索。
`journal-counts.csv` 按数据库原样显示名称分组，缩写/全称可能重复，不能拿行数充当不同期刊数。

## 已知缺口与续检

- 当前资格表是可核验子集，尚不等于全部合格期刊。名单注明高校公开表或公共二手交叉核验等
  不同证据层级；没有直接访问已关闭的官方 CAS 订阅数据库。继续核验
  [候选期刊队列](../journal-qualification-queue.json)，未核验前禁止学习其图形。
- Europe PMC 仍有 7 个查询/日期分片保留未解决的错误；父分片与子分片可能同属一个范围，
  不能把这些数字相加当作文献漏检数。详情在 coverage.json；503、超时不能记作完成。
- PubMed 的出版日期与 Europe PMC 首次出版日期定义不同，目录数量变化也可能来自索引更新。
  CSV 的 year 是来源卷期年份，可能晚于首次在线日期；少量 2027 卷期记录已于 2026 在线发表，
  应结合 published 和来源记录复查，不能按卷期年误判截止日期。
  日期叶分片完成仅证明当前来源/检索式被枚举，不证明全球召回率。
- 有 PMCID 不等于开放许可；从 PubMed 补入的 OA 状态保留未知，需后续许可核验。
  提取图注不等于下载原图，更不等于完成视觉学习。候选标签频率受处理顺序影响，不能作流行趋势统计。
- 未连接 Web of Science、Scopus、Embase 或所有封闭出版社历史档案；部分原图返回 403/500/超时，
  已保留待处理状态，不绕过访问限制，不把订阅文献假装已读。
- 原图、全文 XML 和完整图注留在私有缓存，GitHub 只保存题录、定位与原创设计分析。
  尚未通过真实 OpenAI API 批量分析这些图；凭据情况见 ../../validation.json。

按检索协议 restore 后继续处理未完成队列。月检与改进检查已加入此续检任务；
新一轮须报告四阶段的真实增量并保存一致快照，不以题录量替代读图量。
