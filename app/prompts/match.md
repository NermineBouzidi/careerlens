Compare the candidate to the job, using only the evidence.

<job_description>
{{job_description}}
</job_description>

<cv_evidence>
{{evidence}}
</cv_evidence>

Write the text values in {{language_name}}. Return ONLY a JSON object (no markdown fences, no commentary) with exactly this shape:
{
  "score": <integer 0-100, how well the evidence covers the job's key requirements>,
  "summary": "<2 or 3 sentences>",
  "matched": [{"requirement": "<requirement taken from the job>", "evidence_ids": ["E1"]}],
  "gaps": ["<requirement from the job that the evidence does not support>"]
}

Scoring guide: 85-100 nearly all key requirements shown; 60-84 most; 30-59 some; 0-29 few.
Every item in "matched" must cite at least one evidence id.