# PaperDetour

**Discover a useful method before you know what to search for.**  
先从问题出发，寻找别的领域里遇到过同一种困难的研究。等候选论文摆在一起，再让阅读偏好影响顺序。

[每日一读](https://mingzeze.com/paperdetour) · [技术报告](docs/REPORT.zh.md) · [中文使用指南](docs/START_ZH.md) · [Prior work](docs/PRIOR_ART.md) · [Evaluation](docs/EVALUATION.md) · [Agent instructions](SKILL.md)

## 技术路线图 · System architecture

![PaperDetour 从共享问题表、云端检索、翻译、网站同步到私人导读、反馈和效果验证](docs/architecture.svg)

[查看完整路线图](docs/architecture.svg) · [按步骤读技术报告](docs/REPORT.zh.md) · [复现实验与基线](docs/EVALUATION.md)

| 每日任务 | 在哪里运行 | 做什么 |
| --- | --- | --- |
| 发现和预选 | GitHub Actions | 定时查询三个来源，去重后按三组词做 BM25 排序。个人阅读记录不参与检索。 |
| 公开制卡 | GitHub 托管运行器 | OPUS-MT 翻译题名和可用的摘要短句。每日最多 20 张，缺证据时只给检索线索。 |
| 每日选读 | [个人网站](https://mingzeze.com/paperdetour) | 默认 10 张，三个阅读方向。关掉个人电脑不影响云端任务。 |
| 私人导读 | 网站服务端 | 只接受已核验的站主请求。用 GPT-6.2 Sol 单篇或按当前列表处理最多 10 张卡，核对摘要证据，跨日复用。 |
| 读后反馈 | 站点私人数据库 | 站主可以跨设备检索、修订和导出记录。评分只在选文之后影响排序。 |
| 实验与维护 | 独立的 Python 工具 | 复现基线、比较消融、更新科研问题表。对话是可选的讨论工具。 |

## Why a detour?

Imagine you have just learned that image registration means aligning two photos. Slide one street photo sideways by exactly one window. The windows still line up. The only door on the building has moved. **How did the algorithm decide which windows correspond in the first place?**

![Two pairs of street photos. Repeated windows line up in both pairs. Only the pair on the right also aligns the door.](docs/windows.svg)

A [classic survey](https://www.sciencedirect.com/science/article/abs/pii/S0262885603001379) gives the beginner a new search term. Feature matching leads to SIFT and SuperGlue. A detour into audio recognition suggests checking whether several landmarks agree on the same offset. Try `python -m examples.windows` to see exactly where the hand-written connection enters the search.

**Our hypothesis** is that delaying preferences until after retrieval may leave more room for useful, unfamiliar approaches. This example is curated. The effect on research decisions remains untested.

[Read online](https://mingzeze.com/paperdetour) · [Web report](https://mingzeze.com/paperdetour/report) · [Daily metadata](https://github.com/Ming-Ming-27/PaperDetour/blob/daily/feed.json)

## Daily workflow

![Three BM25 routes run before any personal ranking. Read privately and keep feedback out of public search.](docs/workflow.svg)

The hosted reader uses a shared public question bank. A GitHub-hosted runner translates titles with [OPUS-MT](https://huggingface.co/Xenova/opus-mt-en-zh). The first edition includes manually prepared notes. No paid service is required to browse. Visitors keep notes in their browser. The signed-in site owner can sync private feedback across devices and choose a saved guide. Owner feedback can reorder a fixed issue on the next visit. It does not change public searches or enter model prompts. The repository includes the browser client in `web/` and the public feed builder. The private site backend and its owner credentials are excluded.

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
