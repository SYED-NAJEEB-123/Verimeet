# VeriMeet Commitment Clarity Scoring Prompt (v1.0)
Evaluate the specificity and clarity of the commitment below.

Task: "{{task}}"
Owner: "{{owner}}"
Deadline: "{{deadline}}"
Deliverable: "{{deliverable}}"
Source quote: "{{source_quote}}"

Score `specificity_score` from 0 to 30 based on how concrete and verifiable the deliverable is (0 = totally vague like "look into it", 30 = unambiguous verifiable deliverable).
If the commitment is vague or missing an actionable deliverable/owner/deadline, set `is_vague` to `true`, explain why in `reason`, and provide a concrete `suggested_rewrite`.

Return ONLY valid JSON:
{
  "specificity_score": 0,
  "is_vague": true,
  "reason": "string or null",
  "suggested_rewrite": "string or null"
}
