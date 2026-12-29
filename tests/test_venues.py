"""Offline replay of the bounded venue and subject collectors."""
import json
import unittest
from unittest.mock import patch
from paperdetour import venues


class VenuesTest(unittest.TestCase):
    def test_explicit_venues_only(self):
        self.assertEqual((len(venues.JOURNALS), len(venues.CONFERENCES), len(venues.CATEGORIES)),
                         (22, 9, 3))
        for name in venues.JOURNALS + ("Nature Medicine", "Radiology: Artificial Intelligence"):
            self.assertEqual(venues.match({"venue": name}), "journal")
        for name in venues.CONFERENCES + (
            "2026 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)",
            "Proceedings of the 40th International Conference on Machine Learning",
            "Medical Image Computing and Computer Assisted Intervention – MICCAI 2026",
            "ECCV 2026",
        ):
            self.assertEqual(venues.match({"venue": name}), "conference")
        for name in ("Nature Reviews", "CVPR Workshop", "ICML Notes", "Science Advances",
                     "Radiology: Imaging Cancer", "arXiv", "arXiv CVPR", "JAMA"):
            self.assertFalse(venues.match({"venue": name}))
        self.assertFalse(venues.match({"source": "arxiv", "venue": "CVPR"}))
        self.assertFalse(venues.match({"url": "https://arxiv.org/abs/2304.12345", "venue": "CVPR"}))
        self.assertEqual(venues.match({"venue": "CVPR", "arxiv_id": "2304.12345",
                                      "url": "https://doi.org/10.1234/abcd"}), "conference")

    @patch("paperdetour.venues.time.sleep")
    @patch("paperdetour.venues.sources._download")
    def test_venue_sweeps_and_failures(self, request, sleep):
        article = dict(title="Peer reviewed paper", source="MED", id="51",
                       journalInfo={"journal": {"title": "Nature Medicine", "medlineAbbreviation": "Nat Med"}},
                       firstPublicationDate="2026-12-24")
        paper = {"title": ["Example"], "container-title": ["CVPR 2026"],
                 "issued": {"date-parts": [[2026, 12, 24]]}, "DOI": "10.1000/xyz"}
        data = json.dumps({"message": {"items": [paper, dict(paper, **{
            "DOI": "10.1000/abc", "container-title": ["Not CVPR"]})]}})
        request.side_effect = [
            json.dumps({"resultList": {"result": [article, article, dict(
                article, id="53", firstPublicationDate="2025-01-01")]}}),
            data, OSError("secret"), "bad json",
            "<feed><entry><id>http://arxiv.org/abs/2612.12345</id><title>Example preprint</title>"
            "<published>2026-12-24</published></entry></feed>", "<feed/>", "<feed/>",
        ]
        rows, audit = venues.collect("2026-12-17", "2026-12-30")
        self.assertEqual(len(audit), 7)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["venue"], "Nat Med")
        self.assertEqual([r["paths"] for r in rows],
                         [[s + "/venues/venue"] for s in ("europepmc", "crossref", "arxiv")])
        self.assertEqual(sum("error" in x for x in audit), 2)
        self.assertNotIn("secret", str(audit))
        self.assertIn('JOURNAL:"Radiology"', request.call_args_list[0].args[1]["query"])
        self.assertIn("type:proceedings-article", request.call_args_list[1].args[1]["filter"])
        for i, category in enumerate(venues.CATEGORIES):
            self.assertIn(f"cat:{category}", request.call_args_list[i+4].args[1]["search_query"])
        self.assertEqual(sleep.call_count, 3)

    def test_invalid_window(self):
        with self.assertRaises(ValueError):
            venues.collect("2026-12-30", "2026-12-17")
        with self.assertRaises(ValueError):
            venues.collect("2026-12-17", "2026-12-30", 1024)
