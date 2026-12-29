"""Synthetic upstream-shaped fixtures. No private databases or network needed."""

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from paperdetour.adapters import catalyst, fingerprints, paperflow


class AdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_paperflow_metadata_only(self):
        path = self.root / "paper flow #1.db"
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE papers (title, doi, arxiv_id, publish_date, abstract, venue,
                                     authors, institution, embedding, pushed);
                CREATE TABLE profiles (data);
                CREATE TABLE behavior_logs (notes);
                INSERT INTO profiles VALUES ('PRIVATE profile');
                INSERT INTO behavior_logs VALUES ('PRIVATE feedback');
                INSERT INTO papers VALUES
                   (' A title ', 'https://doi.org/10.1234/Example', '2401.12345v2',
                    '2024-02-01', 'Public abstract', 'Journal',
                    'PRIVATE', 'PRIVATE', 'PRIVATE', 1),
                   ('Second', NULL, 'arXiv:cs/0205070', NULL, NULL, NULL,
                    NULL, NULL, NULL, 0),
                   ('PRIVATE unverified', NULL, 'local-123', NULL, NULL, NULL,
                    NULL, NULL, NULL, 0);
            """)
        before = path.read_bytes()
        rows = paperflow(path)
        self.assertEqual(before, path.read_bytes())
        self.assertNotIn("PRIVATE", repr(rows))
        self.assertEqual(len(rows), 2)
        first, second = sorted(rows, key=lambda row: row["title"])
        self.assertEqual(first["title"], "A title")
        self.assertEqual(first["doi"], "10.1234/example")
        self.assertEqual(first["year"], 2024)
        self.assertEqual(first["arxiv_id"], "2401.12345v2")
        self.assertEqual(first["abstract"], "Public abstract")
        self.assertEqual(first["venue"], "Journal")
        self.assertEqual(second["year"], 0)
        self.assertEqual(second["url"], "https://arxiv.org/abs/cs/0205070")

    def test_no_database_creation_or_papers_view(self):
        path = self.root / "x.db"
        with self.assertRaises(FileNotFoundError):
            paperflow(path)
        self.assertFalse(path.exists())
        with closing(sqlite3.connect(path)) as db:
            db.executescript("CREATE TABLE profiles(data); CREATE VIEW papers AS SELECT * FROM profiles;")
        with self.assertRaises(ValueError):
            paperflow(path)

    def dataset(self, key="toy-paper-001"):
        folder = self.root / "data" / "skeletons_faceted_haiku"
        folder.mkdir(parents=True, exist_ok=True)
        item = dict(id=key, title="Public title", source_url="https://arxiv.org/pdf/2401.12345",
                    role="SECRET", family="SECRET", field="SECRET")
        (folder.parent / "manifest.jsonl").write_text(json.dumps(item) + "\n", encoding="utf-8")
        return folder

    def test_fingerprints_mechanism_only(self):
        folder = self.dataset()
        self.assertEqual(fingerprints(self.root), [])
        file = folder / "toy-paper-001.md"
        file.write_text("MECHANISM: Test: filter observations.\nDOMAIN: SECRET\nSTRUCTURE: SECRET\n",
                        encoding="utf-8-sig")
        rows = fingerprints(self.root)
        self.assertEqual(rows, fingerprints(folder.parent))
        self.assertEqual(rows, fingerprints(folder.parent / "manifest.jsonl"))
        self.assertEqual(len(rows), 1)
        self.assertNotIn("SECRET", repr(rows))
        self.assertEqual(rows[0]["mechanism"], "Test: filter observations.")
        self.assertEqual(rows[0]["abstract"], "")
        self.assertEqual(rows[0]["url"], "https://arxiv.org/abs/2401.12345")
        self.assertEqual(rows[0]["id"], "arxiv:2401.12345")

    def test_reject_manifest_traversal(self):
        for key in ("../escape", r"..\escape", "/tmp/absolute", "x:alt", "NUL", None):
            with self.subTest(key=key):
                self.dataset(key)
                with self.assertRaises(ValueError):
                    fingerprints(self.root)

    def test_reject_skeleton_symlink_escape(self):
        folder = self.dataset()
        private = self.root / "private.md"
        private.write_text("MECHANISM: PRIVATE", encoding="utf-8")
        link = folder / "toy-paper-001.md"
        try:
            link.symlink_to(private)
        except (OSError, NotImplementedError):
            # Windows can restrict symlink creation. Exercise the resolved
            # target check with the same Path.resolve result on those hosts.
            resolve = Path.resolve

            def redirected(path, *args, **kwargs):
                return resolve(private if path == link else path, *args, **kwargs)

            with patch.object(Path, "resolve", redirected), self.assertRaises(ValueError):
                fingerprints(self.root)
            return
        with self.assertRaises(ValueError):
            fingerprints(self.root)

    def test_catalyst_discards_inferences_and_snippets(self):
        evidence = {"papers": {" A / B? ": ["PRIVATE snippet"]}, "relevant_paper_prop": 1}
        obj = {
            "research_problem": "PRIVATE", "target_domain": "PRIVATE",
            "idea_rankings": [{"question": "PRIVATE"}],
            "source_groundtruth": {"target_domain_papers": {"PRIVATE": ["PRIVATE"]}},
            "PRIVATE question": {
                "rationale": "PRIVATE", "domain": evidence,
                "target_domain_papers": {"a / b?": [], "C": ["snippet"]},
            },
            "Second question": {"other": {"papers": {"Unverified": ["PRIVATE"]}}},
        }
        path = self.root / "result.json"
        path.write_text(json.dumps(obj), encoding="utf-8")
        rows = catalyst(path)
        self.assertEqual([r["title"] for r in rows], ["a / b?", "C"])
        self.assertNotIn("PRIVATE", repr(rows))
        self.assertTrue(rows[0]["id"].startswith("title:"))
        self.assertIn("a%20%2F%20b%3F", rows[0]["url"])
        self.assertEqual(rows[0]["abstract"], "")
        self.assertEqual(rows[0]["year"], 0)
        self.assertEqual(catalyst(path), rows)

    def test_catalyst_rejects_input_dataset(self):
        path = self.root / "input.json"
        path.write_text('[{"context":"private"}]', encoding="utf-8")
        with self.assertRaises(ValueError):
            catalyst(path)
