"""Read local upstream exports, without network calls or upstream dependencies.

Only use exports you are allowed to read. Importing bibliographic fields does
not independently verify publication status or grant redistribution rights.
"""

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _record(title, *, doi="", arxiv="", url="", date="", abstract="", venue=""):
    """Prefer bibliographic IDs. Never use a database row ID or benchmark label."""
    title = _text(title)
    if not title:
        return None
    doi = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", _text(doi), flags=re.I)
    arxiv = re.sub(r"^(?:arxiv:\s*|https?://arxiv\.org/(?:abs|pdf)/)", "",
                   _text(arxiv), flags=re.I).removesuffix(".pdf")
    if not re.fullmatch(r"10\.\d{4,9}/[^\s<>]+", doi):
        doi = ""
    if not re.fullmatch(r"(?:\d{4}\.\d{4,5}|[a-zA-Z.-]+/\d{7})(?:v\d+)?", arxiv):
        arxiv = ""
    extra = {}
    if arxiv:
        extra["arxiv_id"] = arxiv
        url = "https://arxiv.org/abs/" + arxiv
        uid = "arxiv:" + re.sub(r"v\d+$", "", arxiv)
    if doi:
        extra["doi"] = doi.lower()
        url = "https://doi.org/" + quote(doi, safe="/:().-_")
        uid = "doi:" + doi.lower()
    if not doi and not arxiv:
        normalized = " ".join(title.casefold().split())
        uid = "title:" + hashlib.sha256(normalized.encode()).hexdigest()[:24]
        # A lookup link, not a claim that a specific record has been resolved.
        if not url:
            url = "https://www.semanticscholar.org/search?q=" + quote(title, safe="")
    year = re.match(r"^(\d{4})(?:\D|$)", str(date))
    return dict(id=uid, title=title, url=url, year=int(year[1]) if year else 0,
                abstract=_text(abstract), venue=_text(venue), **extra)


def paperflow(path):
    """Read OpenRaiser/PaperFlow's data/paperflow.db. Require a DOI or arXiv ID.

    Only the physical papers table is consulted, never user or behavior data.
    Records with missing or unrecognized public identifiers are omitted.
    """
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    result = []
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA query_only = ON")
        db.execute("PRAGMA trusted_schema = OFF")
        if not db.execute("SELECT 1 FROM main.sqlite_master WHERE type='table' "
                          "AND name='papers' AND sql LIKE 'CREATE TABLE%'").fetchone():
            raise ValueError("Expected a PaperFlow papers table")
        for title, doi, arxiv, date, abstract, venue in db.execute(
            "SELECT title, doi, arxiv_id, publish_date, abstract, venue FROM main.papers"
        ):
            record = _record(title, doi=doi, arxiv=arxiv, date=date,
                             abstract=abstract, venue=venue)
            if record and ("doi" in record or "arxiv_id" in record):
                result.append(record)
    return result


def _inside(root, candidate):
    resolved = candidate.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Upstream path escapes its data directory")
    return resolved


def fingerprints(path):
    """Import Same Problem, Different Field from a checkout, data/ or manifest.

    Read only MECHANISM from data/skeletons_faceted_haiku/<id>.md. No family,
    role, field or answer labels enter the record. Absent skeletons are skipped.
    """
    path = Path(path)
    if path.name == "manifest.jsonl":
        path = path.parent
    root = path.resolve(strict=True)
    if not (root / "manifest.jsonl").is_file():
        root = _inside(root, root / "data")
    manifest = _inside(root, root / "manifest.jsonl")
    folder = _inside(root, root / "skeletons_faceted_haiku")
    if not folder.is_dir():
        raise ValueError("Expected skeletons_faceted_haiku/ beside manifest.jsonl")
    result = []
    with manifest.open(encoding="utf-8-sig") as lines:
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            key = item.get("id") if isinstance(item, dict) else None
            if (not isinstance(key, str) or not re.fullmatch(r"[\w-]+", key, re.ASCII)
                    or re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", key, re.I)):
                raise ValueError(f"Invalid fingerprint ID on line {number}")
            file = _inside(folder, folder / (key + ".md"))
            if not file.is_file():
                continue
            mechanism = next((s.partition(":")[2].strip() for s in
                              file.read_text(encoding="utf-8-sig").splitlines()
                              if s.startswith("MECHANISM:")), "")
            url = _text(item.get("source_url"))
            source = urlsplit(url)
            if not (mechanism and source.scheme in {"http", "https"} and source.hostname):
                continue
            if source.username is not None or source.query or source.fragment:
                continue
            doi = unquote(source.path.lstrip("/")) if source.hostname == "doi.org" else ""
            arxiv = ""
            if source.hostname in {"arxiv.org", "ar5iv.labs.arxiv.org"}:
                arxiv = re.sub(r"^/(abs|pdf|html)/", "", source.path)
            record = _record(item.get("title"), doi=doi, arxiv=arxiv, url=url,
                             date=item.get("year"))
            if record:
                record["mechanism"] = mechanism
                result.append(record)
    return result


def catalyst(path):
    """Import cited titles from a single Idea-Catalyst save_results JSON.

    Papers are title -> snippet-list pairs. No snippet is treated as an abstract.
    A title-based ID and search link are provisional. Never export the problem,
    private question keys, ground truth, rankings, takeaways or assessments.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not {"research_problem", "target_domain"} <= data.keys():
        raise ValueError("Expected one Idea-Catalyst result JSON object")
    result = {}

    def collect(papers):
        if not isinstance(papers, dict):
            return
        for title, snippets in papers.items():
            if isinstance(snippets, list) and all(isinstance(s, str) for s in snippets):
                record = _record(title)
                if record:
                    result.setdefault(record["id"], record)

    metadata = {"research_problem", "target_domain", "fine_grained_domain",
                "source_groundtruth", "idea_rankings"}
    for question, group in data.items():
        if question in metadata or not isinstance(group, dict):
            continue
        collect(group.get("target_domain_papers"))
        for domain, evidence in group.items():
            if domain in {"target_domain_papers", "rationale", "parent_question", "parent_assessment"}:
                continue
            if isinstance(evidence, dict) and "relevant_paper_prop" in evidence:
                collect(evidence.get("papers"))
    return list(result.values())
