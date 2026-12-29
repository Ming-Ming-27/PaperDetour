"""PaperDetour command line. Everything stays offline unless explicitly requested."""
import argparse
import http.client
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

from . import adapters, core, sources, planning, reader, independent
from .card_batch import save, read, FIELDS
from . import __version__

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(path, default):
    return read(path) if path.is_file() else default


def collect(args, bank):
    sources_in = list(dict.fromkeys(args.sources))
    end = date.fromisoformat(args.until)
    begin = (date.fromisoformat(args.since) if args.since else end - timedelta(days=13))
    if end < begin:
        raise ValueError("Date bounds are reversed")
    picks = [q for q in bank if not args.only or q["id"] in args.only]
    if not picks:
        raise ValueError("Unknown question id")
    report, incoming = [], []
    last = None
    for q in picks:
        for route in core.ROUTES if not args.direct else ("direct",):
            query = q[route]
            if not query.strip():
                continue
            for provider in sources_in:
                if provider == "arxiv":
                    if last is not None:
                        time.sleep(max(0, 3.1 - (time.monotonic() - last)))
                    last = time.monotonic()
                log = dict(source=provider, question=q["id"], route=route)
                try:
                    rows = sources.fetch(provider, query, begin.isoformat(), end.isoformat(),
                                         args.per_query)
                except (sources.SourceError, ValueError) as exc:
                    report.append(dict(log, error=str(exc)))
                    continue
                for row in rows:
                    row["paths"] = ["/".join([provider, q["id"], route])]
                    row["origin"] = provider + " · metadata"
                incoming.extend(rows)
                report.append(dict(log, count=len(rows)))
    return incoming, report


def annotate(rows, cards):
    lookup = {r["id"]: r for r in rows}
    for c in cards:
        p = lookup.get(c["id"])
        if not p or not all(isinstance(c.get(k), str) for k in FIELDS):
            raise ValueError("Missing paper or incomplete card")
        if not 12 <= len(c["evidence"].strip()) <= 180 or c["evidence"] not in p["abstract"]:
            raise ValueError("Card evidence is absent from the current abstract")
        if c["question"] and not c["question"].startswith("AI 生成｜"):
            raise ValueError("Unattributed generated question")
        p.update(problem=c["purpose"], mechanism=c["mechanism"] + "\n" + c["finding"],
                 fingerprint=c["fingerprint"] if c["fingerprint"] != "unknown" else "",
                 boundary=c["limitation"], bridge=c["learn"], cue=c["question"],
                 origin="AI · 摘要原文锚点 “" + c["evidence"] + "”")


def run(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if args.command == "revisit":
        rows = core.merge(read(out / "pool.json"))
        past = core.feedback(load(out / "signals.json", []))
        found = core.revisit(rows, args.query, past, args.limit, args.notes)
        print(json.dumps(found, ensure_ascii=False, indent=2))
        return 0
    if args.command == "plan":
        obs = read(args.observation)
        if args.send_public:
            draft, usage = planning.propose(obs)
            save(out / "draft.json", draft)
            save(out / "usage.json", usage)
            print("Review draft.json before using it for retrieval.")
        else:
            save(out / "task.json", planning.packet(obs))
            print("Offline task saved. Review the observation before any external sharing.")
        return 0
    if args.command == "feedback":
        signals = core.feedback(read(args.file))
        past = core.feedback(load(out / "signals.json", []))
        past.update(signals)
        save(out / "signals.json", list(past.values()))
        print("Local feedback records:", len(past))
        return 0

    if not 1 <= args.limit <= args.budget:
        raise ValueError("Require 1 <= limit <= budget")
    if args.command == "demo":
        args.papers = [EXAMPLES / "papers.json"]
        args.questions = EXAMPLES / "questions.json"
    bank = core.questions(read(args.questions))
    raw = load(out / "pool.json", [])
    for path in args.papers:
        data = read(path)
        if not isinstance(data, list):
            raise ValueError("Paper file must be a JSON list")
        raw.extend(data)
    for name in ("paperflow", "fingerprints", "catalyst"):
        for path in getattr(args, name):
            for record in getattr(adapters, name)(path):
                record["origin"] = name + (" · title only / lookup link" if name == "catalyst" else "")
                record["paths"] = [name]
                raw.append(record)
    partial = False
    if args.sources:
        fresh, report = collect(args, bank)
        save(out / "fetch.json", report)
        partial = any("error" in log for log in report)
        if not any("count" in log for log in report):
            raise RuntimeError("No live query succeeded. See fetch.json. Previous digest preserved.")
        raw.extend(fresh)
    if not raw:
        raise ValueError("Empty pool. Supply --papers, a local adapter or --sources")
    rows = core.merge(raw)
    if args.cards:
        annotate(rows, read(args.cards))
    if not rows:
        raise ValueError("No eligible papers")
    save(out / "pool.json", rows)

    # Freeze both candidate rankings BEFORE any preferences or reading events are read.
    base = core.retrieve(rows, bank, expand=False)
    expanded = core.retrieve(rows, bank, expand=True)
    text_only = core.retrieve(rows, bank, expand=True, use_structure=False)
    pool = base if args.direct else expanded
    save(out / "retrieval.json", [{k: r[k] for k in ("id", "hits", "score", "paths")}
                                  for r in pool])
    past = core.feedback(load(out / "signals.json", []))
    exclude = {key for key, f in past.items() if f["read"] is True}
    options = core.shortlist(pool, bank, exclude, args.budget)
    pref = args.preferences.read_text("utf-8-sig") if args.preferences else ""
    cards = core.select(options, bank, args.limit, pref, past, pool)
    ids = lambda items: [r["id"] for r in items]
    raw_order = ids([p for p in base if not exclude.intersection(p["merged_ids"])])
    diff = {"total": len(rows), "matched_direct": len(base), "matched_expanded": len(expanded),
            "expanded_text_at_budget": ids(core.shortlist(text_only, bank, exclude, args.budget)),
            "expanded_structure_at_budget": ids(core.shortlist(expanded, bank, exclude, args.budget)),
            "no_preferences_at_limit": ids(core.select(options, bank, args.limit)),
            "bm25_at_budget": raw_order[:args.budget], "shortlist": ids(options),
            "bm25_at_limit": raw_order[:args.limit], "selected": ids(cards),
            "unique_to_expanded_candidates": sorted(set(ids(expanded)) - set(ids(base))),
            "mode": "direct" if args.direct else "expanded",
            "partial_fetch": partial, "version": __version__}
    save(out / "report.json", diff)
    save(out / "cards.json", cards)
    abstracts = [p for p in options if p["abstract"] and p["url"]]
    save(out / "evidence-input.json", independent.papers(abstracts))
    # Users explicitly check every record before marking it public.
    save(out / "review.json", [dict(id=p["id"], title=p["title"], abstract=p["abstract"],
                                    url=p["url"], public=False) for p in abstracts])
    save(out / "index.html", reader.render(cards, lang=args.lang).encode("utf-8"))
    print(f"{len(rows)} papers | {len(pool)} matching | {len(options)} shortlisted | "
          f"{len(cards)} cards | {(out / 'index.html').resolve()}")
    if partial:
        print("Partial results. See fetch.json for failed routes.", file=sys.stderr)
        return 2
    return 0


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", action="version", version=__version__)
    sub = cli.add_subparsers(dest="command", required=True)
    p = sub.add_parser("revisit", help="Search the local pool again, including read papers")
    p.add_argument("query")
    p.add_argument("--notes", action="store_true", help="Include notes in local matching")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--out", type=Path, default=Path(".detour/daily"))
    p = sub.add_parser("plan", help="Create a neutral research-question task from observations")
    p.add_argument("observation", type=Path)
    p.add_argument("--send-public", action="store_true",
                   help="Send reviewed observation and constraints to OpenAI (paid)")
    p.add_argument("--out", type=Path, default=Path(".detour/plan"))
    p = sub.add_parser("feedback", help="Import user-exported signals locally")
    p.add_argument("file", type=Path)
    p.add_argument("--out", type=Path, default=Path(".detour/daily"))
    for mode in ("demo", "read"):
        p = sub.add_parser(mode, help="Run offline example" if mode == "demo" else "Refresh the pool")
        p.add_argument("--out", type=Path, default=Path(".detour/demo" if mode == "demo" else ".detour/daily"))
        p.add_argument("--limit", type=int, default=10)
        p.add_argument("--budget", type=int, default=40)
        p.add_argument("--lang", choices=("zh", "en"), default="zh")
        p.add_argument("--direct", action="store_true", help="Direct keyword route only")
        p.add_argument("--preferences", type=Path, help="Late local reading keywords (text file)")
        if mode == "demo":
            p.set_defaults(paperflow=[], fingerprints=[], catalyst=[], sources=[], cards=None)
            continue
        p.add_argument("--questions", type=Path, required=True)
        for opt in ("papers", "paperflow", "fingerprints", "catalyst"):
            p.add_argument("--" + opt, action="append", type=Path, default=[])
        p.add_argument("--cards", type=Path, help="Validated card_batch output for existing papers")
        p.add_argument("--sources", nargs="+", choices=["arxiv", "europepmc", "crossref"],
                       default=[], help="Online. Sends all selected question queries, never private notes.")
        p.add_argument("--only", nargs="+", help="Limit new network requests to these question IDs")
        p.add_argument("--since", help="YYYY-MM-DD. Default is a 14-day window ending at --until")
        p.add_argument("--until", default=date.today().isoformat(), help="YYYY-MM-DD, default local date")
        p.add_argument("--per-query", type=int, default=10)
    return cli


if __name__ == "__main__":
    try:
        sys.exit(run(parser().parse_args()))
    except (ValueError, KeyError, OSError, TypeError, RuntimeError, http.client.HTTPException) as err:
        sys.exit("PaperDetour: " + str(err))
