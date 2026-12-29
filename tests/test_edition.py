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
    def test_preview_is_local_and_search_question_never_replaces_abstract(self):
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
        for previews, expected in [({}, "暂无可用摘要节选"), ({"x": sentence}, "摘要节选待核对")]:
            result = enrich(issue, {paper["title"]:"图像配准"}, {}, previews)
            self.assertEqual(result["cards"][0]["basis"], expected)
            self.assertEqual(result["cards"][0]["lead"], "")
            self.assertEqual(result["cards"][0]["question"], paper["question"])
            self.assertNotIn("NEVER_PUBLISH",json.dumps(result))

    def test_radiomics_title_and_journal_are_distinct(self):
        for title in ("Radiomics in Hepatology.", "Radiomics in Hepatology"):
            card = dict(id="43113166", title=title, venue="Seminars in Liver Disease",
                        question="哪些影像信息能预测治疗反应或生存结局？")
            result = enrich(dict(cards=[card], scope={"version": 2}), {title: "肝病放射学"}, {})
            article = result["cards"][0]
            self.assertEqual(article["zhTitle"], "影像组学在肝病学中的应用")
            self.assertEqual(article["title"], title)
            self.assertEqual(article["venue"], "Seminars in Liver Disease")
            self.assertEqual(article["lead"], "")

    def test_v2_translation_failure_does_not_reselect_or_publish_abstracts(self):
        titles = ["Radiomics in Hepatology: Therapeutic Applications", "An imaging study",
                  "MRI radiomics in cancer", "Radiology in oncology", "CT-based radiomics"]
        cards = [dict(id=str(i), title=title, abstract="NEVER_PUBLISH", question="检索问题")
                 for i, title in enumerate(titles)]
        names = {titles[0]: "肝病放射学的治疗应用", titles[2]: "癌症的 MRI 影像组学",
                 titles[3]: "肿瘤放射学", titles[4]: "基于 CT 的放射组学"}
        for translations in (names, {}):
            result = enrich(dict(cards=cards, scope={"version": 2}), translations, {})
            self.assertEqual([c["title"] for c in result["cards"]], titles)
            self.assertNotIn("NEVER_PUBLISH", json.dumps(result))
            for i, card in enumerate(result["cards"]):
                if i < 2 or not translations:
                    self.assertEqual(card["zhTitle"], "")
                    self.assertEqual(card["basis"], "中文题名待核对 · 暂无可用摘要节选")
                else:
                    self.assertEqual(card["zhTitle"], names[card["title"]])
                self.assertFalse(card["lead"])
        with self.assertRaises(ValueError):
            enrich(dict(cards=[], scope={"version": 2}), {}, {})

    def test_bad_preview_and_legacy_question_are_not_leads(self):
        card = dict(id="x", title="MRI radiomics", question="所选问题", lead="所选问题")
        sentence = "Radiomics is an imaging method."
        for lead in ("放射学是一种影像方法。", "所选问题"):
            issue = dict(cards=[card], scope={"version": 2})
            translations = {card["title"]: "MRI 影像组学", sentence: lead}
            result = enrich(issue, translations, {}, {"x": sentence})
            self.assertEqual(result["cards"][0]["lead"], "")
            self.assertEqual(result["cards"][0]["basis"], "摘要节选待核对")
        old = dict(zhTitle="MRI 影像组学", lead=card["question"], basis="题录线索")
        result = enrich(issue, {}, {"x": old})
        self.assertEqual(result["cards"][0]["lead"], "")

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
