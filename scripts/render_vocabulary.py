"""Regenerate the public glossary from the very inputs the hosted job uses."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paperdetour import hybrid, venues


def render():
    topics = json.loads((ROOT / "examples/topics.json").read_text("utf8"))
    routes = hybrid.routes(topics)
    lines = [
        "# 每日检索词表与综述依据", "",
        "公开检索使用下列英文查询。中文问题由编辑根据所引综述提炼，便于理解和修订，不直接外发。词表会影响入选范围，栏目和问题的措辞不代表综述作者的推荐。", "",
        "## 发给数据库的词组", "",
        "每行的主查询与补充查询分开发送。Europe PMC 和 arXiv 对这批不超过三个词的查询要求各词在标题或摘要中出现。Crossref 按会议论文题录检索。另有独立的来源、相似文献和施引文献通道。", "",
        "| 主题 | 主查询 | 补充查询 |", "| --- | --- | --- |",
    ]
    for t, route in zip(topics, routes):
        extra = "`" + route["problem"] + "`" if route["problem"] else "—"
        lines.append(f"| {t['topic']} | `{route['direct']}` | {extra} |")
    lines.extend(["", "## 候选池内的综合领域词", "",
                  "这组词交给 BM25 对题名和可用摘要打分，不作为一整段查询提交给数据库。", "", "`" + hybrid.BROAD + "`", "",
                  "## 每个主题的证据和排序词", "",
                  "分主题 BM25 和 E5 使用主查询与以下排序词。所引综述的英文题名也作为独立的匹配样本。补充查询只扩展上游候选。", ""])
    for i, t in enumerate(topics, 1):
        lines.extend([f"### {i:02d}　{t['topic']}", "", t['question'], "",
                      f"**排序词**　`{t['terms']}`", "",
                      f"**{t['kind']}**　[{t['source']}]({t['url']})", ""])
    plan = list(venues._plan("2026-01-01", "2026-01-14", 60))
    terms = re.findall('TITLE_ABS:"([^"]+)"', plan[0][2]["query"])
    lines.extend(["## 独立扫描的范围", "",
                  "**期刊**　" + "、".join(venues.JOURNALS), "",
                  "**期刊内至少命中一个词**　" + "、".join(terms), "",
                  "**会议**　" + "、".join(venues.CONFERENCES), "",
                  "**会议题录先搜再核对**　" + "、".join(params["query.container-title"] for provider, _, params in plan if provider == "crossref"), "",
                  "**arXiv 分类**　" + "、".join(venues.CATEGORIES), "",
                  "以上清单用于额外扫描和来源匹配。其他来源的论文仍可入选。相似和施引查询每天轮换四篇有 PMID 的样本文献。", "",
                  "改动[主题源文件](../examples/topics.json)、[匹配词](../paperdetour/hybrid.py)或[来源清单](../paperdetour/venues.py)后，运行 `python -B scripts/render_vocabulary.py` 更新此表。"])
    return chr(10).join(lines) + chr(10)


if __name__ == "__main__":
    (ROOT / "docs/VOCABULARY.zh.md").write_text(render(), encoding="utf8", newline=chr(10))
