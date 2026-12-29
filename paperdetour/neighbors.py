"""Public-paper neighbours. No profile, local library, API key or personal queries.

One PubMed ELink batch preserves one link set per seed. Europe PMC supplies
dated metadata for those IDs and a separate forward-citation search. Semantic
Scholar recommendations run independently. Each route is bounded and only
returns records with a full publication date in the requested window.
"""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import sources

_ELINK = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/elink.fcgi?"
_EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
_S2 = "https://api.semanticscholar.org/recommendations/v1/papers/forpaper/PMID:"
_BUDGET = 85
_ERRORS = (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError,
           http.client.HTTPException, RecursionError, OverflowError)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _seeds(topics, end):
    choices = {}
    for topic in topics:
        if not isinstance(topic, dict):
            continue
        m = re.fullmatch(r"https://pubmed\.ncbi\.nlm\.nih\.gov/([1-9][0-9]{0,8})/?",
                         str(topic.get("url", "")))
        key = str(topic.get("id", ""))
        if m and re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,50}", key):
            choices.setdefault(m[1], key)
    group = list(choices.items())
    if len(group) <= 4:
        return group
    offset = 4 * (end.toordinal() - 1) % len(group)
    return (group + group)[offset:offset + 4]


def _get(url, deadline):
    remaining = deadline - time.monotonic()
    if remaining < .25:
        raise TimeoutError
    req = Request(url, headers={"User-Agent": "PaperDetour/0.1 (public paper metadata)",
                                "Accept": "application/json"})
    with build_opener(_NoRedirect).open(req, timeout=min(10, remaining)) as response:
        if response.status != 200:
            raise ValueError("Unexpected response")
        buf = bytearray()
        while len(buf) <= sources._MAX_BYTES:
            if time.monotonic() >= deadline:
                raise TimeoutError
            part = response.read1(65536)
            if not part:
                return json.loads(buf)
            buf.extend(part)
    raise ValueError("Response too large")


def _links(seeds, deadline):
    # Repeated id= instead of comma separation avoids losing seed attribution.
    params = {"dbfrom": "pubmed", "db": "pubmed", "id": [i for i, _ in seeds],
              "linkname": "pubmed_pubmed", "retmode": "json"}
    sets = _get(_ELINK + urlencode(params, doseq=True), deadline)["linksets"]
    found = {}
    for group in sets:
        ids = group.get("ids", [])
        if len(ids) != 1 or group.get("dbfrom") != "pubmed" or "error" in group:
            continue
        seed = str(ids[0])
        near = {}
        for block in group.get("linksetdbs", []):
            if block.get("dbto") != "pubmed" or block.get("linkname") != "pubmed_pubmed":
                continue
            for n in block["links"]:
                if str(n) != seed and re.fullmatch(r"[1-9][0-9]{0,8}", str(n)):
                    near[str(n)] = None
        found[seed] = list(near)[:100]
    return found


def _epmc(seed, ids, since, until, limit, deadline):
    if ids is None:
        query = "CITES:" + seed + "_med"
    elif ids:
        query = "SRC:MED AND EXT_ID:(" + " OR ".join(ids) + ")"
    else:
        return []
    args = {"query": query + f" AND FIRST_PDATE:[{since} TO {until}]",
            "format": "json", "resultType": "core", "pageSize": len(ids) if ids else limit}
    data = _get(_EPMC + urlencode(args), deadline)
    entries = data["resultList"]["result"]
    if not isinstance(entries, list):
        raise ValueError("Missing Europe PMC metadata")
    out = []
    for item in entries:
        try:
            if ids is not None and (item.get("source") != "MED" or str(item["id"]) not in ids):
                continue
            if item.get("source") == "MED" and str(item["id"]) == seed:
                continue
            record = sources._europepmc(item)
            if record:
                out.append(record)
        except _ERRORS:
            continue
    if ids is not None:
        out.sort(key=lambda row: row["date"], reverse=True)
    return out


def _semantic(seed, limit, deadline):
    params = urlencode({"fields": "title,publicationDate,externalIds,abstract,venue",
                        "limit": min(100, limit * 2)}, safe=",")
    items = _get(_S2 + seed + "?" + params, deadline)["recommendedPapers"]
    if not isinstance(items, list):
        raise ValueError("Missing recommendation list")
    out = []
    for item in items:
        try:
            ids = item["externalIds"]
            pmid = str(ids.get("PubMed", ""))
            if pmid == seed:
                continue
            med = "MED/" + pmid if re.fullmatch("[1-9][0-9]{0,8}", pmid) else ""
            arx = str(ids.get("ArXiv", ""))
            if not re.fullmatch(r"[0-9]{4}\.[0-9]{4,5}(?:v[0-9]+)?", arx):
                arx = ""
            record = sources._row("semanticscholar", item["title"], item.get("abstract"),
                                  item.get("venue"), sources._date(item["publicationDate"]),
                                  ids.get("DOI"), arx, med)
            if record:
                out.append(record)
        except _ERRORS:
            continue
    return out


def _error(exc):
    if isinstance(exc, HTTPError):
        return "HTTP " + str(exc.code)
    if isinstance(exc, TimeoutError):
        return "timeout"
    return "unavailable or malformed metadata"


def collect(topics, since, until, limit=30):
    """Return path-labelled records and a per-seed audit. Limit per route per seed."""
    begin, end = sources._date(since), sources._date(until)
    if begin > end or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Expected an inclusive date range and limit of 1 to 100")
    seeds = _seeds(topics, end)
    if not seeds:
        return [], []
    deadline = time.monotonic() + _BUDGET

    def run(semantic):
        rows, audit = [], []
        links, link_error = {}, "missing link set"
        if not semantic:
            try:
                links = _links(seeds, deadline)
            except _ERRORS as exc:
                link_error = _error(exc)
        providers = ("semanticscholar",) if semantic else ("pubmed", "europepmc")
        # Independent provider clocks. Europe PMC also resolves PubMed identifiers.
        ready = 0
        for seed, topic in seeds:
            for source in providers:
                route = "cites" if source == "europepmc" else "similar"
                log = {"source": source, "question": topic, "route": route}
                audit.append(log)
                if source == "pubmed" and seed not in links:
                    log["error"] = link_error
                    continue
                try:
                    if max(ready, time.monotonic()) >= deadline:
                        raise TimeoutError
                    time.sleep(max(0, ready - time.monotonic()))
                    ready = time.monotonic() + (1.1 if semantic else .35)
                    if semantic:
                        found = _semantic(seed, limit, deadline)
                    else:
                        ids = links[seed] if source == "pubmed" else None
                        found = _epmc(seed, ids, since, until, limit, deadline)
                    keep = {}
                    for row in found:
                        if since <= row["date"] <= until:
                            row.update(source=source, paths=[f"{source}/{topic}/{route}"],
                                       origin=source + " · metadata")
                            keep.setdefault(row["id"], row)
                        if len(keep) == limit:
                            break
                    log["count"] = len(keep)
                    rows.extend(keep.values())
                except _ERRORS as exc:
                    log["error"] = _error(exc)
        return rows, audit

    with ThreadPoolExecutor(max_workers=2) as pool:
        (med, ma), (s2, sa) = pool.map(run, (False, True))
    return med + s2, ma + sa
