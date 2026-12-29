"""One-page, read-only metadata lookups. Only pass public search terms.

Each call makes one HTTPS request. Space consecutive arXiv calls by at least
three seconds. Empty abstracts are retained, never reconstructed from titles.
"""

import calendar
import datetime as dt
import hashlib
import html
import http.client
import urllib.request
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlencode


_ENDPOINTS = {
    "europepmc": ("www.ebi.ac.uk", "/europepmc/webservices/rest/search"),
    "arxiv": ("export.arxiv.org", "/api/query"),
    "crossref": ("api.crossref.org", "/works"),
}
_MAX_BYTES = 12 * 1024 * 1024
_TIMEOUT = 15


class SourceError(RuntimeError):
    """A request failed. Do not expose queries or response bodies in errors."""


def _download(source, params):
    host, path = _ENDPOINTS[source]
    conn = http.client.HTTPSConnection(host, timeout=_TIMEOUT)
    try:
        # No redirect following, caller-supplied headers, cookies or credentials.
        headers = {"User-Agent": "PaperDetour/0.2 (public metadata lookup)",
                   "Accept": "application/atom+xml" if source == "arxiv" else "application/json"}
        target = path + "?" + urlencode(params)
        try:
            conn.request("GET", target, headers=headers)
            response = conn.getresponse()
        except PermissionError:
            # Some managed networks allow the OS proxy only. Keep the same
            # endpoint, TLS validation, timeout and redirect policy.
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *args):
                    return None
            req = urllib.request.Request("https://" + host + target, headers=headers)
            with urllib.request.build_opener(NoRedirect).open(req, timeout=_TIMEOUT) as via_proxy:
                data = via_proxy.read(_MAX_BYTES + 1)
                if via_proxy.status != 200 or not data or len(data) > _MAX_BYTES:
                    raise SourceError(f"{source} response rejected")
                return data.decode("utf-8-sig")
        if response.status != 200:
            raise SourceError(f"{source} returned HTTP {response.status}")
        data = response.read(_MAX_BYTES + 1)
        if not data or len(data) > _MAX_BYTES:
            raise SourceError(f"{source} returned an empty or oversized response")
        return data.decode("utf-8-sig")
    finally:
        conn.close()


def _date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Expected a date in YYYY-MM-DD format")
    return dt.date.fromisoformat(value)


def _terms(query):
    if not isinstance(query, str) or len(query) > 500:
        raise ValueError("Expected up to 500 characters of public English keywords")
    words = re.findall(r"[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)*", query)
    stop = {"a", "an", "the", "in", "on", "of", "to", "and", "or", "for", "with"}
    terms = [w for w in words if w.lower() not in stop]
    if not terms or not re.search(r"[A-Za-z]", " ".join(terms)):
        raise ValueError("Provide English search terms")
    return terms


def _params(source, words, since, until, limit):
    if source == "crossref":
        return {
            "query.bibliographic": " ".join(words),
            "filter": f"type:proceedings-article,from-pub-date:{since},until-pub-date:{until}",
            "rows": limit,
            "select": "DOI,title,abstract,container-title,published,published-print,published-online,issued",
        }

    def field(term):
        if source == "arxiv":
            return f'(ti:"{term}" OR abs:"{term}")'
        return f'TITLE_ABS:"{term}"'

    # Avoid a broad OR of single words. For long lists, use adjacent phrases
    # instead of requiring every keyword to co-occur in a single abstract.
    if len(words) <= 3:
        expression = " AND ".join(field(w) for w in words)
    else:
        phrases = dict.fromkeys(a + " " + b for a, b in zip(words, words[1:]))
        expression = " OR ".join(field(p) for p in list(phrases)[:12])
    if source == "europepmc":
        return {
            "query": f"({expression}) AND FIRST_PDATE:[{since} TO {until}]",
            "format": "json", "resultType": "core", "pageSize": limit,
        }
    first, last = since.replace("-", "") + "0000", until.replace("-", "") + "2359"
    return {
        "search_query": f"({expression}) AND submittedDate:[{first} TO {last}]",
        "sortBy": "relevance", "sortOrder": "descending", "start": 0, "max_results": limit,
    }


def _text(value):
    if not isinstance(value, str):
        return ""
    # JATS markup is common in Crossref abstracts. Return plain text. A renderer
    # must still escape all fields before inserting them into an HTML document.
    value = re.sub(r"</?[A-Za-z][^<>]*>", " ", value)
    return " ".join(html.unescape(value).split())


def _doi(value):
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", _text(value).lower())
    return value if re.fullmatch(r"10\.\d{4,9}/[^\s<>]+", value) else ""


def _row(source, title, abstract, venue, date, doi="", arxiv_id="", epmc=""):
    title, doi = _text(title), _doi(doi)
    if not title:
        return None
    if arxiv_id:
        url = "https://arxiv.org/abs/" + arxiv_id
    elif doi:
        url = "https://doi.org/" + quote(doi, safe="/")
    elif epmc:
        url = "https://europepmc.org/article/" + epmc
    else:
        return None
    key = "doi:" + doi if doi else url
    result = {
        "id": hashlib.sha256(key.encode()).hexdigest()[:20],
        "title": title, "url": url, "date": date.isoformat(), "year": date.year,
        "abstract": _text(abstract), "venue": _text(venue), "source": source,
    }
    if doi:
        result["doi"] = doi
    if arxiv_id:
        result["arxiv_id"] = arxiv_id
    return result


def _europepmc(item):
    origin, accession = item.get("source", ""), item.get("id", "")
    epmc = f"{origin}/{accession}"
    if not re.fullmatch(r"[A-Za-z0-9]+/[A-Za-z0-9_.-]+", epmc) or accession in (".", ".."):
        epmc = ""
    journal = (item.get("journalInfo") or {}).get("journal") or {}
    return _row("europepmc", item.get("title"), item.get("abstractText"),
                journal.get("title") or item.get("journalTitle") or journal.get("medlineAbbreviation"),
                _date(item.get("firstPublicationDate")), item.get("doi"), epmc=epmc)


def _arxiv(entry):
    uri = (entry.findtext("{*}id") or "").strip()
    match = re.fullmatch(
        r"https?://arxiv\.org/abs/(\d{4}\.\d{4,5}|[a-zA-Z.-]+/\d{7})(?:v\d+)?", uri)
    if not match:
        return None
    return _row("arxiv", entry.findtext("{*}title"), entry.findtext("{*}summary"),
                "arXiv", _date((entry.findtext("{*}published") or "")[:10]),
                entry.findtext("{*}doi"), arxiv_id=match.group(1))


def _crossref(item, end):
    # Partial dates use a lower-bound ISO day plus a precision flag. Never
    # assume a paper falls within a short window from its year alone.
    parts = next(item[k]["date-parts"][0] for k in
                 ("published", "published-print", "published-online", "issued")
                 if (item.get(k) or {}).get("date-parts"))
    if len(parts) not in (1, 2, 3):
        return None
    date = dt.date(*(parts + [1] * (3 - len(parts))))
    if len(parts) == 1 and dt.date(date.year, 12, 31) > end:
        return None
    if len(parts) == 2 and date.replace(day=calendar.monthrange(*parts)[1]) > end:
        return None
    row = _row("crossref", item["title"][0], item.get("abstract"),
               (item.get("container-title") or [""])[0], date, item.get("DOI"))
    if row and len(parts) < 3:
        row["date_precision"] = "year" if len(parts) == 1 else "month"
    return row


def _parse(source, data, end):
    if source == "arxiv":
        if re.search(r"<!DOCTYPE|<!ENTITY|\x00", data, re.I):
            raise ValueError("Unexpected XML")
        feed = ET.fromstring(data)
        if feed.tag.rsplit("}", 1)[-1] != "feed":
            raise ValueError("Expected an Atom feed")
        items = feed.findall("{*}entry")
        if any((entry.findtext("{*}title") or "").strip().lower() == "error" for entry in items):
            raise ValueError("arXiv rejected the query")
        parse = _arxiv
    else:
        obj = json.loads(data)
        if source == "crossref":
            items = obj["message"]["items"]
            parse = lambda item: _crossref(item, end)
        else:
            items = obj["resultList"]["result"]
            parse = _europepmc
        if not isinstance(items, list):
            raise ValueError("Expected a metadata list")
    for item in items:
        try:
            row = parse(item)
        except (ValueError, OverflowError, TypeError, KeyError, IndexError, AttributeError, StopIteration):
            continue
        if row:
            yield row


def fetch(source, query, since, until, limit):
    """Fetch up to limit unique papers in an inclusive ISO calendar window.

    Supported sources are europepmc, arxiv and crossref (proceedings articles).
    Invalid input raises ValueError. Failed lookups raise sanitized SourceError.
    """
    if source not in _ENDPOINTS:
        raise ValueError("Choose europepmc, arxiv or crossref")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer between 1 and 100")
    start, end = _date(since), _date(until)
    if start > end:
        raise ValueError("since must not be after until")
    params = _params(source, _terms(query), since, until, limit)
    try:
        data = _download(source, params)
        rows = {}
        for row in _parse(source, data, end):
            if since <= row["date"] <= until:
                rows.setdefault(row["id"], row)
                if len(rows) == limit:
                    break
        return list(rows.values())
    except SourceError:
        raise
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError,
            ET.ParseError, RecursionError):
        raise SourceError(f"{source} request failed or returned invalid metadata") from None
