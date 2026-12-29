# PaperDetour

**Discover a useful method before you know what to search for.**  
先从问题出发，寻找别的领域里遇到过同一种困难的研究。等候选论文摆在一起，再让阅读偏好影响顺序。

[每日一读](https://mingzeze.com/paperdetour) · [技术报告](docs/REPORT.zh.md) · [中文使用指南](docs/START_ZH.md) · [方法来源与改动](docs/PRIOR_ART.md) · [Evaluation](docs/EVALUATION.md) · [Agent instructions](SKILL.md)

## 每日检索 · Daily retrieval

[当前 11 个主题、英文词与依据](examples/topics.json) · [完整检索说明](docs/DAILY.zh.md) · [运行日志](https://github.com/Ming-Ming-27/PaperDetour/actions/workflows/reading.yml)

公开每日版并行收集主题检索、重点来源、相似论文和施引论文。综合 BM25 与 E5 排序，浏览器在选读时才加入个人反馈。下方五问题示例用于复现实验。

## 技术路线图 · Method

![从观察和约束出发，按领域、共同问题和方法机制三路检索。固定候选之后，反馈只调整阅读顺序，导读回到原文找依据。](docs/architecture.svg)

[放大路线图](docs/architecture.svg) · [技术报告](docs/REPORT.zh.md) · [评测设计与基线](docs/EVALUATION.md)

**我们想验证的假设**　如果先保留不同解释，等找完论文再考虑读者的偏好，能否在相同的阅读时间里，多发现一种以前不知道、又值得试试的方法？读者过去爱看什么，和一篇论文的证据能支持什么结论，需要分开判断。

## 我们借鉴了什么，改了什么？

| 参考工作 | 借鉴的做法 | PaperDetour 的改动 |
| --- | --- | --- |
| [Idea-Catalyst](https://arxiv.org/abs/2603.12226) 与 [FirstResearch](https://arxiv.org/abs/2607.05682) | 从研究困难拆出问题和可检验的解释 | 只给拆题阶段观察和硬约束。问题表由人核对，已有解法也继续找替代路线。 |
| [Same Problem, Different Field](https://arxiv.org/abs/2609.07595) 与 [BM25](https://doi.org/10.1561/1500000019) | 关注不同领域共用的计算结构，以文本相关性检索 | 原领域、共同问题和方法机制分路检索。保留直接检索作为对照，每篇可追溯到具体命中路径。 |
| [Omakase](https://arxiv.org/abs/2604.08898) 与 [PaperFlow](https://arxiv.org/abs/2606.07454) | 减少已知信息，串起每日阅读与反馈 | 先固定候选，再有限度地调整顺序。分开记录兴趣、预期学习与实际收获，保留探索方向。 |
| [SOLVENT](https://doi.org/10.1145/3274300) 与 [PaperWeaver](https://doi.org/10.1145/3613904.3642196) | 结构化读论文，把新文章与已有知识联系起来 | 把方法和结果与证据边界、复现资源分开。可写一句再读线索并主动回查。自动关联旧论文仍待实现。 |

[逐项出处、上游仓库与许可、实际依赖、已测范围和待比较工具](docs/PRIOR_ART.md)　上表描述设计与实现差异。当前代码独立实现 BM25 并兼容三类外部输出文件。我们没有运行所有上游系统的完整流程，也没有证明延后偏好能提高科研收益。

## Why a detour?

Imagine you have just learned that image registration means aligning two photos. Slide one street photo sideways by exactly one window. The windows still line up. The only door on the building has moved. **How did the algorithm decide which windows correspond in the first place?**

![Two pairs of street photos. Repeated windows line up in both pairs. Only the pair on the right also aligns the door.](docs/windows.svg)

A [classic survey](https://www.sciencedirect.com/science/article/abs/pii/S0262885603001379) gives the beginner a new search term. Feature matching leads to SIFT and SuperGlue. A detour into audio recognition suggests checking whether several landmarks agree on the same offset. Try `python -m examples.windows` to see exactly where the hand-written connection enters the search.

**Our hypothesis** is that delaying preferences until after retrieval may leave more room for useful, unfamiliar approaches. This example is curated. The effect on research decisions remains untested.

[Read online](https://mingzeze.com/paperdetour) · [Web report](https://mingzeze.com/paperdetour/report) · [Daily metadata](https://github.com/Ming-Ming-27/PaperDetour/blob/daily/feed.json)

## Reading and feedback

Focus on your field, learn a transferable method, or wander into an unexpected field. Feedback changes the order of a fixed set of candidates. A note stays available for later recall. A guide draws on the paper's title and abstract, without the reader's ratings or notes.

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

## Start with an observation

```bash
python -m paperdetour plan examples/observation.json
```

The offline task in `.detour/plan/task.json` contains only the observation, hard constraints and instructions. Give the task to an independent model session or write a question bank yourself. See [the five sample questions](examples/questions.json). The three search fields are `direct` (domain terms), `problem` (the difficulty without method names), and `mechanism` (an operation used elsewhere). Keep competing explanations alive. Review drafts before they become subscriptions.

Optional paid path: set `OPENAI_API_KEY` outside the project and add `--send-public` to the plan command. This sends the observation and constraints to OpenAI. Only use approved public inputs. It saves `draft.json` and a usage receipt. The draft does not trigger retrieval.

## Run a real reading pool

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

Example, entirely offline:

```bash
python -m paperdetour read --questions examples/questions.json --papers examples/papers.json --out .detour/local
python -m paperdetour feedback feedback.json --out .detour/local
python -m paperdetour read --questions examples/questions.json --out .detour/local
python -m paperdetour revisit "imperfect detection" --notes --out .detour/local
```

## How it works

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
