"""Additional bounded venue and subject sweeps. A category is never an acceptance."""
import http.client
import json
import re
import time
import xml.etree.ElementTree as ET

from . import sources

JOURNALS = (
    "Med Image Anal", "Radiology", "Radiol Artif Intell", "IEEE Trans Med Imaging",
    "J Nucl Med", "Eur J Nucl Med Mol Imaging", "Nat Biomed Eng", "Nat Med",
    "Nat Methods", "NPJ Digit Med", "Nat Commun", "Nat Mach Intell", "Nature", "Science",
    "Lancet Digit Health", "NEJM AI", "Nat Comput Sci", "IEEE Trans Pattern Anal Mach Intell",
    "Nat Cancer", "JAMA Surg", "Am J Surg", "Gastroenterology",
)
CONFERENCES = ("ICLR", "MICCAI", "ECCV", "CVPR", "ICCV", "NeurIPS", "ICML", "MIDL", "IPMI")
CATEGORIES = ("cs.CV", "eess.IV", "physics.med-ph")


def _norm(name):
    return re.sub("[^a-z0-9]+", " ", (name or "").casefold()).strip()


_JOURNAL = {_norm(j) for j in JOURNALS + (
    "Medical Image Analysis", "Radiology Artificial Intelligence",
    "IEEE Transactions on Medical Imaging", "Journal of Nuclear Medicine",
    "Journal of Nuclear Medicine Official Publication Society of Nuclear Medicine",
    "European Journal of Nuclear Medicine and Molecular Imaging",
    "Nature Biomedical Engineering", "Nature Medicine", "Nature Methods",
    "npj Digital Medicine", "Nature Communications", "Nature Machine Intelligence",
    "The Lancet Digital Health", "Lancet Digital Health", "Nature Computational Science",
    "IEEE Transactions on Pattern Analysis and Machine Intelligence",
    "Nature Cancer", "JAMA Surgery", "American Journal of Surgery",
    "The American Journal of Surgery", "Science New York NY",
)}
_CONFERENCE = {_norm(c) for c in CONFERENCES + (
    "International Conference on Learning Representations",
    "Medical Image Computing and Computer Assisted Intervention",
    "International Conference on Medical Image Computing and Computer Assisted Intervention",
    "European Conference on Computer Vision",
    "Conference on Computer Vision and Pattern Recognition",
    "International Conference on Computer Vision",
    "Advances in Neural Information Processing Systems",
    "Conference on Neural Information Processing Systems",
    "International Conference on Machine Learning",
    "Medical Imaging with Deep Learning",
    "International Conference on Medical Imaging with Deep Learning",
    "Information Processing in Medical Imaging",
)}


def match(row):
    """Only exact venue names including explicit, common proceedings variants."""
    name = _norm(row.get("venue"))
    if (row.get("source") in ("arxiv", "preprint") or
            (row.get("url") or "").startswith(("https://arxiv.org/", "http://arxiv.org/"))):
        return ""
    if name in _JOURNAL:
        return "journal"
    name = re.sub(r"^(?:proceedings of (?:the )?)?(?:20\d\d |[0-9]+(?:st|nd|rd|th) )?(?:ieee (?:cvf )?)?", "", name)
    name = re.sub(r" 20\d\d$", "", name)
    if name in _CONFERENCE:
        return "conference"
    for short, full in (("cvpr", "conference on computer vision and pattern recognition"),
                        ("iccv", "international conference on computer vision"),
                        ("miccai", "medical image computing and computer assisted intervention")):
        if name == full + " " + short:
            return "conference"
    return ""


def _rows(source, data, end):
    if source != "europepmc":
        yield from sources._parse(source, data, end)
        return
    # MEDLINE abbreviations are the identifiers used by the journal queries.
    # Prefer the indexed abbreviation to a verbose title with publisher suffixes.
    result = json.loads(data)["resultList"]["result"]
    if not isinstance(result, list):
        raise ValueError("Expected a metadata list")
    for item in result:
        try:
            paper = sources._europepmc(item)
            journal = (item.get("journalInfo") or {}).get("journal") or {}
            abbreviation = journal.get("medlineAbbreviation")
            if paper and abbreviation and _norm(abbreviation) in _JOURNAL:
                paper["venue"] = abbreviation
            if paper:
                yield paper
        except (ValueError, KeyError, TypeError, AttributeError):
            continue


def _plan(since, until, limit):
    journals = " OR ".join(f'JOURNAL:"{j}"' for j in JOURNALS)
    terms = " OR ".join(f'TITLE_ABS:"{s}"' for s in (
        "imaging", "image", "radiology", "radiomics", "MRI", "ultrasound",
        "deep learning", "machine learning", "artificial intelligence", "multimodal", "dataset",
    ))
    yield "europepmc", "journal", {
        "query": f"SRC:MED AND FIRST_PDATE:[{since} TO {until}] AND ({journals}) AND ({terms})",
        "resultType": "core", "format": "json", "pageSize": limit,
    }
    # Bibliographic search is approximate. Check the container name after download.
    for group in ("Computer Vision", "Medical Image Computing", "Machine Learning"):
        params = sources._params("crossref", [group], since, until, limit)
        params["query.container-title"] = params.pop("query.bibliographic")
        yield "crossref", "conference", params
    first, last = since.replace("-", "") + "0000", until.replace("-", "") + "2359"
    for category in CATEGORIES:
        yield "arxiv", category, {
            "search_query": f"cat:{category} AND submittedDate:[{first} TO {last}]",
            "sortBy": "submittedDate", "sortOrder": "descending", "start": 0, "max_results": limit,
        }


def collect(since, until, limit=60):
    """One page per search, independent of topic keywords or private reading data."""
    end = sources._date(until)
    if sources._date(since) > end or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Expected an inclusive date range and a page size between 1 and 100")
    rows, audit = [], []
    last = time.monotonic()
    for source, target, params in _plan(since, until, limit):
        if source == "arxiv":
            time.sleep(max(0, 3.1 - (time.monotonic() - last)))
            last = time.monotonic()
        entry = dict(source=source, question="venues", route="venue", target=target)
        audit.append(entry)
        try:
            data = sources._download(source, params)
            batch = {}
            for row in _rows(source, data, end):
                if not since <= row["date"] <= until:
                    continue
                if source != "arxiv" and match(row) != target:
                    continue
                row["paths"] = [f"{source}/venues/venue"]
                row["origin"] = source + " · metadata"
                batch.setdefault(row["id"], row)
                if len(batch) >= limit:
                    break
            entry["count"] = len(batch)
            rows.extend(batch.values())
        except (sources.SourceError, OSError, http.client.HTTPException, ValueError,
                KeyError, TypeError, ET.ParseError, RecursionError):
            entry["error"] = f"{source} venue lookup failed"
    return rows, audit
