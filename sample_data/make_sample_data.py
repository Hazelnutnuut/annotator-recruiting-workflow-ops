"""Generate the synthetic demo data in this folder. Every person and number is made up."""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(7)
HERE = Path(__file__).resolve().parent

FIRST = ["Alex", "Bea", "Chen", "Dana", "Eli", "Fay", "Gus", "Hana", "Ivy", "Jun", "Kai", "Lin",
         "Mei", "Noor", "Oli", "Pia", "Qi", "Ray", "Sam", "Tao", "Uma", "Vic", "Wen", "Yan"]
DEGREES = ["MA in Linguistics", "MSc in Computational Linguistics", "MA in Translation",
           "PhD in Linguistics (in progress)", "BA in Business", "BSc in Biology",
           "MA in Translation and Interpretation", "BA in English Literature"]
DIALECTS = ["Cantonese", "Hokkien", "Teochew", "Hakka", "Hainanese", "Shanghainese"]
SKILLS = ["transcription", "subtitling", "annotation", "customer service", "tutoring"]

with (HERE / "applications.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["applicant_id", "name", "email", "education", "languages", "experience", "availability"])
    for i, name in enumerate(FIRST, 1):
        langs = ["Mandarin (native)"] + [f"{d} (fluent)" for d in random.sample(DIALECTS, random.randint(0, 2))]
        w.writerow([f"A{i:03d}", f"{name} Demo", f"{name.lower()}@example.com",
                    random.choice(DEGREES), "; ".join(langs),
                    ", ".join(random.sample(SKILLS, 2)),
                    f"{random.choice([4, 6, 8, 10, 12, 15])} hours per week"])

start = datetime(2025, 1, 6)
annotators = [f"N{i:02d}" for i in range(1, 9)]
skill = {a: random.uniform(0.9, 0.98) for a in annotators}
skill["N03"] = 0.62   # improves after retraining
skill["N07"] = 0.58   # stays low and is flagged for removal review
task = 0
with (HERE / "claims.csv").open("w", newline="", encoding="utf-8") as fc, \
     (HERE / "reviews.csv").open("w", newline="", encoding="utf-8") as fr:
    wc, wr = csv.writer(fc), csv.writer(fr)
    wc.writerow(["task_id", "annotator_id", "batch", "claimed_at", "due_at", "submitted_at", "sent_back"])
    wr.writerow(["task_id", "annotator_id", "result"])
    for b in range(1, 5):
        if b >= 2:
            skill["N03"] = min(0.95, skill["N03"] + 0.15)
        for a in annotators:
            for _ in range(random.randint(15, 30)):
                task += 1
                claimed = start + timedelta(days=7 * (b - 1) + random.randint(0, 3))
                due = claimed + timedelta(days=3)
                late = random.random() > (skill[a] + 0.04)
                submitted = due + timedelta(days=random.randint(1, 2)) if late else claimed + timedelta(days=random.randint(0, 3))
                passed = random.random() < skill[a]
                tid = f"T{task:05d}"
                wc.writerow([tid, a, f"2025-B{b}", claimed.isoformat(), due.isoformat(),
                             submitted.isoformat(), 0 if passed or random.random() < 0.4 else 1])
                if random.random() < 0.2:  # QA samples about 20% of tasks
                    wr.writerow([tid, a, "pass" if passed else "fail"])

(HERE / "transcript_A003.txt").write_text(
    "Interviewer: Please classify this sentence and explain.\n"
    "Applicant: I would put it in the code-switching category because the Hokkien word is "
    "used as a loanword here, but it sits on the boundary with the dialect-term category, "
    "so I would flag it for review.\n", encoding="utf-8")
(HERE / "transcript_A010.txt").write_text(
    "Interviewer: Please classify this sentence and explain.\n"
    "Applicant: I think it is the first category.\n", encoding="utf-8")
print("sample data written")
