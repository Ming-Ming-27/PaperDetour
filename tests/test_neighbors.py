"""No live requests. Exercise the public-seed contract with synthetic payloads."""
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from paperdetour import core, neighbors


START, END = "2026-12-17", "2026-12-30"


def seed(number):
    return {"id": "topic" + str(number), "url": f"https://pubmed.ncbi.nlm.nih.gov/{number}/",
            "note": "never shared", "query": "private text"}


def article(i, date=END):
    return {"source": "MED", "id": str(i), "doi": f"10.1234/{i}",
            "title": f"Paper {i}", "abstractText": "Evidence", "firstPublicationDate": date}


def fixture(url, deadline):
    host, query = urlsplit(url).hostname, parse_qs(urlsplit(url).query)
    if host == "eutils.ncbi.nlm.nih.gov":
        return {"linksets": [{"dbfrom": "pubmed", "ids": [i], "linksetdbs": [
            {"dbto": "pubmed", "linkname": "pubmed_pubmed",
             "links": [i, "3", "4", "5", "6", "7", "1 OR everything"]}]}
            for i in query["id"]]}
    if host == "www.ebi.ac.uk":
        items = [article(3, START), article(3, START), article(4, "2026-12-16"),
                 article(5, "2026-12-31"), article(6, "2026"), article(7), article(8)]
        if query["query"][0].startswith("CITES:"):
            items = [article(9), article(10, "2026-12-01")]
        return {"resultList": {"result": items}}
    if host == "api.semanticscholar.org":
        return {"recommendedPapers": [
            {"externalIds": {"DOI": "10.1234/3"}, "title": "Paper 3", "publicationDate": START},
            {"externalIds": {"PubMed": "20"}, "title": "Paper 20", "publicationDate": END},
            {"externalIds": {"ArXiv": "2612.12345"}, "title": "Paper Z", "publicationDate": END},
            {"externalIds": {"ArXiv": "../escape"}, "title": "Unsafe", "publicationDate": END},
            {"externalIds": {"PubMed": "1"}, "title": "Seed", "publicationDate": START},
            {"externalIds": {"DOI": "10.1234/5"}, "title": "Partial", "publicationDate": None},
            {"externalIds": {"PubMed": "12"}, "title": "Old", "publicationDate": "2026-12-16"}
        ]}
    raise AssertionError(host)


@patch("paperdetour.neighbors.time.sleep")
class NeighborsTests(TestCase):
    def test_seed_scope_window_and_paths(self, sleep):
        with patch.object(neighbors, "_get", side_effect=fixture) as get:
            rows, audit = neighbors.collect([seed(1), seed(1)], START, END)
        self.assertEqual([a["count"] for a in audit], [2, 1, 3])
        self.assertEqual(len(rows), 6)
        self.assertEqual(len(core.merge(rows)), 5)
        paper = next(row for row in core.merge(rows) if row["title"] == "Paper 3")
        self.assertEqual(paper["paths"], ["pubmed/topic1/similar", "semanticscholar/topic1/similar"])
        self.assertTrue(any(r["paths"] == ["europepmc/topic1/cites"] for r in rows))
        self.assertTrue(all(START <= r["date"] <= END for r in rows))
        self.assertTrue(any(r["url"] == "https://arxiv.org/abs/2612.12345" for r in rows))
        self.assertTrue(any(r["url"] == "https://europepmc.org/article/MED/20" for r in rows))
        for call in get.call_args_list:
            self.assertNotRegex(call.args[0], "never|private|everything")

    def test_distinct_rotation_and_batched_elink(self, sleep):
        topics = [seed(i) for i in range(10, 18)]
        groups = []
        for end in [END, "2026-12-31"]:
            with patch.object(neighbors, "_get", side_effect=fixture) as get:
                rows, audit = neighbors.collect(topics, START, end, limit=1)
            self.assertEqual(len(audit), 12)
            self.assertTrue(all(a["count"] <= 1 for a in audit))
            elinks = [c.args[0] for c in get.call_args_list if "elink.fcgi" in c.args[0]]
            self.assertEqual(len(elinks), 1)
            groups.append(set(parse_qs(urlsplit(elinks[0]).query)["id"]))
        self.assertEqual(len(groups[0] | groups[1]), 8)

    def test_errors_are_distinct_from_empty_lookups(self, sleep):
        def offline(url, deadline):
            if "elink" in url:
                raise HTTPError(url, 429, "private details", None, None)
            if "semanticscholar" in url:
                return {"recommendedPapers": []}
            return fixture(url, deadline)

        with patch.object(neighbors, "_get", side_effect=offline):
            rows, audit = neighbors.collect([seed(1)], START, END)
        self.assertEqual(audit[0]["error"], "HTTP 429")
        self.assertEqual(audit[1]["count"], 1)
        self.assertEqual(audit[2]["count"], 0)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("private", str(audit))

    def test_invalid_input_and_timeout(self, sleep):
        with patch.object(neighbors, "_get") as get:
            for url in ["https://pubmed.ncbi.nlm.nih.gov/1/?x=2",
                        "https://pubmed.ncbi.nlm.nih.gov" + "@bad.example/1234/", "PMID:12"]:
                self.assertEqual(neighbors.collect([{"id": "bad", "url": url}], START, END), ([], []))
            with self.assertRaises(ValueError):
                neighbors.collect([seed(1)], END, START)
            get.assert_not_called()
        with patch.object(neighbors, "_BUDGET", 0), patch.object(neighbors, "build_opener") as opener:
            rows, audit = neighbors.collect([seed(1)], START, END)
            self.assertEqual(rows, [])
            self.assertEqual([a["error"] for a in audit], ["timeout"] * 3)
            opener.assert_not_called()
