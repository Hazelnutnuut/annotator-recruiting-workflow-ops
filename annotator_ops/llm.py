"""Minimal LLM client with no third-party dependencies.

Supports Anthropic (Claude) and xAI (Grok) over plain HTTPS, plus an offline
"mock" provider so the whole pipeline can run and be tested without an API key.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(name: str, **values: str) -> str:
    text = (PROMPT_DIR / f"{name}.md").read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return text


def _post(url: str, headers: dict, body: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def complete(prompt: str, provider: str = "mock") -> str:
    """Send one prompt and return the model's text answer."""
    if provider == "claude":
        data = _post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
            {"model": os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5"),
             "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]})
        return "".join(b.get("text", "") for b in data["content"])
    if provider == "grok":
        data = _post(
            "https://api.x.ai/v1/chat/completions",
            {"authorization": f"Bearer {os.environ['XAI_API_KEY']}"},
            {"model": os.environ.get("GROK_MODEL", "grok-4"),
             "messages": [{"role": "user", "content": prompt}]})
        return data["choices"][0]["message"]["content"]
    if provider == "mock":
        return _mock(prompt)
    raise ValueError(f"unknown provider: {provider}")


def parse_json(text: str) -> dict:
    """Pull the first JSON object out of a model answer."""
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("no JSON object in model output")
    return json.loads(match.group(0))


# ---------------------------------------------------------------- mock model
DIALECTS = ["Cantonese", "Hokkien", "Teochew", "Hakka", "Hainanese", "Shanghainese"]
FIELDS = ["linguistics", "computational linguistics", "translation"]


def _mock(prompt: str) -> str:
    """A rule-based stand-in for the model, used for demos and tests."""
    if "Application:" in prompt:
        app = prompt.split("Application:", 1)[1].lower()
        postgrad = any(w in app for w in ("master", "msc", "ma ", "phd", "postgraduate"))
        field = any(f in app for f in FIELDS)
        dialects = [d for d in DIALECTS if d.lower() in app]
        hours = re.search(r"(\d+)\s*hours", app)
        avail = bool(hours and int(hours.group(1)) >= 8)
        edu = postgrad and field
        if edu and avail and dialects:
            decision, reason = "interview", "Postgraduate in a target field, available, speaks a target dialect."
        elif not postgrad and not field:
            decision, reason = "reject", "No postgraduate study in linguistics, computational linguistics or translation."
        elif not avail and hours:
            decision, reason = "reject", "Below the minimum weekly hours."
        else:
            decision, reason = "review", "Meets some criteria; a required point is unclear."
        return json.dumps({
            "decision": decision, "education_match": edu,
            "languages": [{"name": "Mandarin", "level": "native"}]
                         + [{"name": d, "level": "fluent"} for d in dialects],
            "dialects_count": len(dialects),
            "skills": [s for s in ("transcription", "subtitling", "annotation") if s in app],
            "availability_ok": avail if hours else None, "reason": reason})
    if "Transcript:" in prompt:
        aid = re.search(r'"applicant_id": "([^"]*)"', prompt)
        body = prompt.split("Transcript:", 1)[1].lower()
        strong = "because" in body and "boundary" in body
        return json.dumps({
            "applicant_id": aid.group(1) if aid else "", "languages_verified": [],
            "annotation_judgment": "strong" if strong else "adequate",
            "judgment_evidence": "Explained the borderline example with a reason." if strong
                                 else "Classified the example without a clear reason.",
            "concerns": [] if strong else ["Needs a second look at annotation judgment."],
            "availability": "as stated", "recommendation": "hire" if strong else "maybe",
            "summary": "Mock log generated offline for the demo."})
    return ("1. Please say this sentence in your strongest dialect.\n"
            "   Strong answer: natural, fluent delivery.\n"
            "2. Classify this borderline example and explain why.\n"
            "   Strong answer: names the rule and the boundary case.")
