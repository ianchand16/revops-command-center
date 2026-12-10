"""Unit tests for RevOps Command Center warehouse, analytics, governance, and CLI."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from revops_cc.analytics import compute_forecast_report, score_accounts
from revops_cc.cli import main
from revops_cc.governance import redact_payload, redact_text
from revops_cc.warehouse import connect, seed_warehouse


class RevOpsCommandCenterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_warehouse.db"
        seed_warehouse(self.db_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_forecast_report_metrics_and_stalled_deals(self) -> None:
        with connect(self.db_path) as conn:
            report = compute_forecast_report(conn, "2026-Q4")

        self.assertEqual(report["quarter"], "2026-Q4")
        self.assertGreater(report["historical_forecast_accuracy_pct"], 94.0)
        self.assertEqual(len(report["reps"]), 3)
        self.assertEqual(report["summary"]["total_quota"], 1650000.0)
        stalled_ids = {d["opp_id"] for d in report["stalled_deals"]}
        self.assertEqual(stalled_ids, {"opp_2", "opp_4", "opp_7"})

    def test_account_scoring_and_pii_redaction(self) -> None:
        with connect(self.db_path) as conn:
            ranked = score_accounts(conn, limit=5)

        self.assertEqual(len(ranked), 5)
        scores = [item["priority_score"] for item in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for item in ranked:
            self.assertEqual(item["contact_email"], "[REDACTED]")
            self.assertNotIn("555-234-8891", item["notes"])

    def test_redact_text_and_payload(self) -> None:
        raw = "Email alice@corp.io or call (415) 555-0199; SSN 123-45-6789."
        cleaned = redact_text(raw)
        self.assertNotIn("alice@corp.io", cleaned)
        self.assertNotIn("555-0199", cleaned)
        self.assertNotIn("123-45-6789", cleaned)

        payload = {"contact_email": "bob@corp.io", "nested": [{"notes": "reach me at bob@corp.io"}]}
        sanitized = redact_payload(payload)
        self.assertEqual(sanitized["contact_email"], "[REDACTED]")
        self.assertEqual(sanitized["nested"][0]["notes"], "reach me at [REDACTED_EMAIL]")

    def test_cli_forecast_and_score(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["forecast", "--db", str(self.db_path), "--quarter", "2026-Q4"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertIn("summary", parsed)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = main(["score", "--db", str(self.db_path), "--limit", "2"])
        self.assertEqual(rc2, 0)
        ranked = json.loads(buf2.getvalue())
        self.assertEqual(len(ranked), 2)


if __name__ == "__main__":
    unittest.main()
