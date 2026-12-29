"""Build the public feed using fixed public terms and a fresh temporary pool.

Do not use a personal pool, profile, history, or API key here. Only public
bibliographic links and the maintained example questions may leave the job.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from . import core
from .__main__ import EXAMPLES, collect, read

PROVIDERS = ("europepmc", "crossref", "arxiv")


def build(today, previous=None):
    bank = core.questions(read(EXAMPLES / "questions.json"))
    args = SimpleNamespace(sources=PROVIDERS, until=today.isoformat(), since=None, only=[],
                           direct=False, per_query=6)
    rows, audit = collect(args, bank)
    names = []
    for provider in PROVIDERS:
        runs = [q for q in audit if q["source"] == provider]
        count = sum(q.get("count", 0) for q in runs)
        ok = sum("count" in q for q in runs)
        print(f"{provider}: {ok}/{len(runs)} queries successful, {count} records")
        names.append(f"{provider} {ok}/{len(runs)}")
    if not rows:
        raise RuntimeError("No live records. Retaining last successful public issue.")
    ranked = core.retrieve(core.merge(rows), bank)
    # Public editions have no individual read state. Prefer fresh papers over
    # repeats from the last edition, with gradual re-entry when supply is low.
    old = set()
    if previous and previous.get("date") != today.isoformat():
        old = {c["id"] for c in previous.get("cards", [])[:10]}
    for p in ranked:
        if p["id"] in old:
            p["score"] *= .35
    ranked.sort(key=lambda p: (-p["score"], p["id"]))
    keep = core.shortlist(ranked, bank, set(), 40)
    selected = core.select(keep, bank, 20)
    if not selected:
        raise RuntimeError("Empty shortlist. Retaining last successful issue.")
    out = []
    for p in selected:
        match = p["hits"][0]
        route = {"direct": "领域", "problem": "问题", "mechanism": "机制"}[match["route"]]
        source = p["paths"][0].split("/")[0]
        item = {k: p[k] for k in ("id", "title", "url", "year", "venue", "lane", "question")}
        item["origin"] = source + " · " + route + "词命中 · 题录，未核实迁移价值"
        item["cue"] = "只看题名，你会去原文里核对哪个假设？"
        out.append(item)
    return dict(date=today.isoformat(), cards=out, sources=names, demo=False)


def main():
    today = datetime.now(timezone(timedelta(hours=8))).date()
    path = Path("feed.json")
    prior = read(path) if path.is_file() else None
    feed = build(today, prior)
    path.write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print("Public cards:", len(feed["cards"]))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as e:
        sys.exit(str(e))
