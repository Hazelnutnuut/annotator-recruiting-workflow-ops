"""Stage 2: interview questions before the call, a structured log after it."""
from __future__ import annotations

import json
from pathlib import Path

from .llm import complete, load_prompt, parse_json


def questions(screening_result: dict, provider: str = "mock") -> str:
    return complete(load_prompt("interview_questions",
                                screening=json.dumps(screening_result, ensure_ascii=False)),
                    provider)


def log_from_transcript(applicant_id: str, transcript_path: Path, out_dir: Path,
                        provider: str = "mock") -> dict:
    """Turn an interview transcript (e.g. exported from a transcription API) into a log
    for the PI. One JSON file per interview, so every hiring decision has a record."""
    transcript = transcript_path.read_text(encoding="utf-8")
    log = parse_json(complete(load_prompt("interview_log", applicant_id=applicant_id,
                                          transcript=transcript), provider))
    log["applicant_id"] = applicant_id
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{applicant_id}.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    return log
