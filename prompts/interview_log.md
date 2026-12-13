Below is the transcript of an interview with an applicant for a part-time annotator role.
Turn it into a structured interview log for the principal investigator (PI), who makes the
final hiring decision.

Rules:
- Use only what is said in the transcript. Quote the applicant briefly where it matters.
- Do not make the hiring decision. Give a recommendation and say what it rests on.

Answer with JSON only, in this shape:
{
  "applicant_id": "{applicant_id}",
  "languages_verified": [{"name": "...", "evidence": "..."}],
  "annotation_judgment": "strong" | "adequate" | "weak",
  "judgment_evidence": "...",
  "concerns": ["..."],
  "availability": "...",
  "recommendation": "hire" | "maybe" | "no",
  "summary": "three sentences at most"
}

Transcript:
{transcript}
