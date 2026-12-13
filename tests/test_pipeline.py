import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from annotator_ops import interviews, metrics, screening
from annotator_ops.llm import parse_json

DATA = Path(__file__).resolve().parent.parent / "sample_data"


def setUpModule():
    # The demo data is generated from a fixed seed, so every run sees the same data.
    if not (DATA / "claims.csv").exists():
        subprocess.run([sys.executable, str(DATA / "make_sample_data.py")], check=True)


class ScreeningTest(unittest.TestCase):
    def test_decisions_and_rejection_drafts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            rows = screening.screen(DATA / "applications.csv", out)
            self.assertEqual(len(rows), 24)
            self.assertTrue({r["decision"] for r in rows} <= {"interview", "review", "reject"})
            rejected = {r["applicant_id"] for r in rows if r["decision"] == "reject"}
            drafts = {p.stem for p in (out / "rejection_drafts").glob("*.txt")}
            self.assertEqual(rejected, drafts)
            with (out / "screening_decisions.csv").open(encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 24)

    def test_email_not_sent_to_model(self):
        # Applicant emails are kept out of the prompt.
        seen = []
        import annotator_ops.screening as s
        original = s.complete
        s.complete = lambda prompt, provider: (seen.append(prompt), original(prompt, provider))[1]
        try:
            with tempfile.TemporaryDirectory() as tmp:
                s.screen(DATA / "applications.csv", Path(tmp))
        finally:
            s.complete = original
        self.assertFalse(any("@example.com" in p for p in seen))


class InterviewTest(unittest.TestCase):
    def test_log_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = interviews.log_from_transcript("A003", DATA / "transcript_A003.txt", Path(tmp))
            self.assertEqual(log["recommendation"], "hire")
            saved = json.loads((Path(tmp) / "A003.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["applicant_id"], "A003")

    def test_parse_json_from_wrapped_text(self):
        self.assertEqual(parse_json('Here you go:\n{"a": 1}\nThanks'), {"a": 1})


class MetricsTest(unittest.TestCase):
    def test_rates_are_fractions(self):
        con = metrics.load(DATA / "claims.csv", DATA / "reviews.csv")
        for row in metrics.batch_metrics(con, "2025-B1"):
            for key in ("rework_rate", "on_time_rate"):
                self.assertTrue(0 <= row[key] <= 1)

    def test_retraining_then_removal_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = metrics.run(DATA / "claims.csv", DATA / "reviews.csv", Path(tmp))
            self.assertEqual(res["batches"], 4)
            retrained = {a for _, a in res["retrain"]}
            removal = {a for _, a in res["removal_review"]}
            self.assertIn("N07", retrained)
            self.assertIn("N07", removal)       # stayed below the bar
            self.assertIn("N03", retrained)
            self.assertNotIn("N03", removal)    # recovered after retraining
            self.assertTrue((Path(tmp) / "delivery_report.md").exists())


if __name__ == "__main__":
    unittest.main()
