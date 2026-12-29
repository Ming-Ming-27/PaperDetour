# PaperDetour

**Discover a useful method before you know what to search for.**  
先从问题出发，寻找别的领域里遇到过同一种困难的研究。等候选论文摆在一起，再让阅读偏好影响顺序。

[每日一读](https://mingzeze.com/paperdetour) · [技术报告](docs/REPORT.zh.md) · [中文使用指南](docs/START_ZH.md) · [方法来源与改动](docs/PRIOR_ART.md) · [Evaluation](docs/EVALUATION.md) · [Agent instructions](SKILL.md)

## 每日检索 · Daily retrieval

[查阅全部检索词、排序词和文献依据](docs/VOCABULARY.zh.md) · [主题源文件](examples/topics.json) · [完整检索说明](docs/DAILY.zh.md) · [运行日志](https://github.com/Ming-Ming-27/PaperDetour/actions/workflows/reading.yml)

**每天先找论文，选读时才看个人反馈。** 在[阅读页](https://mingzeze.com/paperdetour)展开「本期检索范围」，可以看到检索词、各路返回条数、去重结果和 E5 是否启用。卡片的「为什么入选？」解释这篇论文与主题的联系。

| 环节 | 每日版实际执行的工作 |
| --- | --- |
| 扩大候选池 | 近 14 天，按 [14 组领域词与 10 组补充词](examples/topics.json)检索。另查[重点期刊、会议和预印本分类](paperdetour/venues.py)，通过 [PubMed、Semantic Scholar 和 Europe PMC](paperdetour/neighbors.py)寻找相似论文和引用公开样本的新论文。 |
| 选出共享论文 | [综合领域 BM25 与分主题排序](paperdetour/hybrid.py)并行。分主题排序结合词语匹配、[E5](paperdetour/dense.py) 语义相似度、公开样本和来源。预选最多 40 篇，保留最多 20 篇，给三个阅读方向留位，减少近似内容连续出现。 |
| 阅读卡 | 公共任务提供题录和预览。站主打开当期阅读页后，浏览器自动补齐缺失的摘要翻译与导读。主业看证据，同行看可借用的设计，杂谈看有趣的发现。站点私有后端独立部署。 |
| 选读和反馈 | [阅读器](web/app.js)默认显示 10 篇。登录后，浏览器用同题反馈和读者肯定过的论文题名微调顺序。笔记留作回查。 |

中文问题是阅读提示。每日检索使用维护好的英文词组和公开样本，不根据聊天记忆临时推演问题。下方的五问题示例用于本地实验。

## 技术路线图 · Method

![从多路检索、去重与混合排序，到固定候选、阅读导读和个人反馈。](docs/architecture.svg)

[放大路线图](docs/architecture.svg) · [技术报告](docs/REPORT.zh.md) · [评测设计与基线](docs/EVALUATION.md)

**我们想验证的假设**　如果先保留不同解释，等找完论文再考虑读者的偏好，能否在相同的阅读时间里，多发现一种以前不知道、又值得试试的方法？读者过去爱看什么，和一篇论文的证据能支持什么结论，需要分开判断。

## 我们借鉴了什么，改了什么？

| 参考工作 | 借鉴的做法 | PaperDetour 的改动 |
| --- | --- | --- |
| [Idea-Catalyst](https://arxiv.org/abs/2603.12226) 与 [FirstResearch](https://arxiv.org/abs/2607.05682) | 从研究困难拆出问题和可检验的解释 | 本地拆题只给观察和硬约束。问题表由人核对，已有解法也继续找替代路线。 |
| [Same Problem, Different Field](https://arxiv.org/abs/2609.07595) 与 [BM25](https://doi.org/10.1561/1500000019) | 关注不同领域共用的计算结构，以文本相关性检索 | 本地可按原领域、共同问题和方法机制分路查找。每日版保留独立的综合领域匹配，允许论文在没有命中具体问题时进入候选。 |
| [Omakase](https://arxiv.org/abs/2604.08898) 与 [PaperFlow](https://arxiv.org/abs/2606.07454) | 减少已知信息，串起每日阅读与反馈 | 先固定候选，再有限度地调整顺序。分开记录兴趣、预期学习与实际收获，保留探索方向。 |
| [SOLVENT](https://doi.org/10.1145/3274300) 与 [PaperWeaver](https://doi.org/10.1145/3613904.3642196) | 结构化读论文，把新文章与已有知识联系起来 | 把方法和结果与证据边界、复现资源分开。阅读器会提示和旧论文题名的共同词，尚不能据此判断两篇工作的方法是否可以互用。 |

[逐项出处、上游仓库与许可、实际依赖、已测范围和待比较工具](docs/PRIOR_ART.md)　项目自行实现选文逻辑，使用现成的预训练模型和文献接口，另支持三类上游文件导入。没有用读者反馈训练模型。尚未完成与各上游系统的端到端对照，延后偏好能否提高科研收益仍待验证。

## Why a detour?

Imagine you have just learned that image registration means aligning two photos. Slide one street photo sideways by exactly one window. The windows still line up. The only door on the building has moved. **How did the algorithm decide which windows correspond in the first place?**

![Two pairs of street photos. Repeated windows line up in both pairs. Only the pair on the right also aligns the door.](docs/windows.svg)

A [classic survey](https://www.sciencedirect.com/science/article/abs/pii/S0262885603001379) gives the beginner a new search term. Feature matching leads to SIFT and SuperGlue. A detour into audio recognition suggests checking whether several landmarks agree on the same offset. Try `python -m examples.windows` to see exactly where the hand-written connection enters the search.

**Our hypothesis** is that delaying preferences until after retrieval may leave more room for useful, unfamiliar approaches. This example is curated. The effect on research decisions remains untested.

[Read online](https://mingzeze.com/paperdetour) · [Web report](https://mingzeze.com/paperdetour/report) · [Daily metadata](https://github.com/Ming-Ming-27/PaperDetour/blob/daily/feed.json)

## Reading and feedback

Focus on your field, learn a transferable method, or wander into an unexpected field. Feedback changes the order of a fixed set of candidates. A note stays available for later recall. The optional web guide uses the public title and abstract and can include Figure 1 and its caption when available. It receives no personal ratings or notes.

[How to use the reader and where it runs](docs/START_ZH.md#reader) · [What prior systems contributed](docs/PRIOR_ART.md)

## Try it in under a minute

Clone or download the repository. Run from the folder containing this README with **Python 3.10+**. The core uses the standard library. No package installation, account, API key or model download is needed for the demo.

```bash
git clone https://github.com/Ming-Ming-27/PaperDetour.git
cd PaperDetour
python -m paperdetour demo
```

Open the printed path, `.detour/demo/index.html`, in your browser. Use `python3` on systems that require it. Add `--lang en` for English interface labels. The included reading notes are in Chinese. The 15 hand-picked papers contain original short notes and links, with no redistributed abstracts. This is a fixed walkthrough, not today's live feed.

- **Focus** on one paper. **Learn** a transferable method. **Wander** into an unexpected field. The default is ten cards total. Three reading paths do not mean three required deep reads.
- See the method first. Reveal the proposed link and its limits when ready. Leave a one-line note. Separate interest, expected learning and actual learning.
- Save feedback locally and export it. Revisit old material when a new problem appears.

```bash
python -m paperdetour feedback feedback.json --out .detour/demo
python -m paperdetour demo --limit 6
python -m paperdetour revisit "dense correspondence" --out .detour/demo
```

## Start a local experiment with an observation

```bash
python -m paperdetour plan examples/observation.json
```

The offline task in `.detour/plan/task.json` contains only the observation, hard constraints and instructions. Give the task to an independent model session or write a question bank yourself. See [the five sample questions](examples/questions.json). The three search fields are `direct` (domain terms), `problem` (the difficulty without method names), and `mechanism` (an operation used elsewhere). Keep competing explanations alive. Review drafts before they become subscriptions.

For the optional paid path, set `OPENAI_API_KEY` outside the project and add `--send-public` to the plan command. This sends the observation and constraints to OpenAI. Only use approved public inputs. It saves `draft.json` and a usage receipt. The draft does not trigger retrieval.

## Run a local reading pool with live sources

The local `read` command uses your question bank and a persistent pool. The [hosted job](.github/workflows/reading.yml) runs [`paperdetour.webfeed`](paperdetour/webfeed.py) on a fresh public pool, using [topics.json](examples/topics.json), venue searches, paper neighbours, forward citations, BM25 and optional E5 embeddings.

```bash
python -m paperdetour read --questions examples/questions.json --only correspond --sources europepmc arxiv crossref --per-query 5
```

This makes up to nine public searches for the chosen question. Europe PMC covers biomedical records, arXiv covers preprints, and Crossref here is restricted to proceedings articles. Sources can rate-limit, omit abstracts, or provide incomplete coverage. One bounded page per query. The default window is 14 local calendar days. `--since YYYY-MM-DD` and `--until YYYY-MM-DD` override it. Only repeat the command on days you want a refresh. No daemon or scheduled delivery is installed.

Prefer local data? Give `read` one or more of the following options. All paths are read-only inputs. Use a separate `--out` directory for independent projects.

| Option | Accepted data |
| --- | --- |
| `--papers FILE` | JSON array. Only `title` required. Supply stable `id`, `url`, `doi`, `abstract`, `year`, `venue` and `fingerprint` if available. |
| `--paperflow FILE` | PaperFlow SQLite database. Bibliographic fields only. |
| `--fingerprints DIR` | Same Problem, Different Field repository or its data directory. Reads the mechanism without benchmark labels. |
| `--catalyst FILE` | One Idea-Catalyst result JSON. Provisional title lookups only. |
| `--cards FILE` | Checked output of the optional [abstract batch pipeline](docs/START_ZH.md#api). |

The following example runs entirely offline.

```bash
python -m paperdetour read --questions examples/questions.json --papers examples/papers.json --out .detour/local
python -m paperdetour feedback feedback.json --out .detour/local
python -m paperdetour read --questions examples/questions.json --out .detour/local
python -m paperdetour revisit "imperfect detection" --notes --out .detour/local
```

## How the local reader works

1. Merge paper records by ID, DOI, arXiv identifier or normalized title. Preserve retrieval paths. Similar titles and renamed preprints still need inspection.
2. Keep the original text search and two optional expansions. BM25 over titles and abstracts supplies the direct route. Supplied problem descriptions, mechanism text and structural keywords enrich the other routes. Keep searching adjacent fields even when a solution already exists.
3. Freeze the ranked matches before opening any reader feedback. Reserve room for distinct questions, remove explicit reads and shortlist up to 40 items. Preferences, feedback and diminishing returns for repeated questions affect final presentation. Set `--limit`, `--budget` and optionally `--preferences` with a local text file.
4. Keep unselected papers. Explicitly read papers leave daily rotation but remain eligible for `revisit`. Only `revisit --notes` searches notes. Unanswered feedback is neutral.

Inspect `retrieval.json`, `report.json`, `cards.json` and `index.html` under `.detour/daily`. The local pool persists. No automatic purge. A partial source failure writes `fetch.json` and exits with code 2. If all requests fail, the previous digest remains in place. Use a fresh folder for each experimental arm.

## What we can claim

This is **v0.1.0, a research prototype**. You can audit what the ranking saw, hide a proposed analogy and compare candidate sets. The observation or question bank can already contain bias. A reproducible demo does not establish scientific novelty, better reading outcomes or reduced cognitive bias. [Evaluation protocol and limitations](docs/EVALUATION.md).

```bash
python -m unittest discover -s tests -v
```

Keep local inputs and outputs private. The HTML embeds the records displayed. Browser storage is local to the browser and may be unavailable for files. Export before closing. No notes, private libraries or local models are required. No original research data or upstream corpora are included.

Built with ideas from [Idea-Catalyst, Same Problem Different Field, Omakase and PaperFlow](docs/PRIOR_ART.md). This repository includes independent implementations, format adapters and a reader workflow. It does not bundle or execute those projects.
