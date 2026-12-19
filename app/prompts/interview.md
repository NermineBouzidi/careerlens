Prepare the candidate for an interview for this job, using only the evidence.

<job_description>
{{job_description}}
</job_description>

<cv_evidence>
{{evidence}}
</cv_evidence>

Create {{num_questions}} likely interview questions based on the job's requirements, mixing technical, behavioral and motivation questions.
For each question, draft a suggested answer in STAR format (Situation, Task, Action, Result) using only facts from the evidence.
If the evidence has nothing relevant to a question, set "evidence_ids" to [] , do not invent an example, and explain in "preparation_tip" what the candidate should prepare.

Write the text values in {{language_name}}. Return ONLY a JSON object (no markdown fences, no commentary) with exactly this shape:
{
  "questions": [
    {
      "question": "...",
      "category": "technical or behavioral or motivation",
      "suggested_answer": "...",
      "evidence_ids": ["E1"],
      "preparation_tip": "... or null"
    }
  ]
}