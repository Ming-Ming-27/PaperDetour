"""Build a Chinese edition from public metadata without any reader state."""
import json
import re
import sys
import unicodedata
from pathlib import Path
from .webfeed import PREVIEWS, preview_sentence

ROOT = Path(__file__).resolve().parents[1]
COPY = ROOT / "examples" / "edition.zh.json"
FEED = Path("feed.json")
TRANSLATIONS = Path("translations.json")
MIN_PARTIAL = 10
CARD_FIELDS = ("id", "title", "url", "year", "venue", "lane", "question", "origin",
               "zhTitle", "lead", "cue", "basis", "matches")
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


def valid_title(name):
    if not isinstance(name, str) or not 2 <= len(name) <= 400:
        return False
    text = unicodedata.normalize("NFKC", name)
    if not re.search(r"[\u4e00-\u9fff]{2}", text):
        return False
    if re.search(r"[<>\ufffd]|(?:https?|javascript|data)\s*:|^\s*(?:中文|英文|Chinese|English|zh|en)\s*:", text, re.I):
        return False
    for ch in text:
        kind = unicodedata.category(ch)[0]
        if kind == "C" or (kind == "L" and not (ch.isascii() or "\u4e00" <= ch <= "\u9fff")):
            return False
    compact = re.sub(r"[\s,，、;。:!?.-]+", "", text.casefold())
    return not re.search(r"(.+?)\1{3}", compact)


def public_only(issue):
    public = {k: issue[k] for k in ("date", "demo", "sources") if k in issue}
    public["cards"] = [{k: c[k] for k in CARD_FIELDS if k in c} for c in issue["cards"]]
    scope = issue.get("scope")
    if isinstance(scope, dict) and scope.get("version") == 2:
        public["scope"] = {
            "version": 2, "semantic": scope.get("semantic") is True,
            "methods": [s for s in scope.get("methods", []) if isinstance(s,str)][:12],
            "counts": {k: v for k,v in scope.get("counts", {}).items()
                       if k in ("raw","merged","shortlist","selected") and type(v) is int},
            "topics": [{k:t[k] for k in ("topic","question","kind","source","url","query","lane")
                        if isinstance(t.get(k),str)} for t in scope.get("topics", []) if isinstance(t,dict)],
        }
    return public


def preview_inputs(issue, edits):
    if not PREVIEWS.exists():
        return {}
    data = read(PREVIEWS)
    if data.get("date") != issue["date"]:
        return {}
    result = {}
    for card in issue["cards"]:
        key = card["id"]
        sentence = data.get("sentences", {}).get(key)
        if key not in edits and sentence and preview_sentence(sentence) == sentence:
            result[key] = sentence
    return result


def enrich(issue, translations, edits, previews=None):
    seen = set()
    bilingual = []
    for card in issue["cards"]:
        edit = edits.get(card["id"])
        if edit:
            # Reviewed titles can contain scientific notation such as Greek letters.
            if isinstance(edit.get("zhTitle"), str) and re.search(r"[\u4e00-\u9fff]", edit["zhTitle"]):
                card.update({key: edit[key] for key in ("zhTitle", "lead", "cue", "basis")})
                if not issue.get("scope"):
                    card["lane"] = edit["lane"]
                bilingual.append(card)
            continue
        name = translations.get(card["title"], "")
        if not valid_title(name):
            continue
        sentence = (previews or {}).get(card["id"], "")
        lead = translations.get(sentence) if sentence else None
        if (valid_title(lead) and len(lead) <= 100 and sentence not in lead
                and not re.search(r"(?:[A-Za-z]+\s+){2}[A-Za-z]+", lead)):
            card.update(zhTitle=name, lead=lead, basis="摘要节选 · 机器翻译，待核对")
        else:
            card.update(zhTitle=name, lead=card.get("question", ""), basis="题录线索")
        bilingual.append(card)
        guide = next((guide for pattern, guide in PROMPTS
                      if guide not in seen and re.search(pattern, card["title"], re.I)), "")
        seen.add(guide)
        card["cue"] = guide
    total = len(issue["cards"])
    translated = len(bilingual)
    print(f"Chinese coverage: {translated}/{total}")
    if not total or translated < min(total, MIN_PARTIAL):
        raise ValueError("Incomplete Chinese title set. Retaining last publication.")
    # Preserve the editorial order only when replaying the complete launch edition.
    if not issue.get("scope") and translated == total and set(edits) == {c["id"] for c in bilingual}:
        positions = {pid: i for i, pid in enumerate(edits)}
        bilingual.sort(key=lambda c: positions[c["id"]])
    # Keep the full candidate list locally. Only the returned issue is published.
    return public_only({**issue, "cards": bilingual})


def main():
    issue = read(FEED)
    edits = read(COPY)
    if sys.argv[1:] == ["prepare"]:
        # Keep the inaugural set stable for the entire first local day.
        if not issue.get("scope") and issue["date"] == "2026-12-30" and Path("previous.json").exists():
            prior = read(Path("previous.json"))
            if prior["date"] == issue["date"] and set(edits) == {c["id"] for c in prior["cards"]}:
                issue = prior
        FEED.write_text(json.dumps(public_only(issue), ensure_ascii=False), "utf-8")
        inputs = [c["title"] for c in issue["cards"]] + list(preview_inputs(issue, edits).values())
        Path("titles.json").write_text(json.dumps(inputs), "utf-8")
        return
    edition = enrich(issue, read(TRANSLATIONS) if TRANSLATIONS.exists() else {}, edits, preview_inputs(issue, edits))
    FEED.write_text(json.dumps(edition, ensure_ascii=False, indent=2)+"\n", "utf-8")


if __name__ == "__main__":
    main()
