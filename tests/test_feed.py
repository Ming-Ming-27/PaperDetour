from datetime import date
import json
import unittest
from unittest.mock import patch
from paperdetour.webfeed import build


class FeedTest(unittest.TestCase):
    def test_output_allowlist(self):
        row = dict(title="Medical image registration", abstract="DO_NOT_PUBLISH",
                   id="paper", url="https://example.org/paper",
                   paths=["arxiv/correspond/direct"], profile="DO_NOT_PUBLISH")
        with patch("paperdetour.webfeed.collect", return_value=([row], [])):
            feed = build(date(2026, 1, 1))
        self.assertFalse(feed["demo"])
        self.assertEqual(len(feed["cards"]), 1)
        self.assertNotIn("DO_NOT_PUBLISH", json.dumps(feed))

    def test_no_silent_sample_fallback(self):
        with patch("paperdetour.webfeed.collect", return_value=([], [])):
            with self.assertRaises(RuntimeError):
                build(date(2026, 1, 1))
