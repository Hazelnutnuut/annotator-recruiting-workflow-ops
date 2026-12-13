"""Stage 3: per-annotator metrics at every delivery, with retraining and removal flags.

Loads a copy of the task-claim system (claims.csv) and QA reviews (reviews.csv) into
SQLite, runs sql/metrics.sql for each delivery batch, and writes a short report.
"""
from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from pathlib import Path

SQL = (Path(__file__).resolve().parent.parent / "sql" / "metrics.sql").read_text(encoding="utf-8")


@dataclass
class Thresholds:
    pass_rate: float = 0.85
    rework_rate: float = 0.15
    on_time_rate: float = 0.80
    batches_before_removal: int = 3  # flagged batches in a row: 1 to trigger retraining, then 2 more


def load(claims_csv: Path, reviews_csv: Path) -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE claims (task_id TEXT, annotator_id TEXT, batch TEXT, "
                "claimed_at TEXT, due_at TEXT, submitted_at TEXT, sent_back INTEGER)")
    con.execute("CREATE TABLE reviews (task_id TEXT, annotator_id TEXT, result TEXT)")
    for table, path in (("claims", claims_csv), ("reviews", reviews_csv)):
        with path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cols = list(rows[0])
        con.executemany(f"INSERT INTO {table} ({', '.join(cols)}) VALUES "
                        f"({', '.join('?' for _ in cols)})",
                        [[r[c] or None for c in cols] for r in rows])
    return con


def batch_metrics(con: sqlite3.Connection, batch: str) -> list[dict]:
    cur = con.execute(SQL, {"batch": batch})
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row)) for row in cur.fetchall()]


def problems(m: dict, t: Thresholds) -> list[str]:
    out = []
    if m["pass_rate"] is not None and m["pass_rate"] < t.pass_rate:
        out.append(f"pass rate {m['pass_rate']:.0%}")
    if m["rework_rate"] > t.rework_rate:
        out.append(f"rework {m['rework_rate']:.0%}")
    if m["on_time_rate"] < t.on_time_rate:
        out.append(f"on time {m['on_time_rate']:.0%}")
    return out


def run(claims_csv: Path, reviews_csv: Path, out_dir: Path,
        t: Thresholds = Thresholds()) -> dict:
    """Review every batch in order, as if alerted at each delivery."""
    con = load(claims_csv, reviews_csv)
    batches = [r[0] for r in con.execute("SELECT DISTINCT batch FROM claims ORDER BY batch")]
    streak: dict[str, int] = {}
    retrained: set[str] = set()
    report = ["# Delivery quality report", ""]
    summary = {"batches": len(batches), "retrain": [], "removal_review": []}
    for batch in batches:
        rows = batch_metrics(con, batch)
        report += [f"## Batch {batch}", "",
                   "| annotator | output | pass | rework | on time | action |",
                   "|---|---|---|---|---|---|"]
        for m in rows:
            issues = problems(m, t)
            aid = m["annotator_id"]
            if not issues:
                streak[aid] = 0
                retrained.discard(aid)
                action = "ok"
            else:
                streak[aid] = streak.get(aid, 0) + 1
                if aid in retrained and streak[aid] >= t.batches_before_removal:
                    action = "removal review: " + ", ".join(issues)
                    summary["removal_review"].append((batch, aid))
                elif aid in retrained:
                    action = "watch (retrained): " + ", ".join(issues)
                else:
                    action = "retrain: " + ", ".join(issues)
                    retrained.add(aid)
                    summary["retrain"].append((batch, aid))
            pr = "-" if m["pass_rate"] is None else f"{m['pass_rate']:.0%}"
            report.append(f"| {aid} | {m['output']} | {pr} | {m['rework_rate']:.0%} "
                          f"| {m['on_time_rate']:.0%} | {action} |")
        report.append("")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "delivery_report.md").write_text("\n".join(report), encoding="utf-8")
    return summary
