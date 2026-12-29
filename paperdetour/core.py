"""Local retrieval. No model, environment, history file or network access here."""
import hashlib
import math
import re
from collections import Counter
from urllib.parse import urlsplit, unquote

LANES = ("focus", "learn", "wander")
ROUTES = ("direct", "problem", "mechanism")
TEXT = ("title url abstract venue date doi arxiv_id problem mechanism fingerprint "
        "boundary cue bridge origin").split()


def tokens(value):
    """English terms and overlapping two-character windows for Chinese."""
    terms = re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+", value.lower())
    for t in terms:
        if t[0].isascii() or len(t) == 1:
            yield t
        else:
            yield from (t[i:i+2] for i in range(len(t)-1))


def questions(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Expected a nonempty question bank")
    seen, rows = set(), []
    for q in items:
        if not isinstance(q, dict):
            raise ValueError("Each question must be an object")
        keys = ("id", "lane", "question", *ROUTES)
        row = {k: q.get(k, "") for k in keys}
        if (not all(isinstance(v, str) for v in row.values()) or
                not all(row[k].strip() for k in ("id", "question", "direct")) or
                row["id"] in seen or row["lane"] not in LANES):
            raise ValueError("Check question fields, lanes and unique ids")
        seen.add(row["id"])
        rows.append(row)
    return rows


def normalize(raw):
    if not isinstance(raw, dict):
        raise ValueError("Each paper must be an object")
    row = {k: str(raw.get(k) or "").strip() for k in TEXT}
    if not row["title"]:
        raise ValueError("Missing paper title")
    year = str(raw.get("year") or row["date"])[:4]
    row["year"] = int(year) if re.fullmatch(r"\d{4}", year) else 0
    url = urlsplit(row["url"])
    if url.scheme != "https" or not url.hostname or url.username is not None:
        row["url"] = ""
    doi = row["doi"] or (unquote(url.path[1:]) if url.hostname in ("doi.org", "dx.doi.org") else "")
    row["doi"] = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", doi.lower())
    arx = row["arxiv_id"]
    if not arx and url.hostname == "arxiv.org" and url.path.startswith(("/abs/", "/pdf/")):
        arx = url.path.split("/", 2)[-1].removesuffix(".pdf")
    row["arxiv_id"] = re.sub(r"v\d+$", "", arx.removeprefix("arXiv:"))
    if not row["url"] and row["doi"].startswith("10."):
        row["url"] = "https://doi.org/" + row["doi"]
    title = " ".join(tokens(row["title"])) or row["title"].casefold()
    row["id"] = str(raw.get("id") or ("p" + hashlib.sha256(title.encode()).hexdigest()[:20]))
    if len(row["id"]) > 300 or not row["id"].strip():
        raise ValueError("Bad paper id")
    row["paths"] = sorted({s for s in raw.get("paths", []) if isinstance(s, str)})
    row["merged_ids"] = sorted({row["id"], *(str(i) for i in raw.get("merged_ids", []))})
    return row


def aliases(p):
    for alias in p["merged_ids"]:
        yield "id:" + alias
    for k in ("doi", "arxiv_id"):
        if p[k]:
            yield k + ":" + p[k]
    key = "".join(tokens(p["title"]))
    if key:
        yield "title:" + key


def merge(records):
    """Union aliases, even when a later entry joins two existing clusters."""
    rows, groups, index = [], {}, {}
    for raw in records:
        r = normalize(raw)
        if re.match(r"^(?:retracted:|retraction(?: note)?[: ])", r["title"], re.I):
            continue
        keys = set(aliases(r))
        hits = sorted({index[k] for k in keys if k in index})
        if not hits:
            root = len(rows)
            groups[root] = set()
            rows.append(r)
        else:
            root = hits[0]
            base = rows[root]
            for j in hits[1:]:
                keys.update(groups.pop(j))
            for other in [rows[j] for j in hits[1:]] + [r]:
                for k in (*TEXT, "year"):
                    if not base[k] or (k == "abstract" and len(other[k]) > len(base[k])):
                        base[k] = other[k]
                base["paths"] = sorted(set(base["paths"]) | set(other["paths"]))
                base["merged_ids"] = sorted(set(base["merged_ids"]) | set(other["merged_ids"]))
        groups[root].update(keys)
        for k in keys:
            index[k] = root
    return [rows[i] for i in groups]


class BM25:
    def __init__(self, docs):
        self.docs = [Counter(tokens(d)) for d in docs]
        self.n = len(self.docs)
        self.df = Counter(t for doc in self.docs for t in doc)
        self.length = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.length) / max(1, self.n) or 1

    def score(self, query):
        terms = sorted(set(tokens(query)))
        idf = {t: math.log(1 + (self.n - self.df[t] + .5) / (self.df[t] + .5)) for t in terms}
        return [sum(idf[t] * d[t] * 2.5 / (d[t] + 1.5 * (.25 + .75 * size / self.avg))
                    for t in terms if t in d) for d, size in zip(self.docs, self.length)]


def retrieve(rows, bank, expand=True, use_structure=True):
    """Keep route-level matches. No readership fields enter query construction."""
    fields = ("title", "abstract")
    direct = [" ".join(p[k] for k in fields) for p in rows]
    base = BM25(direct)
    richer = BM25([d + " " + " ".join(p[k] for k in ("problem", "mechanism", "fingerprint"))
                   for d, p in zip(direct, rows)])
    matches = [[] for _ in rows]
    for q in bank:
        for route in ROUTES if expand else ("direct",):
            if not q[route]:
                continue
            engine = base if route == "direct" or not use_structure else richer
            scores = engine.score(q[route])
            terms = set(tokens(q[route]))
            ordered = sorted((i for i, v in enumerate(scores) if v > 0),
                             key=lambda i: (-scores[i], rows[i]["id"]))
            for rank, i in enumerate(ordered, 1):
                # Weighted reciprocal rank fusion, with a score ratio for weak matches.
                ratio = scores[i] / scores[ordered[0]]
                weight = 1.15 if route == "direct" else 1
                coverage = len(terms.intersection(engine.docs[i])) / max(1, len(terms))
                gain = weight * (.2 + .8 * coverage) * (.3 + .7 * ratio) * 11 / (10 + rank)
                if len(terms) > 1 and len(terms.intersection(engine.docs[i])) == 1:
                    gain *= .35  # A lone shared word is a weak analogy, still recoverable.
                matches[i].append(dict(q=q["id"], route=route, rank=rank, gain=round(gain, 6)))
    pool = []
    for p, hits in zip(rows, matches):
        if not hits:
            continue
        hits.sort(key=lambda h: -h["gain"])
        score = hits[0]["gain"] + .2 * sum(h["gain"] for h in hits[1:4])
        pool.append(dict(p, hits=hits, score=round(score, 6)))
    return sorted(pool, key=lambda p: (-p["score"], p["id"]))


def feedback(items):
    out = {}
    if not isinstance(items, list):
        raise ValueError("Feedback must be a JSON list")
    for f in items:
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not f["id"]:
            raise ValueError("Feedback requires a paper id")
        row = {"id": f["id"]}
        for k in ("read", "interest", "expected", "learned"):
            v = f.get(k)
            if v is not None and type(v) is not bool:
                raise ValueError("Feedback must be boolean or null")
            row[k] = v
        row["note"] = f.get("note", "")
        if not isinstance(row["note"], str):
            raise ValueError("Note must be text")
        out[row["id"]] = row
    return out


def shortlist(pool, bank, excluded, budget):
    """Give each question one slot if possible. Exclusions are explicit reads."""
    eligible = [p for p in pool if not excluded.intersection(p["merged_ids"])]
    keep = {}
    for q in bank:
        candidates = ((h["gain"], p) for p in eligible for h in p["hits"] if h["q"] == q["id"])
        best = max(candidates, default=None, key=lambda pair: pair[0])
        if best:
            keep[best[1]["id"]] = best[1]
    for p in eligible:
        if len(keep) >= budget:
            break
        keep[p["id"]] = p
    return sorted(keep.values(), key=lambda p: (-p["score"], p["id"]))[:budget]


def select(options, bank, limit, preferences="", past=None, history=()):
    """Late, bounded boosts. Ignore notes and non-response for ranking."""
    past = past or {}
    by_q = {q["id"]: q for q in bank}
    if not options:
        return []
    affinity = Counter()
    for item in history:
        signal = next((past[k] for k in [item["id"], *item["merged_ids"]] if k in past), {})
        for k, gain in (("interest", .03), ("expected", .03), ("learned", .06)):
            if signal.get(k) is not None:
                affinity[item["hits"][0]["q"]] += gain if signal[k] else -gain
    prior = BM25([p["title"] + " " + p["abstract"] for p in options]).score(preferences)
    peak = max(prior) or 1
    pool = []
    for p, pref in zip(options, prior):
        h = p["hits"][0]
        q = by_q[h["q"]]
        lane = q["lane"]
        if lane == "focus" and h["route"] != "direct":
            lane = "learn"
        extra = max(-.12, min(.12, affinity[q["id"]])) + .16 * pref / peak
        pool.append(dict(p, question=q["question"], lane=lane, match=q["id"],
                         adjusted=round(p["score"] + extra, 6)))
    chosen, seen = [], Counter()
    while pool and len(chosen) < limit:
        priority = next((l for l in LANES if not any(x["lane"] == l for x in chosen)
                         and any(x["lane"] == l for x in pool)), None)
        best = max((x for x in pool if not priority or x["lane"] == priority),
                   key=lambda x: x["adjusted"] / (1 + .6 * seen[x["match"]]))
        chosen.append(best)
        seen[best["match"]] += 1
        pool.remove(best)
    return chosen


def revisit(rows, query, past, limit=5, notes=False):
    """Deliberately include read papers again. Only a local request can match notes."""
    docs = []
    for paper in rows:
        fields = [paper[key] for key in ("title", "abstract", "fingerprint", "mechanism", "problem")]
        if notes:
            fields.extend(past.get(i, {}).get("note", "") for i in paper["merged_ids"])
        docs.append(" ".join(fields))
    scores = BM25(docs).score(query)
    order = sorted(range(len(rows)), key=lambda i: (-scores[i], rows[i]["id"]))
    return [dict(id=rows[i]["id"], title=rows[i]["title"], url=rows[i]["url"],
                 read=any(past.get(k, {}).get("read") is True for k in rows[i]["merged_ids"]))
            for i in order if scores[i] > 0][:limit]
