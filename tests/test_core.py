"""Offline behavior checks with invented papers, preferences and questions."""

from copy import deepcopy
import unittest

from paperdetour import core


def question(key="q1", lane="focus", direct="scan", **other):
    return dict(id=key, lane=lane, question="What is changing?", direct=direct, **other)


def paper(key, title, **other):
    return dict(id=key, title=title, **other)


def ids(items):
    return [item["id"] for item in items]


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.bank = core.questions([question(problem="occlusion", mechanism="transport")])
        self.rows = core.merge([
            paper("a", "Repeat scan"),
            paper("b", "Tracking", problem="occlusion"),
            paper("c", "Moving dots", fingerprint="transport"),
            paper("d", "Weather", mechanism="transport"),
            paper("e", "Unrelated", note="scan", bridge="transport", cue="occlusion"),
        ])

    def test_expansion_can_reach_new_records_without_changing_direct_evidence(self):
        direct = core.retrieve(self.rows, self.bank, expand=False)
        expanded = core.retrieve(self.rows, self.bank, expand=True)
        self.assertEqual(ids(direct), ["a"])
        self.assertEqual(set(ids(expanded)), {"a", "b", "c", "d"})
        by_id = {row["id"]: row for row in expanded}
        self.assertEqual(by_id["a"]["hits"], direct[0]["hits"])
        self.assertEqual(by_id["b"]["hits"][0]["route"], "problem")
        self.assertEqual(by_id["c"]["hits"][0]["route"], "mechanism")
        self.assertEqual(by_id["d"]["hits"][0]["route"], "mechanism")

    def test_multiple_paths_yield_one_candidate(self):
        row = paper("a", "New scan", problem="occlusion", mechanism="transport")
        pool = core.retrieve(core.merge([row]), self.bank)
        self.assertEqual(ids(pool), ["a"])
        self.assertEqual({h["route"] for h in pool[0]["hits"]},
                         {"direct", "problem", "mechanism"})

    def test_deterministic_for_ties_and_shuffled_input(self):
        rows = core.merge([paper("z", "scan bravo"), paper("a", "scan alpha")])
        original = deepcopy(rows)
        first = core.retrieve(rows, self.bank)
        second = core.retrieve(rows[::-1], self.bank)
        self.assertEqual(ids(first), ["a", "z"])
        self.assertEqual(first, second)
        self.assertEqual(rows, original)
        self.assertEqual(core.select(first, self.bank, 2), core.select(second, self.bank, 2))

    def test_empty_and_unmatched(self):
        self.assertEqual(core.merge([]), [])
        self.assertEqual(core.retrieve([], self.bank), [])
        self.assertEqual(core.retrieve(self.rows, core.questions([question(direct="nonexistent")])), [])
        self.assertEqual(core.shortlist([], self.bank, set(), 40), [])
        self.assertEqual(core.select([], self.bank, 10), [])

    def test_chinese_query_and_ignored_fields(self):
        q = question(direct="特征匹配", note="private", preferences="private")
        bank = core.questions([q])
        rows = core.merge([paper("a", "特征匹配算法", profile="private"),
                           paper("b", "生态观测", note="特征匹配")])
        self.assertEqual(ids(core.retrieve(rows, bank)), ["a"])
        self.assertNotIn("private", repr(bank))
        self.assertNotIn("private", repr(rows))

    def test_invalid_question_banks_fail_explicitly(self):
        for bad in [[], [question(), question()], [question(lane="invalid")],
                    [question(direct=" ")], [question(problem=["wrong type"])]]:
            with self.subTest(bank=bad), self.assertRaises(ValueError):
                core.questions(bad)


class IdentityTests(unittest.TestCase):
    def test_transitive_merge_with_late_bridge_and_versions(self):
        rows = core.merge([
            paper("a", "Conference title", url="https://doi.org/10.9999/ABC", paths=["one"]),
            paper("b", "Early title", url="https://arxiv.org/abs/2401.01234v1", paths=["two"]),
            paper("c", "Final title", doi="DOI: 10.9999/abc", arxiv_id="arXiv:2401.01234v2",
                  paths=["one", "three"]),
            paper("d", "Early Title!", abstract="Extra context from another catalog"),
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["doi"], "10.9999/abc")
        self.assertEqual(rows[0]["arxiv_id"], "2401.01234")
        self.assertEqual(rows[0]["abstract"], "Extra context from another catalog")
        self.assertEqual(set(rows[0]["paths"]), {"one", "two", "three"})
        self.assertEqual(set(rows[0]["merged_ids"]), {"a", "b", "c", "d"})

    def test_alternate_read_id_survives_reordering_and_reimport(self):
        bank = core.questions([question()])
        records = [paper("early", "Scan prototype", url="https://arxiv.org/pdf/2401.01234v1.pdf"),
                   paper("final", "Revised scan", arxiv_id="2401.01234v3", doi="10.9999/x")]
        for source_order in (records, records[::-1]):
            rows = core.merge(core.merge(source_order))
            self.assertEqual(len(rows), 1)
            pool = core.retrieve(rows, bank)
            self.assertEqual(len(pool), 1)
            for seen in ("early", "final"):
                self.assertEqual(core.shortlist(pool, bank, {seen}, 10), [])

    def test_missing_titles_unsafe_urls_and_retractions(self):
        with self.assertRaises(ValueError):
            core.normalize({"title": "  "})
        for url in ("javascript:alert(1)", "https://user:pass@example.org/", "file:///tmp/test"):
            self.assertFalse(core.normalize(paper("x", "Example", url=url))["url"])
        self.assertEqual(core.merge([paper("r", "Retraction: test")]), [])


class SelectionTests(unittest.TestCase):
    def test_late_preference_can_change_selection_without_changing_retrieval(self):
        bank = core.questions([question()])
        rows = core.merge([paper("a", "scan alpha"), paper("b", "scan beta")])
        pool = core.retrieve(rows, bank)
        options = core.shortlist(pool, bank, set(), 40)
        before = deepcopy(options)
        self.assertEqual(ids(core.select(options, bank, 1, preferences="alpha")), ["a"])
        self.assertEqual(ids(core.select(options, bank, 1, preferences="beta")), ["b"])
        self.assertEqual(options, before)
        self.assertEqual(core.retrieve(rows, bank), pool)

    def test_only_explicit_reads_excluded_before_budget(self):
        bank = core.questions([question()])
        rows = core.merge([paper("a", "scan alpha"), paper("b", "scan beta"),
                           paper("c", "scan gamma")])
        past = core.feedback([dict(id="a", read=True), dict(id="b", read=False, interest=False),
                              dict(id="c", read=None, note="scan")])
        excluded = {i for i, f in past.items() if f["read"] is True}
        pool = core.retrieve(rows, bank)
        options = core.shortlist(pool, bank, excluded, 2)
        self.assertEqual(set(ids(options)), {"b", "c"})
        self.assertEqual(core.shortlist(pool, bank, {"a", "b", "c"}, 2), [])

    def test_lanes_preserved_and_shortlist_budget_respected(self):
        bank = core.questions([question(), question("q2", "learn", "tracking"),
                               question("q3", "wander", "forest")])
        rows = core.merge([paper("a", "scan"), paper("b", "scan again"),
                           paper("c", "tracking"), paper("d", "forest")])
        pool = core.retrieve(rows, bank)
        shortlist = core.shortlist(pool, bank, set(), 3)
        self.assertEqual(len(shortlist), 3)
        chosen = core.select(shortlist, bank, 3, preferences="scan")
        self.assertEqual([r["lane"] for r in chosen], ["focus", "learn", "wander"])
        self.assertEqual(len(set(ids(chosen))), 3)
        self.assertEqual(len(core.shortlist(pool, bank, set(), 2)), 2)
        self.assertEqual(len(core.select(pool, bank, 2)), 2)

    def test_notes_and_unknown_values_do_not_train_ranking(self):
        bank = core.questions([question()])
        rows = core.merge([paper("a", "scan alpha"), paper("b", "scan beta")])
        options = core.retrieve(rows, bank)
        past = core.feedback([dict(id="b", note="private", interest=None)])
        baseline = core.select(options, bank, 2)
        self.assertEqual(core.select(options, bank, 2, past=past, history=options), baseline)
        for item in (dict(id="b", read=1), dict(id="b", learned="yes"), dict(id="b", note=0)):
            with self.subTest(item=item), self.assertRaises(ValueError):
                core.feedback([item])


if __name__ == "__main__":
    unittest.main()
