import shutil
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
import subprocess
import unittest
from paperdetour.edition import ROOT, PREVIEWS, enrich, main, valid_title


class EditionTest(unittest.TestCase):
    def test_preview_is_local_and_missing_translation_uses_original_question(self):
        sentence = "We present a new image registration method."
        paper = {"id":"x", "title":"Image registration", "question":"怎样对齐图像？",
                 "abstract":"NEVER_PUBLISH", "snippet":sentence}
        issue = {"date":"2027-01-01", "cards":[paper], "local":"NEVER_PUBLISH"}
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        with patch("paperdetour.edition.COPY", Path("copy.json")):
            Path("copy.json").write_text("{}")
            Path("feed.json").write_text(json.dumps(issue))
            PREVIEWS.parent.mkdir()
            PREVIEWS.write_text(json.dumps({"date":issue["date"], "sentences":{"x":sentence}}))
            with patch("sys.argv", ["edition","prepare"]):
                main()
            self.assertEqual(json.loads(Path("titles.json").read_text()), [paper["title"], sentence])
            prepared = Path("feed.json").read_text("utf-8")
            self.assertNotIn(sentence, prepared)
            self.assertNotIn("NEVER_PUBLISH", prepared)
            translations = {paper["title"]:"图像配准", sentence:"我们提出一种新的图像配准方法。"}
            Path("translations.json").write_text(json.dumps(translations))
            with patch("sys.argv", ["edition"]):
                main()
            public = Path("feed.json").read_text("utf-8")
            self.assertNotIn(sentence, public)
            self.assertIn(translations[sentence], public)
        for previews in [{}, {"x": sentence}]:
            result = enrich(issue, {paper["title"]:"图像配准"}, {}, previews)
            self.assertEqual(result["cards"][0]["basis"], "题录线索")
            self.assertEqual(result["cards"][0]["lead"], paper["question"])
            self.assertNotIn("NEVER_PUBLISH",json.dumps(result))

    def test_partial_edition_preserves_rank_and_local_candidates(self):
        for count in (10, 19, 20):
            with self.subTest(translated=count):
                cards = [{"id": str(i), "title": f"Image registration {i}"} for i in range(20)]
                raw = {"date": "2027-01-01", "cards": cards}
                names = {card["title"]: f"图像配准 {card['id']}" for card in cards[-count:]}
                edition = enrich(raw, names, {})
                self.assertEqual(len(raw["cards"]), 20)
                self.assertEqual(edition["cards"], cards[-count:])
                self.assertEqual(edition["date"], raw["date"])
                self.assertTrue(edition["cards"][0]["cue"])
                self.assertTrue(all(c["zhTitle"] == names[c["title"]] for c in edition["cards"]))

    def test_reject_empty_or_insufficient_editions(self):
        for count, total in [(0, 0), (0, 20), (9, 20), (5, 6)]:
            with self.subTest(translated=count, total=total):
                cards = [{"id": str(i), "title": f"Study {i}"} for i in range(total)]
                names = {c["title"]: "研究成果" for c in cards[:count]}
                with self.assertRaises(ValueError):
                    enrich({"cards": cards}, names, {})

    def test_reject_unsafe_or_degenerate_titles(self):
        for value in ["English only", "中文<script>", "中文\u202e", "分析ภาษา", "中文：English",
                      "这是一段长度超过十六个字符的重复研究结果，" * 4, "分割，" * 4]:
            self.assertFalse(valid_title(value), value)
        self.assertTrue(valid_title("MRI 图像配准与 3D 分割"))

    @unittest.skipUnless(shutil.which("node"), "Node needed to test translation decoding")
    def test_retry_is_bounded_and_skips_bad_outputs(self):
        subprocess.run(["node", "--input-type=module", "-e", r"""
            import assert from 'node:assert/strict';
            import { translateTitle } from './scripts/translate_titles.mjs';
            const attempts = [];
            const decode = async (title, {num_beams}) => {
                attempts.push(num_beams);
                return [{translation_text: num_beams === 1 ? title : '图像注册'}];
            };
            assert.equal(await translateTitle(decode, 'Image registration'), '图像配准');
            assert.deepEqual(attempts, [1, 3]);
            for (const value of ['分割，'.repeat(4), '研究>>zh<<', '研究ภาษา', '研究\u202e']) {
                let count = 0;
                const bad = async () => {count++; return [{translation_text:value}];};
                assert.equal(await translateTitle(bad, 'Image registration'), '');
                assert.equal(count, 2);
            }
        """], cwd=ROOT, check=True, timeout=15)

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
