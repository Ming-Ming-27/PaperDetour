"""Synthetic provider fixtures. No network, API keys or publisher abstracts."""

import json
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from paperdetour import sources


class SourceTests(unittest.TestCase):
    def setUp(self):
        mock = patch.object(sources.http.client, "HTTPSConnection")
        self.https = mock.start()
        self.addCleanup(mock.stop)
        self.conn = self.https.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200

    def fetch(self, source, body, query="feature matching", limit=10):
        if not isinstance(body, str):
            body = json.dumps(body)
        self.response.read.return_value = body.encode()
        return sources.fetch(source, query, "2024-02-01", "2024-02-29", limit)

    def params(self):
        method, path = self.conn.request.call_args.args
        self.assertEqual(method, "GET")
        self.assertFalse(urlsplit(path).netloc)
        return dict((k, v[0]) for k, v in parse_qs(urlsplit(path).query).items())

    def test_europepmc(self):
        a = {"source": "MED", "id": "1234", "title": "Mock <b>title</b>",
             "abstractText": "<p>One &amp; two.</p>", "doi": "DOI:10.9999/TEST",
             "firstPublicationDate": "2024-02-01",
             "journalInfo": {"journal": {"title": "Example Journal"}}}
        items = [a, a, {}, dict(a, id="5678", doi="", abstractText=None),
                 dict(a, id="9999", doi="", firstPublicationDate="2024-03-01")]
        rows = self.fetch("europepmc", {"resultList": {"result": items}})
        self.https.assert_called_once_with("www.ebi.ac.uk", timeout=15)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["year"], 2024)
        self.assertEqual(rows[0]["venue"], "Example Journal")
        self.assertEqual(rows[0]["abstract"], "One & two.")
        self.assertEqual(rows[0]["title"], "Mock title")
        self.assertEqual(rows[0]["url"], "https://doi.org/10.9999/test")
        self.assertEqual(rows[1]["url"], "https://europepmc.org/article/MED/5678")
        self.assertEqual(rows[1]["abstract"], "")
        self.assertIn('TITLE_ABS:"feature" AND TITLE_ABS:"matching"', self.params()["query"])
        self.assertIn("FIRST_PDATE:[2024-02-01 TO 2024-02-29]", self.params()["query"])
        self.conn.close.assert_called_once()

    def test_arxiv(self):
        fixture = """<feed xmlns="http://www.w3.org/2005/Atom"
                        xmlns:arxiv="http://arxiv.org/schemas/atom">
          <entry><id>http://arxiv.org/abs/2402.12345v2</id>
            <published>2024-02-29T23:59:00Z</published><title>Example</title>
            <summary>One   two</summary><arxiv:doi>10.9999/X</arxiv:doi></entry>
          <entry><id>https://arxiv.org/abs/cs/1234567v3</id>
            <published>2024-02-14T18:00:00Z</published><title>Archive</title></entry>
          <entry><id>https://example.org/abs/2402.99999</id>
            <published>2024-02-07</published><title>Invalid host</title></entry>
        </feed>"""
        rows = self.fetch("arxiv", fixture, "feature matching optical flow")
        self.https.assert_called_once_with("export.arxiv.org", timeout=15)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["url"], "https://arxiv.org/abs/2402.12345")
        self.assertEqual(rows[0]["arxiv_id"], "2402.12345")
        self.assertEqual(rows[0]["doi"], "10.9999/x")
        self.assertEqual(rows[0]["abstract"], "One two")
        self.assertEqual(rows[1]["arxiv_id"], "cs/1234567")
        params = self.params()
        self.assertIn('ti:"optical flow"', params["search_query"])
        self.assertIn('abs:"feature matching"', params["search_query"])
        self.assertIn("submittedDate:[202402010000 TO 202402292359]", params["search_query"])

    def test_crossref(self):
        a = {"title": ["Conference example"], "container-title": ["MockConf"],
             "DOI": "10.9999/ABC", "URL": "https://example.invalid",
             "abstract": "<jats:p>Example only</jats:p>",
             "published": {"date-parts": [[2024, 2, 29]]}}
        b = dict(a, DOI="10.9999/M", published={"date-parts": [[2024, 2]]})
        c = dict(a, DOI="10.9999/Y", published={"date-parts": [[2024]]})
        rows = self.fetch("crossref", {"message": {"items": [{}, c, a, b]}})
        self.https.assert_called_once_with("api.crossref.org", timeout=15)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["venue"], "MockConf")
        self.assertEqual(rows[0]["abstract"], "Example only")
        self.assertEqual(rows[0]["url"], "https://doi.org/10.9999/abc")
        self.assertEqual(rows[1]["date_precision"], "month")
        self.assertEqual(self.params()["filter"],
                         "type:proceedings-article,from-pub-date:2024-02-01,until-pub-date:2024-02-29")
        self.assertEqual(self.params()["query.bibliographic"], "feature matching")

    def test_limit_and_empty_results(self):
        records = [{"title": "example", "doi": f"10.9999/id{n}",
                    "firstPublicationDate": "2024-02-05"} for n in range(3)]
        rows = self.fetch("europepmc", {"resultList": {"result": records}}, limit=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.params()["pageSize"], "1")
        self.assertEqual(self.fetch("arxiv", "<feed/>"), [])
        self.assertEqual(self.fetch("crossref", {"message": {"items": []}}), [])

    def test_invalid_arguments_do_not_connect(self):
        for options in ({"limit": True}, {"limit": 101}, {"limit": 0}, {"since": "2024-02-30"},
                        {"since": "2024-05-12"}, {"until": "20240208"}, {"query": "   "},
                        {"source": "https://example.com/"}):
            args = dict(source="arxiv", query="tests", since="2024-02-01", until="2024-02-08", limit=5)
            with self.subTest(options=options), self.assertRaises(ValueError):
                sources.fetch(**{**args, **options})
        self.https.assert_not_called()

    def test_provider_errors_do_not_expose_input(self):
        for source, raw in (("europepmc", "not JSON"), ("crossref", {"message": {}}),
                            ("arxiv", "<feed><entry><title>Error</title></entry></feed>"),
                            ("arxiv", "<!DOCTYPE feed><feed/>"), ("arxiv", "<feed>")):
            with self.subTest(source=source), self.assertRaises(sources.SourceError) as error:
                self.fetch(source, raw, query="secretquery")
            self.assertNotIn("secretquery", str(error.exception))
        self.conn.request.side_effect = TimeoutError("secretquery")
        with self.assertRaises(sources.SourceError) as error:
            self.fetch("arxiv", "<feed/>")
        self.assertNotIn("secretquery", str(error.exception))

    def test_redirect_not_followed(self):
        self.response.status = 302
        with self.assertRaisesRegex(sources.SourceError, "HTTP 302"):
            self.fetch("arxiv", "<feed/>")
        self.https.assert_called_once()
        self.response.read.assert_not_called()
        self.conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
