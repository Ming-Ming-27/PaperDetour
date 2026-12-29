# PaperDetour 借鉴了哪些工作，改了哪些步骤？

[技术路线图](architecture.svg) · [技术报告](REPORT.zh.md) · [评测方案](EVALUATION.md) · [使用指南](START_ZH.md)

**先问“还可能有哪些解释”，再问“我今天想读哪篇”。** 我们想检验，给定相同的检索和阅读预算，延后使用偏好能否帮读者发现原本不会搜索、又能改变研究判断的方法。下面的“改动”描述实现差异。它们能带来多少收益，仍需独立对照。

## 已接入的每日版

公开每日版使用[11 个主题及来源](../examples/topics.json)，并行查询领域词、重点来源、相似论文和施引论文。BM25 独立检索标题与摘要，E5 对比主题和样本文题。首期的 5 个问题保留为本地实验示例。查阅[每日检索详情、算法和限制](DAILY.zh.md)。

## 对照路线图阅读

编号对应图中的来源。**格式兼容**指能读取上游导出文件，**设计参考**指借鉴思路，**算法实现**指本项目实际执行了该算法。三者都不代表运行过对方的整套系统。

| 编号与来源 | 上游值得借鉴的做法 | PaperDetour 的取舍与改动 | 当前边界 |
| --- | --- | --- | --- |
| [1] [Idea-Catalyst](https://arxiv.org/html/2603.12226v1) | 把目标拆成具体困难，先查本领域进展，再去其他领域寻找可迁移方案 | 保留原领域、共同问题和方法机制三组检索词。即使已有可用解法，也允许继续找替代路线 | 设计参考、格式兼容。日常检索读取审核过的问题表，不自动运行整套跨学科推理 |
| [2] [Same Problem, Different Field](https://arxiv.org/html/2609.07595v2) | 去掉学科和方法专名，比较不同论文解决问题时用到的计算结构 | 原词检索保留题名和摘要作对照。另两路能利用已有的问题、机制和结构描述 | 设计参考、格式兼容。只有题名时，程序无法凭空补出机制 |
| [3] [PaperFlow](https://arxiv.org/abs/2606.07454) | 把每日推荐、阅读和反馈连成循环，持续更新研究画像 | 先固定检索结果，选读时才使用反馈。分开记录兴趣、预期学习价值和读后收获。漏答保持中性 | 设计参考、格式兼容。使用有上限的排序调整，未复现长期画像推断与兴趣漂移模型 |
| [4] [Omakase](https://arxiv.org/html/2604.08898v1) | 根据项目进展推断信息需求，减少与已知计划、先前建议重复的内容 | 读者直接维护问题表。预选尽量覆盖不同问题，同一问题在一批中反复出现时，后续论文优先级递减 | 设计参考。问题相同只能粗略代理知识重复，系统没有自动判断读者已放弃哪些计划 |
| [5] [SOLVENT](https://doi.org/10.1145/3274300) | 分开标注背景、目的、机制、发现，帮助寻找跨学科类比 | 用四项组织导读。证据、适用边界与复现资源另列，让读者区分有启发的思路和已有验证 | 设计参考。没有实现四组向量检索，四项写得完整也不等于找到了新论文 |
| [6] [PaperWeaver](https://doi.org/10.1145/3613904.3642196) | 把新推荐的论文和读者已收藏的论文放在一起解释 | 允许留下一句“以后遇到什么情况再读”，本地回查时可选择检索旧笔记 | 设计参考。当前需要主动查询，自动找出相关旧论文并逐篇比较仍待实现 |
| [7] [FirstResearch](https://arxiv.org/abs/2607.05682) | 在行动前写清假设、可证伪条件和最小验证实验，使问题形成过程可检查 | 拆题输入只取观察和硬约束，提示模型考虑竞争解释和能改变判断的对照。草稿经人审核后才成为检索问题 | 设计参考。只借鉴问题形成环节，没有实现完整的研究问题证书或实验执行器 |
| [8] [BM25](https://doi.org/10.1561/1500000019) | 用词频、词的区分度和文档长度计算可解释的相关性 | 每个问题分别跑三路 BM25，保留命中路径，并结合名次、相对分数和检索词覆盖度融合 | 算法实现。只能匹配已有文本，术语差异仍会导致漏检 |

## 三处可以直接检查的改动

**1. 让读者看到额外命中究竟从哪里来。** [拆题程序](../paperdetour/independent.py)与[问题草稿](../paperdetour/planning.py)分离观察、约束和偏好。[三路检索](../paperdetour/core.py)在相同语料上分别比较原词、扩词和补充结构描述。合并重复记录后仍保留来源与命中路径。多词查询若只命中一个词，该路贡献再乘 0.35。名次融合借鉴了 [Cormack、Clarke 与 Büttcher 的倒数排名融合](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf)，另加权重和覆盖度，参数仍需验证。

**2. 把“能找到”和“会先读”分开。** [本地流程](../paperdetour/__main__.py)先写出检索排名，随后才读入已读记录与偏好。[共享选文](../paperdetour/webfeed.py)不读个人历史，跨期降低上期靠前条目的优先级。默认预选最多 40 篇，保留最多 20 张共享卡。[阅读端](../web/app.js)在固定候选中微调默认 10 张卡的次序，为主业精读、同行学习、轻松杂谈留位。用户不感兴趣却学到东西时，两项信号会分别计入。人工编写的问题表本身仍可能有偏差。

**3. 让读者可以质疑推荐理由。** [批量制卡](../paperdetour/card_batch.py)要求把关键发现和摘要原句一起返回。程序检查引文能否在输入中找到，读者还要核对比较对象、结论与适用范围。AI 提出的审稿问题应有明确标记。个人笔记不进入论文事实提取，读者可以独立判断这项工作是否值得迁移。

## 阅读卡怎样落地

[双语阅读样例](https://mingzeze.com/paperdetour?issue=2026-12-30)依照 [5] 的四个维度写研究概览，另列适用边界。预览、原始摘要、中文译文分开显示。读者可以回到原图核对方法，遇到多子图时保留整图链接。只把核实到的仓库和数据地址列为复现入口。公开仓库分发[前端](../web/app.js)，私人翻译数据、模型凭据与个人记录均不随仓库分发。

首期 20 篇均核实了来源摘要，14 篇找到带编号的图 1。这里包含单独整理和 PDF 核对。后续自动流程的覆盖率与读者收益需要另测。

## 实际使用的工具与数据来源

| 环节 | 工具及代码 | 使用范围 |
| --- | --- | --- |
| 获取文献 | [Europe PMC](https://europepmc.org/RestfulWebService)、[Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)、[arXiv](https://info.arxiv.org/help/api/user-manual.html) · [实现](../paperdetour/sources.py) | 查询生物医学文献、会议论文元数据与预印本。按标识符和规范化标题合并。来源缺失的摘要需要另行核查 |
| 公开预览翻译 | [OPUS-MT 英中模型](https://huggingface.co/Xenova/opus-mt-en-zh)、[Transformers.js](https://github.com/huggingface/transformers.js) · [翻译脚本](../scripts/translate_titles.mjs) | 在[每日任务](../.github/workflows/reading.yml)中翻译题名及符合条件的摘要短句。短句只作预览 |
| 可选模型调用 | [OpenAI Responses](https://developers.openai.com/api/docs/guides/text/)、[Batch](https://developers.openai.com/api/docs/guides/batch/) · [问题草稿](../paperdetour/planning.py)与[批量制卡](../paperdetour/card_batch.py) | 按需提交经过确认可外发的材料。批量制卡从题名和摘要提取信息，不能代表完成了全文评审 |

## 上游文件、代码与署名

[只读导入器](../paperdetour/adapters.py)和[格式测试](../tests/test_adapters.py)只处理使用者提供的文件，不启动原程序，不调用其服务。此仓库未打包下列研究系统的源代码、提示词文件或基准数据集。导入权限与再分发权限需要分别核对。

- **[1] Kargupta 等，Idea-Catalyst，论文第 3.2–3.4 节。** [作者仓库](https://github.com/pkargupta/idea_catalyst)的 [save_results](https://github.com/pkargupta/idea_catalyst/blob/main/inspiration_pred.py) 输出可交给 `catalyst(path)`。只提取本领域和跨领域证据中的题名，跳过项目问题、片段、排序、判断和标准答案。临时标识和 Semantic Scholar 搜索链接只供查找。未核实到上游软件许可证，读取逻辑独立编写。
- **[2] Eryk Kulikowski，Same Problem, Different Field。** `fingerprints(path)` 接受[复现仓库](https://github.com/ErykKul/same-problem-different-field)根目录、`data/` 或 `manifest.jsonl`。按编号把元数据与 `skeletons_faceted_haiku/<id>.md` 中的 `MECHANISM` 行对应，不读取学科、方法族或角色标签。上游[代码为 Apache-2.0](https://github.com/ErykKul/same-problem-different-field/blob/main/LICENSE)，[衍生数据为 CC BY 4.0](https://github.com/ErykKul/same-problem-different-field/blob/main/LICENSE-DATA)。分享衍生数据时保留署名，第三方文本沿用各自条款。
- **[3] Wang 等，PaperFlow。** [作者仓库](https://github.com/OpenRaiser/PaperFlow)采用 [MIT 许可](https://github.com/OpenRaiser/PaperFlow/blob/main/LICENSE)。`paperflow(path)` 只读打开 `data/paperflow.db`，从 [papers 表](https://github.com/OpenRaiser/PaperFlow/blob/main/skills/storage-helper/scripts/db_ops.py)取题名、DOI、arXiv ID、发表日期、摘要和来源。跳过缺少可识别 DOI 或 arXiv ID 的记录，不读画像和行为日志。标识符本身无法证明正式发表。
- **[4] Siangliulue 等，Omakase，论文第 4 节与附录 C。** 依据论文中的项目需求推断和去重设计。未核实到作者发布的对应软件与许可证，未集成其代码。
- **[5] Chan 等，SOLVENT，[作者版论文](https://joelchan.me/assets/pdf/2018-cscw-schema-highlighter.pdf)。[6] Lee 等，PaperWeaver，[作者版论文](https://arxiv.org/abs/2403.02939)。[7] Yufeng Wang，FirstResearch。** 这些文献用于界定阅读、回顾和拆题的设计来源。
- **[8] Robertson 与 Zaragoza，The Probabilistic Relevance Framework。** 本项目使用 Python 标准库实现 BM25，取 `k1 = 1.5`、`b = 0.75`。本地演示无需下载向量模型。

## 还应当和哪些工具比较？

以下项目提供了有价值的对照思路，均未接入当前每日推荐流程。

| 工具 | 它擅长回答的问题 | 比较时应看什么 |
| --- | --- | --- |
| [Zotero arXiv Daily](https://github.com/TideDra/zotero-arxiv-daily) | 新预印本与我的收藏有多相似？ | 在同一天的预印本中，问题检索能否补回收藏相似度漏掉的论文？ |
| [ResearchRabbit](https://learn.researchrabbit.ai/en/articles/12454456-what-is-researchrabbit-and-how-does-it-use-the-citation-network) | 从种子论文沿引用网络能发现什么？ | 分开看有引用联系和缺少联系的有效发现 |
| [Scholar Inbox](https://aclanthology.org/2025.acl-demo.30/) | 个人评分能否改善每日推荐？ | 分别比较读前兴趣与读后收获，控制历史标签数量 |
| [ASReview](https://asreview.nl/ai/) | 有限标注能否更快找到符合标准的文献？ | 在相同的阅读与标注预算下，记录找回的相关论文和遗漏 |
| [K-Dense Literature Review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/literature-review/SKILL.md) | 多源检索、去重与证据整理能否复查？ | 逐篇核对来源、重复记录、引文与原文的对应关系 |
| [Microsoft ResearchStudio · Scoop Check](https://github.com/microsoft/ResearchStudio/blob/main/ResearchStudio-Idea/skills/scoop_check/SKILL.md) | 针对一项明确的创新主张，是否已有相同或相近的工作？ | 在立项或发布前独立查新。重合程度不能代替科学有效性验证 |

## 已有证据与尚未证明的收益

**上游结果。** 文献 [2] 表 2 在 109 篇论文、18 个方法族的人工基准上比较 5,812 个跨领域论文对，其中 210 对属于相同方法族。使用 TF-IDF 时，摘要、机制描述、完整结构指纹的平均精确率分别为 0.222、0.513、0.557。这个指标衡量论文对排序，不能换算成十张卡有几张值得读。

**本项目结果。** [离线样例](EVALUATION.md)中，原词、扩词、扩词加人工结构描述分别命中 8、11、15 篇。样例只有 15 篇，摘要为空，也没有独立相关性判断。数字说明哪些输入改变了匹配，无法估计真实召回增益。早期曾在固定候选池试用 PaperFlow 的部分排序逻辑，未复现完整的长期反馈循环。该试验未随本仓库分发，不据此宣称优于 PaperFlow。

**下一步。** 固定文献截止日、候选池、查询次数、费用与阅读预算。分别改变问题拆解和偏好介入时机，盲评前 40 篇的已知证据覆盖、前 10 篇的陌生有效方法、错误类比、被挤掉的主业论文。隔一段时间再核对读者是否实际采用某项方法或改变实验决策。完整设计见[评测方案](EVALUATION.md)。
