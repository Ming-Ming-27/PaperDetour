from datetime import date
import json
import unittest
from unittest.mock import patch
from paperdetour.webfeed import build, preview_sentence


class FeedTest(unittest.TestCase):
    def test_preview_is_one_intact_sentence_in_opt_in_sidecar_only(self):
        sentence = "We present a new image registration method."
        row = dict(title="Medical image registration", abstract=sentence+" NEVER_PUBLISH.",
                   id="paper", url="https://example.org/paper", paths=["arxiv/correspond/direct"])
        previews = {}
        with patch("paperdetour.webfeed.collect", return_value=([row], [])):
            feed = build(date(2026, 1, 1), preview_sources=previews)
            self.assertEqual(build(date(2026, 1, 1)), feed)
        self.assertEqual(previews, {"paper": sentence})
        self.assertNotIn(sentence, json.dumps(feed))
        self.assertNotIn("NEVER_PUBLISH", json.dumps(feed))
        for bad in [None, "We propose a new method", "We present " + "word " * 21 + "here.",
                    "Results are significantly better.", "We present <script> a model."]:
            self.assertEqual(preview_sentence(bad), "")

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
