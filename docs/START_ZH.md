# PaperDetour 中文使用指南

先试读，再决定要不要联网。默认十张卡，方向分为主业精读、同行学习和轻松杂谈。每天只精读一篇也可以。

[在线阅读](#reader) · [离线试读](#demo) · [保存反馈](#feedback) · [维护问题表](#plan) · [每日检索](#daily) · [接入本地工具](#local) · [可选 OpenAI API](#api) · [检查结果](#audit)

<a id="demo"></a>

## 1. 打开第一期

准备 Python 3.10 或更高版本。在包含 `README.md` 和 `paperdetour/` 的仓库根目录打开终端。下文每条命令都从这里运行。如果系统用 `python3` 或 `py` 启动 Python，请相应替换。

```sh
python -m paperdetour demo
```

用浏览器打开终端最后打印的完整路径，默认是 `.detour/demo/index.html`。也可以运行对应系统的命令。

| 系统 | 打开文件 |
| --- | --- |
| Windows PowerShell | `Start-Process -FilePath .detour/demo/index.html` |
| macOS | `open .detour/demo/index.html` |
| Linux 桌面 | `xdg-open .detour/demo/index.html` |

演示使用 [15 篇固定样例](../examples/papers.json) 的简短笔记和原文链接，不联网，不需要账号、密钥或本地模型。先看作者做了什么，自己想一想，再点“展开研究联系与边界”。迁移猜想需要验证。

如果让能访问仓库和终端的 AI 助手代办，可以把以下文字交给它。仓库提供 [SKILL.md](../SKILL.md) 作为操作说明，下载代码不会自动安装插件。

> 阅读项目根目录的 SKILL.md。先运行离线 demo，告诉我生成的 index.html 路径。把一篇论文中的原方法和可能迁移的部分分开讲。等我要求提示时再讲迁移。不要读取其他项目、联网、调用付费接口或修改定时任务。

<a id="feedback"></a>

## 2. 留一句话，让下一期读到反馈

“标为已读”会在导入后将论文移出日常轮换。兴趣、预计学习价值、真实收获分别记录。没作答保持中立。笔记可以只写“下次遇到远距离匹配失败时，再看这个方法”。

点击“导出反馈”，保存 `feedback.json`。浏览器暂存可能因文件位置或卡片集合改变而失效。**关闭或刷新前先导出**，再用实际下载路径导入同一个 `--out` 目录。下列命令适用于 PowerShell 或 Bash，假设下载目录是用户主目录下的 Downloads。

```sh
python -m paperdetour feedback "$HOME/Downloads/feedback.json" --out .detour/demo
python -m paperdetour demo --limit 6
python -m paperdetour revisit "dense correspondence" --notes --out .detour/demo
```

刷新浏览器查看新结果。导入会更新本地 `signals.json`，同一 ID 的最后一次导入覆盖旧记录。日常阅读请把反馈目标改成 `.detour/daily`。旧论文保留在本地池里，`revisit` 会重新搜索已读内容。只有加 `--notes` 才把一句话笔记纳入这次本地匹配。

<a id="plan"></a>

## 3. 先写现象，再选检索方向

```sh
python -m paperdetour plan examples/observation.json
```

这一步只在本地生成 `.detour/plan/task.json`。它从[观察记录](../examples/observation.json)中只取 `observation` 和 `constraints`，加上拆题说明。字段白名单无法消除观察文字本身的偏好，也不会替你脱敏。

先独立想一种可能解释。若要借助模型，在可用时开启不带个人记忆和旧对话的新会话，仅提供获准分享的任务包。可要求保留原始检索，同时提出一个不同解释、一个经典对照和一个可能的测量误差。若不能隔离上下文，就把结果当作带有历史背景的草稿。

参照[示例问题表](../examples/questions.json)，将审核过的条目保存为私有文件，例如 `.detour/plan/questions.json`。文件最外层是数组。如果模型输出对象中有 `questions` 字段，只保存其中的数组。

```json
[
  {
    "id": "observe",
    "lane": "focus",
    "question": "第二次没看到目标，怎样区分真实变化和漏检？",
    "direct": "longitudinal imaging missed lesions",
    "problem": "latent state imperfect detection",
    "mechanism": "repeated observation detection probability"
  }
]
```

- `id` 保持唯一、稳定。`lane` 可选 `focus`、`learn` 或 `wander`。
- `direct` 保留专业术语。`problem` 去掉方法名，描述困难。`mechanism` 寻找别的领域用过的操作。后两项允许留空。
- 联网查询建议每路用 2–5 个英文关键词。先审阅每个词组，去掉内部代号、个人姓名、病例信息和未公开构想。把解法当作可以替换的假设。

<a id="daily"></a>

## 4. 从公开来源刷新每日论文池

下列命令会将问题表中选定的检索词发给文献服务。只查示例里的 `correspond`，三条检索路线乘以三个来源，最多九次查询。每条查询只取一页，最多五条。

```sh
python -m paperdetour read --questions examples/questions.json --only correspond --sources europepmc arxiv crossref --per-query 5 --out .detour/daily
```

打开 `.detour/daily/index.html`。以后需要刷新时从根目录重跑同一条命令。不会安装后台任务或自动发送消息。替换 `--questions` 后，也要相应修改或移除 `--only`。

| 选项 | 实际作用 |
| --- | --- |
| `--sources europepmc arxiv crossref` | 分别查生物医学记录、预印本、会议论文集文章。仅列想用的来源即可。 |
| `--since 2025-01-01 --until 2025-01-14` | 两端日期都包括。默认截至电脑当地今天，向前共 14 个自然日。 |
| `--only observe correspond` | 限定本次联网的题目。旧池仍按整张问题表参与本地排序。 |
| `--per-query 5` | 单来源、单题、单路线的上限，范围 1–100。元数据缺失、时间过滤和去重都可能减少数量。 |
| `--direct` | 只用原始检索词。比较实验请给不同组分配独立输出目录。 |
| `--budget 40 --limit 10` | 先留最多 40 篇候选，再展示最多 10 篇。展示数至少为 1，不能超过预选数。 |
| `--preferences .detour/keywords.txt` | 读取本地文本中的阅读偏好词，只影响后段排序。 |

**时间窗口只管新检索。** 旧论文仍留在同一个输出目录。每个项目、读者和实验组应分别使用不同的 `--out`。只想重排现有池时，省略所有来源与输入选项即可。

```sh
python -m paperdetour feedback "$HOME/Downloads/feedback.json" --out .detour/daily
python -m paperdetour read --questions examples/questions.json --out .detour/daily --limit 6
python -m paperdetour revisit "imperfect detection" --out .detour/daily
```

部分查询失败时先检查 `fetch.json`。若有可用记录，程序仍会输出阅读页并返回退出码 2。若所有请求均失败，旧版阅读页会保留。成功返回零条也可能来自时间窗口过短或检索词过窄。新池为空时可扩大窗口或导入本地论文。

<a id="local"></a>

## 5. 接入本地资料和现有工具

不带 `--sources` 的 `read` 完全在本地执行。先用示例跑通，再按需要选择一个已有文件。以下三条适配器命令的路径是占位示例，应替换成实际路径。

```sh
python -m paperdetour read --questions examples/questions.json --papers examples/papers.json --out .detour/local
python -m paperdetour read --questions examples/questions.json --paperflow "../PaperFlow/data/paperflow.db" --out .detour/local
python -m paperdetour read --questions examples/questions.json --fingerprints "../fingerprints/data" --out .detour/local
python -m paperdetour read --questions examples/questions.json --catalyst "../catalyst/result.json" --out .detour/local
```

- `--papers` 接受 JSON 数组。每篇至少有 `title`。建议补充稳定的 `id`、HTTPS 原文链接 `url`、`doi`、`arxiv_id`、`abstract`、`year` 和 `venue`。
- `--paperflow` 只读 SQLite 的 `papers` 书目字段，跳过缺少可识别 DOI 和 arXiv ID 的记录。不会导入画像、行为或向量。
- `--fingerprints` 读取 Same Problem, Different Field 数据目录里的 `manifest.jsonl` 及对应 `skeletons_faceted_haiku/*.md` 的机制行。不会读取基准答案作为匹配特征。
- `--catalyst` 读取 Idea-Catalyst 单次运行的结果 JSON。只提取题名并生成查找链接。需另行核对原论文，不会把检索片段当摘要。

这些是文件适配器，不会执行上游系统。可以一次传入多种来源，也可以多次添加同一种选项。每次都会在同一项目池中合并记录。

<a id="api"></a>

## 6. 可选 OpenAI API

离线检索和阅读不依赖付费服务。下面的 API 功能会向外部服务发送内容并可能产生费用。密钥只通过本机安全配置的进程环境变量 `OPENAI_API_KEY` 提供。批处理也支持终端隐藏输入 `--prompt-key`。不要把密钥粘贴到聊天、浏览器、笔记、命令行参数或代码仓库。

### 生成问题草稿

确认观察和约束都允许外发后再运行。此命令会调用模型。

```sh
python -m paperdetour plan examples/observation.json --send-public
```

检查 `.detour/plan/draft.json` 和 `usage.json`。草稿不会自动触发文献检索。核对解释是否过早锁定了某种方法，再另存为自己的问题表。

### 给公开摘要批量制卡

1. 先运行第 4 节。复制 `.detour/daily/review.json` 到仓库外的私人目录，以下示例使用 `$HOME/PaperDetour-private/public.json`。该文件默认每条都标为 `"public": false`。逐条核实来源和外发许可，只保留已确认的记录并逐条改为 `true`。保留原始 ID、题名、完整摘要和 HTTPS 链接。样例没有完整摘要，不能直接用于此步骤。
2. 指定仓库外的全新工作目录。第一步 `prepare` 只生成本地请求与清单，不需要密钥。检查条数和 `requests.jsonl`。请求中的论文内容仅含题名和摘要。
3. 确认后再执行一次 `submit`。它上传请求并创建付费批次。之后使用相同的输入和工作目录调用 `collect`，无需重复提交。

```sh
python -m paperdetour.card_batch prepare --input "$HOME/PaperDetour-private/public.json" --work "$HOME/PaperDetour-private/batch01"
```

```sh
python -m paperdetour.card_batch submit --input "$HOME/PaperDetour-private/public.json" --work "$HOME/PaperDetour-private/batch01" --prompt-key
```

```sh
python -m paperdetour.card_batch collect --input "$HOME/PaperDetour-private/public.json" --work "$HOME/PaperDetour-private/batch01" --prompt-key
```

- 等待期间可以稍后重跑 `collect`，查阅工作目录的 `status.json`。程序不会在后台轮询。若提交中途断开，先核对 `job.json` 和服务端记录，避免重复计费。
- 批次结束后核对 `cards.json`、`rejected.json` 与 `usage.json`。有拒收或批次失败时退出码为 2。程序不会自动重试失败项。
- 每篇通过检查的卡片都必须包含摘要中连续出现的 12–180 个字符作为证据。生成的问题带有“AI 生成｜”标识。命中原文只能证明引句存在，仍需核对数字、比较对象、限制和迁移假设。

检查通过后，将批量结果导入产生这份待审清单的原论文池。当前池必须仍包含相同 ID 与证据原句。若有变化，请先核实版本，不要绕过检查。

```sh
python -m paperdetour read --questions examples/questions.json --cards "$HOME/PaperDetour-private/batch01/cards.json" --out .detour/daily
```

<a id="audit"></a>

## 7. 复查结果

| 文件 | 用来回答什么 |
| --- | --- |
| `pool.json` | 合并后保留了哪些文章？ |
| `retrieval.json` | 哪个问题、哪条路径让这篇论文进入候选？这份排序在载入偏好和阅读记录之前生成。 |
| `report.json` | 直接检索、问题扩展、结构信息和最后偏好排序分别选中了哪些 ID？ |
| `cards.json` 和 `index.html` | 最后展示了哪些卡片？ |
| `signals.json` | 终端已导入哪些阅读反馈？ |

检索得到更多候选不等于读者一定获得了更多启发。参考[评测设计](EVALUATION.md)区分覆盖率、阅读价值和实际迁移。

本地阅读页会嵌入展示内容。请勿把生成目录、反馈、未公开稿件、API 请求或私人数据库公开托管或提交到 Git。在根目录运行以下命令可以执行本地测试。

```sh
python -m unittest discover -s tests -v
```

<a id="reader"></a>

## 每天打开网页能看到什么

[每日一读](https://mingzeze.com/paperdetour)使用一份公开问题表。每天北京时间 8 点 17 分安排一次 GitHub Actions 任务，实际启动可能延迟。页面标明结果日期，获取失败时可能展示较早一期。网页默认展示 10 篇，随时可改为 3、6 或 20 篇。公开选文按共同问题检索。定时任务在 GitHub 上运行，个人电脑关机也不影响它。浏览网页不用开启聊天窗口。

**日常阅读。** 公开页优先显示中文题名，英文原题和原文链接保留。访客的反馈保存在当前浏览器。站主登录后，新写的笔记和反馈保存到站点的私人数据库。点“我的记录”可以查找、修改或导出最近 800 条记录。同步失败会提示，两个设备同时改一条时，旧版本不能覆盖新版本。

**下一次打开。** 站主版在本期候选中优先保留三个方向的未读论文，再按相同检索问题累积反馈。兴趣、预期学习和实际收获每次分别贡献 0.25、0.5 和 1 分，“否”反向计入，未答保持中性。每个问题的加减分限制在正负 2 分内，已读另行后移。这些权重是试用设置。文字笔记不参与计算，公共检索任务也拿不到私人反馈。

2026 年 12 月 30 日，[这次任务](https://github.com/Ming-Ming-27/PaperDetour/actions/runs/52592650468)对 5 个问题各用 3 种问法，分别请求 3 个文献来源。Europe PMC 有 13 次成功，Crossref 和 arXiv 各有 15 次成功。45 次请求中 43 次成功，生成了 [20 条公开题录](https://github.com/Ming-Ming-27/PaperDetour/blob/daily/feed.json)。这些数字反映服务能否取到数据。词语重合也可能引入无关文章，选读价值要由读者判断。

**预览和完整阅读。** 日常任务用 [OPUS-MT](https://huggingface.co/Xenova/opus-mt-en-zh) 翻译题名和可用的摘要短句。短句仅供速览。登录后可以查看来源返回的原文摘要，原文缺失或疑似截断时会有提示。[2026 年 12 月 30 日这一期](https://mingzeze.com/paperdetour?issue=2026-12-30)的 20 篇另行补齐了中文译文和研究概览。14 篇核实了图 1，其中 10 篇可预览，4 篇提供原图定位入口。此批包含人工核查与 PDF 提图，不能视为后续自动流程的覆盖率。后续新论文的双语卡需要按需生成。

**读卡。** 研究概览把背景、目的、方法、关键结果和适用边界分开。可切换完整中文译文、原文摘要和中英对照。图 1 必须能核对图号。优先链接到原图和图注，多子图优先查看来源整图。无法核实图号时保留原文入口。未找到复现链接不能推断作者未公开资源。

**需要生成时。** 可选择单篇或对可见列表中缺少双语导读的论文逐篇处理，最多 10 篇。确认后才按量调用 OpenAI Responses API。只发送公开标题、摘要和栏目写作要求，不发送评分、笔记和聊天历史。模型翻译整段摘要，并分项解释方法和结果。导读中的证据片段需要匹配摘要原文。缺少完整摘要或超出输入限制时不发送付费请求。模型译文仍可能漏译或误译，数值请对照原文。已保存的导读可跨天使用。按北京时间每天最多 10 次、站点累计最多 600 次，发出模型请求后即使失败也占一次。次数限制不覆盖站外调用，金额控制需在平台单独设置。

公开仓库提供检索程序与网页前端。个人站点的私有后端和凭据不随仓库分发。网站验证登录身份，普通访客无法调用私人导读。登录不授予网站读取 ChatGPT 记忆的权限。
