"""Build a Chinese edition from public metadata without any reader state."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COPY = ROOT / "examples" / "edition.zh.json"
FEED = Path("feed.json")
TRANSLATIONS = Path("translations.json")
PROMPTS = [
    ("registration|correspondence", "对齐误差测在整体轮廓上，还是测在真正需要对应的局部位置？"),
    ("visual question|VQA|visual reasoning", "改变图中证据但保留问题措辞，模型的答案会跟着改变吗？"),
    ("segmentation", "整体重叠分数之外，作者怎样计算小目标漏检和边界误差？"),
    ("agent|computer use", "任务完成是由模型自报，还是通过执行记录和最终状态核实？"),
    ("transfer|cross.domain", "迁移前后，训练资料、可用标注和测试条件分别发生了什么变化？"),
    ("benchmark|evaluation", "只改动评测方法，会不会改变不同系统的相对排名？"),
    ("uncertainty|confidence", "高置信度与真实正确率是否一致，换个数据集还成立吗？"),
]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def enrich(issue, translations, edits):
    seen = set()
    for card in issue["cards"]:
        edit = edits.get(card["id"])
        if edit:
            card.update({key: edit[key] for key in ("zhTitle", "lead", "cue", "basis", "lane")})
            continue
        name = translations.get(card["title"], "")
        if isinstance(name, str) and re.search(r"[\u4e00-\u9fff]{2}", name) and len(name) <= 400:
            card.update(zhTitle=name, basis="机器译题 · 待核对")
        guide = next((guide for pattern, guide in PROMPTS
                      if guide not in seen and re.search(pattern, card["title"], re.I)), "")
        seen.add(guide)
        card["cue"] = guide
    # Preserve the editorial order only when replaying the complete launch edition.
    if set(edits) == {c["id"] for c in issue["cards"]}:
        positions = {pid: i for i, pid in enumerate(edits)}
        issue["cards"].sort(key=lambda c: positions[c["id"]])
    total = len(issue["cards"])
    translated = sum(bool(c.get("zhTitle")) for c in issue["cards"])
    print(f"Chinese coverage: {translated}/{total}")
    if not total or translated < total:
        raise ValueError("Incomplete Chinese title set. Retaining last publication.")
    return issue


def main():
    issue = read(FEED)
    if sys.argv[1:] == ["prepare"]:
        # Keep the inaugural set stable for the entire first local day.
        if issue["date"] == "2026-12-30" and Path("previous.json").exists():
            prior = read(Path("previous.json"))
            if prior["date"] == issue["date"] and set(read(COPY)) == {c["id"] for c in prior["cards"]}:
                issue = prior
                FEED.write_text(json.dumps(issue, ensure_ascii=False), "utf-8")
        Path("titles.json").write_text(json.dumps([c["title"] for c in issue["cards"]]), "utf-8")
        return
    enrich(issue, read(TRANSLATIONS) if TRANSLATIONS.exists() else {}, read(COPY))
    FEED.write_text(json.dumps(issue, ensure_ascii=False, indent=2)+"\n", "utf-8")


if __name__ == "__main__":
    main()
