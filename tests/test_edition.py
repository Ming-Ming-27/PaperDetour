import unittest
from paperdetour.edition import enrich


class EditionTest(unittest.TestCase):
    def test_chinese_and_original(self):
        paper = {"id":"x", "title":"Image registration"}
        enrich({"cards":[paper]}, {"Image registration":"图像配准"}, {})
        self.assertEqual(paper["zhTitle"],"图像配准")
        self.assertEqual(paper["title"],"Image registration")
        self.assertTrue(paper["cue"])

    def test_no_english_only_publication(self):
        with self.assertRaises(ValueError):
            enrich({"cards":[{"id":"x","title":"Example"}]}, {}, {})

    def test_editorial_priority_and_allowlist(self):
        paper = {"id":"y", "title":"Y"}
        copy = dict(lead="内容",basis="摘要",lane="learn",note="local",zhTitle="示例",cue="提示")
        enrich({"cards":[paper]}, {"Y":"机器译文"}, {"y":copy})
        self.assertEqual(paper["zhTitle"],"示例")
        self.assertNotIn("note",paper)
