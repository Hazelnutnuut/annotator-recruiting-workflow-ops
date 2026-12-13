You are screening applications for a part-time annotator role on a research project that builds
Chinese regional-language training and evaluation data for AI models.

Assess the applicant below against these criteria:

1. Education (required): a postgraduate degree, completed or in progress, in linguistics,
   computational linguistics or translation.
2. Languages (required): native or near-native Mandarin. Record every Chinese dialect or regional
   language the applicant says they speak (for example Cantonese, Hokkien, Teochew, Hakka, Hainanese,
   Shanghainese) and their stated level.
3. Skills (preferred): transcription, annotation or subtitling experience; familiarity with
   spreadsheets or annotation tools; attention to detail.
4. Availability (required): at least the minimum weekly hours stated in the job post.

Rules:
- Judge only on the evidence in the application. Do not guess a background that is not stated.
- If a required criterion is unclear rather than clearly missing, use "review", not "reject".
- Keep the reason short and specific so a human can check it quickly.

Answer with JSON only, in this shape:
{
  "decision": "interview" | "review" | "reject",
  "education_match": true | false | null,
  "languages": [{"name": "...", "level": "native|fluent|conversational|basic"}],
  "dialects_count": 0,
  "skills": ["..."],
  "availability_ok": true | false | null,
  "reason": "one or two sentences"
}

Application:
{application}
