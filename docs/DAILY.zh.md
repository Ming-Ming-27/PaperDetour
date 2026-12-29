# 每日版如何找论文

每天的公开检索读取 [11 个主题及出处](../examples/topics.json)。其中有 7 篇综述、2 个基准、1 篇原始研究和 1 份原则文件。它们给出主题依据。表内中文问题是编辑整理的阅读提示，不能据此认为作者认可该提问或推荐优先级。旧的[五问题文件](../examples/questions.json)保留给命令行示例和复算。

## 一篇论文有几种机会进来

| 路径 | 实际运行的程序 | 限制 |
|---|---|---|
| 常规检索 | [11 组领域词与 6 组补充词](../paperdetour/hybrid.py)分别查询 Europe PMC、Crossref 会议题录、arXiv。近 14 天，每次最多取 12 条 | 按来源日期字段筛选。短页会漏文，且各库日期含义不同 |
| 重点来源 | [单独查询期刊、会议和分类](../paperdetour/venues.py)。维护 22 种期刊、9 个会议、3 个 arXiv 分类 | 会议名匹配依赖 Crossref 题录，不保证覆盖会议官网。来源只提供候选和小幅加权 |
| 近邻与引文 | [每天轮换 4 个公共 PMID](../paperdetour/neighbors.py)，调用 [PubMed ELink](https://www.ncbi.nlm.nih.gov/books/NBK25499/)、[Semantic Scholar Recommendations](https://api.semanticscholar.org/api-docs/recommendations) 和 [Europe PMC](https://europepmc.org/RestfulWebService) 的施引检索 | 只收日期符合的结果。调用成功和命中论文分开计算 |
| 传统排序 | [BM25](../paperdetour/core.py) 分开计算综合领域词、主题词、精确词和公开样本文题的匹配度 | 保留综合领域词这一路，即便读者还没有提出具体问题 |
| 语义排序 | [E5-small-v2](https://huggingface.co/intfloat/e5-small-v2) 对比主题与公开样本文题和候选的题名摘要。用掩码平均池化和余弦相似度 | [固定权重与版本](../paperdetour/dense.py)，每篇最多编码 256 个词元。模型不可用时明确标记并保留传统检索 |
| 互补阅读 | 综合分的 70% 来自全局 BM25 的分数与名次，30% 来自各路融合分。预选最多 40 篇，保留最多 20 篇。优先让三个栏目都有机会，在同题文章之间按已选内容的相似度降重 | 这些系数是工程初值，仍需用新答卷验证 |
| 个人样本 | [阅读器](../web/app.js) 在公共候选确定后，使用明确标过兴趣、预期学习或读后收获的论文题名做 TF-IDF 余弦近邻。结合问题反馈，移动幅度受限，未读优先 | 在浏览器执行，未作答不构成负反馈。笔记不作为检索词，不发往外部检索接口 |

这套组合借鉴 PaperFlow 的论文向量匹配和反馈循环、Omakase 的减少重复、基于样例找相似论文及沿引用关系扩展的方法。实际依赖以表中列出的程序为准。完整产品间的效果和成本对照仍待测量。

## 怎么复核一次运行

进入阅读页的「本期检索范围」查看该期主题、请求成功数、去重前后数量和 E5 实际状态。每张卡的「为什么入选」保留命中依据。公共任务只发布题录、预览、命中理由和公共检索配置。历史版不补造日志。

本地离线测试用 `python -B -m unittest discover -s tests -q`。在空白工作目录中按[自动化配置](../.github/workflows/reading.yml)安装依赖后，运行 `python -m paperdetour.webfeed --fetch-encoder` 可复算当天公开检索。联网结果随索引与日期变动。复算固定池时直接将相同候选输入 `webfeed.assemble`，分别启用与关闭向量、样本文题、来源加权。衡量检索要记录新增的唯一论文，再单独报告阅读预算下的标注命中数。
