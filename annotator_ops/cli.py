"""Command line entry point: python -m annotator_ops <command> ..."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from . import interviews, metrics, screening


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="annotator_ops",
                                description="AI-assisted annotator hiring and quality tracking (demo)")
    p.add_argument("--provider", default="mock", choices=["mock", "claude", "grok"],
                   help="LLM to use; 'mock' runs offline with no API key")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("screen", help="screen applications and draft rejections")
    s.add_argument("applications", type=Path)
    s.add_argument("--out", type=Path, default=Path("out"))
    s.add_argument("--send", action="store_true",
                   help="also email each rejection over SMTP (default: drafts only)")

    q = sub.add_parser("questions", help="interview questions for one screened applicant")
    q.add_argument("decisions", type=Path)
    q.add_argument("applicant_id")

    lg = sub.add_parser("log", help="structured interview log from a transcript")
    lg.add_argument("applicant_id")
    lg.add_argument("transcript", type=Path)
    lg.add_argument("--out", type=Path, default=Path("out/interview_logs"))

    m = sub.add_parser("metrics", help="per-annotator metrics for every delivery batch")
    m.add_argument("claims", type=Path)
    m.add_argument("reviews", type=Path)
    m.add_argument("--out", type=Path, default=Path("out"))
    m.add_argument("--min-pass", type=float, default=0.85)

    a = p.parse_args(argv)
    if a.cmd == "screen":
        rows = screening.screen(a.applications, a.out, a.provider, send=a.send)
        print(screening.summary(rows))
    elif a.cmd == "questions":
        with a.decisions.open(encoding="utf-8") as f:
            row = next((r for r in csv.DictReader(f) if r["applicant_id"] == a.applicant_id), None)
        if row is None:
            print(f"applicant {a.applicant_id} not found", file=sys.stderr)
            return 1
        print(interviews.questions(json.loads(row["raw"]), a.provider))
    elif a.cmd == "log":
        log = interviews.log_from_transcript(a.applicant_id, a.transcript, a.out, a.provider)
        print(json.dumps(log, ensure_ascii=False, indent=2))
    elif a.cmd == "metrics":
        res = metrics.run(a.claims, a.reviews, a.out, metrics.Thresholds(pass_rate=a.min_pass))
        print(f"{res['batches']} deliveries reviewed; {len(res['retrain'])} retraining flags; "
              f"{len(res['removal_review'])} removal reviews. Report: {a.out / 'delivery_report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
