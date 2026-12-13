# annotator-recruiting-workflow-ops

AI-assisted hiring and quality tracking for a team of data annotators: screen applications with an
LLM, draft rejections, generate interview questions, turn interview transcripts into logs for the
decision-maker, and track each annotator's output and quality at every data delivery.

> **About this repo.** This is a demo of a workflow I ran as project manager of an AI
> training-data annotation project at Nanyang Technological University (2023-2026). I signed a
> confidentiality agreement for that research project and must protect the personal information
> in it, so only this demo is published. All names and content here (applicants, annotators,
> transcripts, numbers) are fictional.
>
> **说明：** 因为签署了科研项目保密协议，需要保护个人信息，所以只能上传 demo，人名、内容等均为虚构。

## What it does

```
applications.csv ──► screen ──► screening_decisions.csv ──► questions ──► interview
                         │                                                    │
                         └──► rejection emails (drafts, or sent with --send)     │
                                                                               ▼
                                         interview transcript ──► log ──► interview_logs/*.json (to PI)

claims.csv + reviews.csv ──► metrics ──► delivery_report.md (retrain / watch / removal review)
```

| Stage | Command | Output |
|---|---|---|
| Screening | `screen` | A decision per applicant (`interview`, `review` or `reject`) with a short reason, plus a rejection email for each `reject` (saved as a draft, or sent with `--send`) |
| Interview prep | `questions` | Six questions built from the screening result: dialect checks, a borderline annotation case, gaps, availability |
| Interview log | `log` | A structured JSON log from the transcript, with a recommendation the PI can check against quotes |
| Quality tracking | `metrics` | Per-annotator output, pass rate, rework rate and on-time rate for every delivery batch, with actions |

### Screening criteria

Set in [`prompts/screening.md`](prompts/screening.md):

- Postgraduate study (completed or in progress) in linguistics, computational linguistics or translation
- Native Mandarin, plus any Chinese dialects or regional languages (Cantonese, Hokkien, Teochew, Hakka, ...)
- Relevant skills such as transcription, subtitling or annotation
- Minimum weekly availability

When a required point is unclear, the model must answer `review`, not `reject`, so borderline
applicants reach a person. Applicant emails are never sent to the model.

### Quality metrics

Computed in SQL ([`sql/metrics.sql`](sql/metrics.sql)) over a copy of the task-claim system:

| Metric | Definition |
|---|---|
| Output | Tasks submitted in the batch |
| Pass rate | QA-reviewed tasks that passed / QA-reviewed tasks |
| Rework rate | Tasks sent back for rework / tasks submitted |
| On-time rate | Tasks submitted by their due date / tasks submitted |

Rules, all configurable in `metrics.Thresholds`:

1. Below the bar in a delivery → **retrain**.
2. Still below the bar in the next delivery → **watch**.
3. Below the bar for three deliveries in a row → **removal review** (a person decides).
4. One clean delivery resets the count.

## Quick start

No dependencies beyond Python 3.10+. The `mock` provider runs offline, so the demo needs no API key.

```bash
python sample_data/make_sample_data.py          # generate the synthetic demo data (fixed seed)

python -m annotator_ops screen sample_data/applications.csv --out out
# 24 applications: 7 to interview, 4 for human review, 13 rejection drafts

python -m annotator_ops questions out/screening_decisions.csv A001
python -m annotator_ops log A003 sample_data/transcript_A003.txt

python -m annotator_ops metrics sample_data/claims.csv sample_data/reviews.csv --out out
# 4 deliveries reviewed; 5 retraining flags; 2 removal reviews. Report: out/delivery_report.md
```

In the demo data, annotator N03 is retrained after the first delivery and recovers, while N07
stays below the bar and is flagged for removal review. See [`examples/`](examples/) for sample
outputs.

### Sending rejections

By default rejections are saved as drafts in `out/rejection_drafts/`. To email them as well:

```bash
export SMTP_HOST=smtp.example.com SMTP_USER=team@example.com SMTP_PASSWORD=...
python -m annotator_ops screen applications.csv --send
```

### Using a real model

```bash
export ANTHROPIC_API_KEY=...     # Claude
python -m annotator_ops --provider claude screen applications.csv

export XAI_API_KEY=...           # Grok
python -m annotator_ops --provider grok screen applications.csv
```

Set `CLAUDE_MODEL` or `GROK_MODEL` to choose a model.

## Design choices

- **Automation where it is safe, people where it matters.** Clear rejections can be sent
  automatically; unclear applicants go to `review` for a person. Interview logs carry a
  recommendation rather than a decision, and the metrics flag *removal review*, never removal.
- **Reasons are short and checkable.** Each screening decision and interview log says what it rests on.
- **Minimal personal data goes to the model.** Contact details stay out of prompts.
- **Plain SQL for metrics**, so the same query runs on SQLite here or on a project database.

## Tests

```bash
python -m unittest discover -s tests -t . -v
```

CI runs the tests and the demo pipeline on every push (GitHub Actions).

## License

MIT
