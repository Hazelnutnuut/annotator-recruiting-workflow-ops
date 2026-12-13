"""Stage 1: screen applications and draft rejections.

Every decision is written to a CSV with its reason. Rejection emails are drafted as
files; with --send they are also emailed over SMTP (settings from environment variables).
"""
from __future__ import annotations

import csv
import json
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from .llm import complete, load_prompt, parse_json

REJECTION = """Subject: Your application for the annotator role

Dear {name},

Thank you for applying to join our annotation team. After reviewing your application,
we will not be moving forward this time. We appreciate your interest and wish you all
the best with your studies.

Best regards,
Project team
"""


def send_email(to: str, text: str) -> None:
    """Send one email. Needs SMTP_HOST, SMTP_USER, SMTP_PASSWORD (and optional SMTP_PORT)."""
    subject, body = text.split("\n", 1)
    msg = EmailMessage()
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = to
    msg["Subject"] = subject.removeprefix("Subject: ").strip()
    msg.set_content(body.strip())
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587"))) as smtp:
        smtp.starttls()
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(msg)


def screen(applications_csv: Path, out_dir: Path, provider: str = "mock",
           send: bool = False) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    drafts = out_dir / "rejection_drafts"
    drafts.mkdir(exist_ok=True)
    rows = []
    with applications_csv.open(encoding="utf-8") as f:
        for app in csv.DictReader(f):
            text = "\n".join(f"{k}: {v}" for k, v in app.items() if k != "email")
            result = parse_json(complete(load_prompt("screening", application=text), provider))
            row = {"applicant_id": app["applicant_id"], "name": app["name"],
                   "decision": result["decision"],
                   "dialects": "; ".join(l["name"] for l in result["languages"]
                                         if l["name"] != "Mandarin"),
                   "reason": result["reason"], "raw": json.dumps(result, ensure_ascii=False)}
            rows.append(row)
            if row["decision"] == "reject":
                letter = REJECTION.format(name=app["name"])
                (drafts / f"{app['applicant_id']}.txt").write_text(letter, encoding="utf-8")
                if send:
                    send_email(app["email"], letter)
    with (out_dir / "screening_decisions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def summary(rows: list[dict]) -> str:
    counts = {d: sum(r["decision"] == d for r in rows) for d in ("interview", "review", "reject")}
    return (f"{len(rows)} applications: {counts['interview']} to interview, "
            f"{counts['review']} for human review, {counts['reject']} rejection drafts")
