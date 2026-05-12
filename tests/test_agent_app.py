import json
import os
import shutil
import tempfile
import unittest

from agent_app.app import AgentApp
from agent_app.config import AppConfig


class AgentAppE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.mkdtemp(prefix="agent_app_test_")
        self.config = AppConfig(storage_dir=self.tmpdir, vector_enabled=True, top_k=3, review_batch_size=2)
        self.app = AgentApp(self.config)
        self.sample_note = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "examples",
            "notes",
            "2026-03-24-agent-learning.md",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_ingest_ask_review_and_degrade(self) -> None:
        ingest_report = self.app.ingest(self.sample_note)
        self.assertGreaterEqual(ingest_report.records_count, 3)

        ask_result = self.app.ask("向量故障时如何保证检索可用")
        self.assertGreater(len(ask_result.evidence), 0)
        self.assertIn("trace_path", ask_result.evidence[0])

        degraded_result = self.app.ask("向量故障时如何保证检索可用", vector_fail_mode=True)
        self.assertTrue(degraded_result.diagnostics["vector_degraded"])
        self.assertIn("模拟向量检索故障", degraded_result.diagnostics["vector_error"])
        self.assertGreater(len(degraded_result.evidence), 0)

        review_items = self.app.review()
        self.assertGreater(len(review_items), 0)

        review_state_path = os.path.join(self.tmpdir, "review_state.json")
        self.assertTrue(os.path.exists(review_state_path))
        with open(review_state_path, "r", encoding="utf-8") as f:
            state = json.load(f)
        self.assertGreater(len(state.keys()), 0)


if __name__ == "__main__":
    unittest.main()
