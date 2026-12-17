import json
import tempfile
import unittest

from agent import investigate, run_tool
from faults import FAULTS, build


class Tests(unittest.TestCase):
    def test_healthy_claim_is_approved(self):
        with tempfile.TemporaryDirectory() as ws:
            self.assertEqual(build(ws), "APPROVED")

    def test_every_fault_breaks_the_claim(self):
        for name in FAULTS:
            with self.subTest(name), tempfile.TemporaryDirectory() as ws:
                self.assertNotEqual(build(ws, name), "APPROVED")

    def test_agent_loop_and_evidence_check(self):
        replies = iter([
            json.dumps({"action": "read_file", "name": "config.json"}),
            json.dumps({"action": "diagnose", "category": "config", "file": "config.json",
                        "evidence": ["made up line"]}),
        ])
        with tempfile.TemporaryDirectory() as ws:
            build(ws, "f04")
            answer = investigate(ws, llm=lambda messages: next(replies))
        self.assertFalse(answer["grounded"])

    def test_database_is_read_only(self):
        with tempfile.TemporaryDirectory() as ws:
            from pathlib import Path
            build(ws)
            out = run_tool(Path(ws), {"action": "query_db", "sql": "DELETE FROM policies"})
        self.assertIn("error", out)


if __name__ == "__main__":
    unittest.main()
