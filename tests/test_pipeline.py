"""Full offline CLI checks. Fixtures are synthetic or the bundled public demo."""
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from paperdetour import card_batch, planning, sources
from paperdetour.__main__ import EXAMPLES, parser, run, read


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bank = ["--questions", str(EXAMPLES / "questions.json")]

    def execute(self, *argv):
        args = parser().parse_args([*argv, "--out", str(self.root)])
        self.last = StringIO()
        with redirect_stdout(self.last), redirect_stderr(StringIO()):
            return run(args)

    def test_demo_no_network(self):
        with patch("http.client.HTTPSConnection", side_effect=AssertionError):
            self.execute("demo")
            before = read(self.root / "report.json")
            self.assertEqual(len(set(before["selected"])), 10)
            self.execute("demo")
            self.assertEqual(read(self.root / "report.json"), before)
            self.assertEqual((self.root / "index.html").read_text("utf-8").count("<article "), 10)

    def test_separation(self):
        self.execute("demo")
        frozen = (self.root / "retrieval.json").read_bytes()
        selected = read(self.root / "report.json")["selected"]
        signal = [{"id": selected[0], "note": "ZZuniqueprivate", "learned": True, "read": True}]
        path = self.root / "import.json"
        path.write_text(json.dumps(signal))
        self.execute("feedback", str(path))
        self.execute("demo", "--preferences", str(path))
        self.assertEqual(frozen, (self.root / "retrieval.json").read_bytes())
        self.assertNotIn(selected[0], read(self.root / "report.json")["selected"])
        for name in ("index.html", "evidence-input.json", "review.json"):
            self.assertNotIn("ZZuniqueprivate", (self.root / name).read_text("utf-8"))
        self.execute("revisit", "ZZuniqueprivate", "--notes")
        self.assertEqual(json.loads(self.last.getvalue())[0]["id"], selected[0])
        self.execute("revisit", "ZZuniqueprivate")
        self.assertEqual(json.loads(self.last.getvalue()), [])

    def test_failure_preserves_digest(self):
        self.execute("demo")
        old = (self.root / "index.html").read_bytes()
        with patch.object(sources, "fetch", side_effect=sources.SourceError("offline")):
            with self.assertRaises(RuntimeError):
                self.execute("read", *self.bank, "--sources", "arxiv", "--only", "observe", "--direct")
        self.assertEqual((self.root / "index.html").read_bytes(), old)

    def test_partial_collect_and_evidence(self):
        raw = dict(title="Medical image registration <script>alert(1)</script>",
                   url="https://example.org/abc", abstract="An invented set of observations.", id="a")
        with patch.object(sources, "fetch", side_effect=[[raw], sources.SourceError("offline")]):
            status = self.execute("read", *self.bank, "--only", "correspond", "--direct",
                                  "--sources", "europepmc", "crossref")
        self.assertEqual(status, 2)
        self.assertNotIn("<script>alert(1)</script>", (self.root / "index.html").read_text("utf-8"))
        row = read(self.root / "review.json")[0]
        self.assertIs(row["public"], False)
        manifest = self.root / "review.json"
        work = self.root / "batch"
        with self.assertRaises(ValueError):
            card_batch.prepare(manifest, work, True)
        manifest.write_text(json.dumps([dict(row, public=True, notes="private_comment")]))
        mapped, req = card_batch.prepare(manifest, work, True)
        self.assertNotIn(b"private_comment", req)
        obj = dict.fromkeys(card_batch.FIELDS, "example")
        obj.update(evidence="invented set of observations", question="")
        def response():
            content = [{"type": "output_text", "text": json.dumps(obj)}]
            body = {"status": "completed", "output": [{"type": "message", "content": content}]}
            return json.dumps({"custom_id": "p00001", "response": {"status_code": 200, "body": body}})
        cards, errors, _ = card_batch.parse(mapped, [response()])
        self.assertFalse(errors)
        path = self.root / "verified.json"
        path.write_text(json.dumps(cards))
        self.execute("read", *self.bank, "--cards", str(path))
        self.assertEqual(read(self.root / "pool.json")[0]["fingerprint"], "example")
        obj["evidence"] = "This quote is invented."
        self.assertEqual(len(card_batch.parse(mapped, [response()])[1]), 1)
        obj["evidence"] = raw["abstract"]
        obj["question"] = "reviewer #2"
        self.assertTrue(card_batch.parse(mapped, [response()])[1])

    def test_draft_is_not_a_live_subscription(self):
        inp = {"observation": "a pattern", "constraints": ["two views"], "profile": "secretnote"}
        self.assertNotIn("secretnote", str(planning.packet(inp)))
        data = read(EXAMPLES / "questions.json")
        response = {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps({"questions": data})}]}]}
        with patch.object(card_batch, "credential", return_value="dummy"), \
             patch.object(card_batch, "api", return_value=response) as send:
            self.assertEqual(planning.propose(inp)[0], data)
            self.assertNotIn("secretnote", str(send.call_args))
        self.execute("plan", str(EXAMPLES / "observation.json"))
        self.assertTrue((self.root / "task.json").is_file())
        self.assertFalse((self.root / "draft.json").exists())
