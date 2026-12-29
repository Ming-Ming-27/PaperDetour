"""Build the public feed using fixed public terms and a fresh temporary pool.

Do not use a personal pool, profile, history, or API key here. Only public
bibliographic links and the maintained example questions may leave the job.
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from . import core, hybrid, dense
from .__main__ import EXAMPLES, collect as collect_queries, read

PROVIDERS = ("europepmc", "crossref", "arxiv")
PREVIEWS = Path(".detour/preview-inputs.json")


def preview_sentence(abstract):
    """Choose one intact question, method or background sentence, never a result snippet."""
    if not isinstance(abstract, str):
        return ""
    text = " ".join(abstract.split())
    for sentence in re.split(r"(?<=[.?!])\s+(?=[A-Z])", text):
        sentence = re.sub(r"^(?:Background|Methods?|Objective|Purpose|Introduction):\s*", "", sentence, flags=re.I)
        if not 4 <= len(sentence.split()) <= 22 or len(sentence) > 200:
            continue
        if not re.fullmatch(r"[A-Z][^<>@.!?;:\[\]{}]*[.?]", sentence):
            continue
        if re.search(r"\b(?:Dr|Mr|Ms|Fig|Prof|al|vs|etc|i\.e|e\.g)\.$", sentence, re.I):
            continue
        if re.search(r"\b(?:results?|conclusions?|outperform\w*|achiev\w*|significantly|demonstrate\w*)\b", sentence, re.I):
            continue
        if (re.match(r"^(How|What|Why|When|Can|Does|Do|Which|Is|Are|Could)\b.*\?$", sentence)
                or re.search(r"\b(?:we|this (?:paper|study|work)) (?:propos|present|introduc|develop|investigat|explor|examin|evaluat|compar|us|describ)\w*\b", sentence, re.I)
                or re.search(r"\b(?:is|are|remains?|requires?|aims? to)\b", sentence, re.I)):
            return sentence
    return ""


def collect(args, bank):
    """Independent retrieval channels; network failures are distinct from zero hits."""
    from concurrent.futures import ThreadPoolExecutor
    from . import neighbors, venues
    begin, end = args.since, args.until

    def provider(name):
        one = SimpleNamespace(**{**vars(args), "sources": [name]})
        plan = hybrid.routes(bank)
        docs, audit = collect_queries(one, plan)
        failed = {(r["question"],r["route"]) for r in audit if "error" in r}
        # Retry only missing requests once, with a bounded provider budget.
        if 0 < len(failed) <= 8:
            import time
            time.sleep(3.2 if name=="arxiv" else 1)
            retry_plan = [{k:(val if k=="id" or (t["id"],k) in failed else "")
                           for k,val in t.items()} for t in plan]
            more, attempts = collect_queries(one,retry_plan)
            docs.extend(more)
            audit = [a for a in audit if "error" not in a] + attempts
        return docs,audit

    with ThreadPoolExecutor(max_workers=4) as pool:
        searches = [pool.submit(provider, name) for name in PROVIDERS]
        related = pool.submit(neighbors.collect, bank, begin, end)
        blocks = [job.result() for job in searches]
        blocks.append(related.result())
    blocks.append(venues.collect(begin, end))
    return (sum((r for r, _ in blocks), []), sum((a for _, a in blocks), []))


def build(today, previous=None, *, preview_sources=None, encoder=None, debug=None):
    bank = read(EXAMPLES / "topics.json")
    args = SimpleNamespace(sources=PROVIDERS, until=today.isoformat(),
                           since=(today-timedelta(days=13)).isoformat(), only=[],
                           direct=False, per_query=12)
    rows, audit = collect(args, bank)
    return assemble(today, rows, audit, bank, previous, preview_sources, encoder, debug)


def assemble(today, rows, audit, bank, previous=None, preview_sources=None, encoder=None, debug=None):
    names = []
    for provider in (*PROVIDERS, "pubmed", "semanticscholar"):
        runs = [q for q in audit if q["source"] == provider]
        count = sum(q.get("count", 0) for q in runs)
        ok = sum("count" in q for q in runs)
        print(f"{provider}: {ok}/{len(runs)} queries successful, {count} records")
        names.append(f"{provider} {ok}/{len(runs)} · {count} 条")
    if not rows:
        raise RuntimeError("No live records. Retaining last successful public issue.")
    merged = core.merge(rows)
    old = set()
    if previous and previous.get("date") != today.isoformat():
        old = {c["id"] for c in previous.get("cards", [])[:10]}
    try:
        ranked, vectors = hybrid.rank(merged, bank, encoder=encoder, previous=old)
    except Exception as exc:
        if encoder is None:
            raise
        print("Semantic ranking unavailable, using lexical and neighbour routes:", type(exc).__name__)
        ranked, vectors = hybrid.rank(merged, bank, previous=old)
    keep = hybrid.shortlist(ranked, bank, 40)
    selected = hybrid.select(keep, bank, vectors, 20)
    if not selected:
        raise RuntimeError("Empty shortlist. Retaining last successful issue.")
    print(f"public pipeline: raw={len(rows)}, merged={len(merged)}, "
          f"shortlist={len(keep)}, selected={len(selected)}, E5={vectors is not None}")
    if debug is not None:
        debug.update(ranked=ranked, shortlist=keep, selected=selected)
    out = []
    for p in selected:
        hits = sorted({v.split("/")[0] for v in p["paths"] if v})
        item = {k: p[k] for k in ("id","title","url","year","venue","lane","question","matches")}
        item["origin"] = "、".join(hits or ["公开题录"]) + " · " + next(
            (t["topic"] for t in bank if t["id"] == p["match"]), "综合检索")
        item["cue"] = ""
        out.append(item)
        if preview_sources is not None:
            sentence = preview_sentence(p.get("abstract"))
            if sentence:
                preview_sources[p["id"]] = sentence
    count = dict(raw=len(rows), merged=len(merged), shortlist=len(keep), selected=len(selected))
    extra = {r['id']: r['problem'] for r in hybrid.routes(bank)}
    route_counts = []
    for key, label in [('direct','领域直搜'),('problem','补充词'),('venue','重点来源'),
                       ('similar','相似论文'),('cites','施引论文')]:
        group = [a for a in audit if a['route'] == key]
        if group:
            ok = sum('count' in a for a in group)
            route_counts.append(f"{label} · {ok}/{len(group)} 次成功，去重前 {sum(a.get('count',0) for a in group)} 条")
    scope = dict(version=2, counts=count, semantic=vectors is not None, broad=hybrid.BROAD,
                 methods=["近 14 天 · BM25 综合词和分主题并行"] + route_counts,
                 topics=[dict({k:t[k] for k in ('topic','question','kind','source','url','lane','terms')},
                              query=' / '.join(filter(None,[t["query"],extra[t["id"]]]))) for t in bank])
    return dict(date=today.isoformat(), cards=out, sources=names, demo=False, scope=scope)


def main():
    today = datetime.now(timezone(timedelta(hours=8))).date()
    path = Path("feed.json")
    prior = read(path) if path.is_file() else None
    previews = {}
    encoder = None
    try:
        # The scheduled runner installs the optional CPU runtime. A manual
        # invocation reads cached weights only unless explicitly requested.
        encoder = dense.load(download="--fetch-encoder" in sys.argv[1:])
    except Exception as exc:
        print("E5 disabled for this run:", type(exc).__name__)
    feed = build(today, prior, preview_sources=previews, encoder=encoder)
    # Only the local translator reads this file. Never put source excerpts in feed.json.
    PREVIEWS.parent.mkdir(parents=True, exist_ok=True)
    PREVIEWS.write_text(json.dumps({"date": feed["date"], "sentences": previews}), "utf-8")
    path.write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print("Public cards:", len(feed["cards"]))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as e:
        sys.exit(str(e))
