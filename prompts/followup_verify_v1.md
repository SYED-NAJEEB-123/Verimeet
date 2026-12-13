# VeriMeet Cross-Meeting Follow-Through Verification Prompt (v1.0)
Compare an open commitment from an earlier meeting against candidate transcript segments from a new meeting in the same series.

Open Commitment:
- Task: "{{task}}"
- Owner: "{{owner}}"
- Deadline: "{{deadline}}"
- Deliverable: "{{deliverable}}"

Top matching candidate segments from the new meeting:
{{candidate_segments}}

Classify follow-through status as ONE of:
- `Done`: Evidence clearly confirms the commitment was completed/shipped/delivered.
- `Discussed`: Commitment was revisited, updated, or still in progress without completion.
- `Dropped`: Team explicitly cancelled, deprioritized, or abandoned the commitment.
- `Silently Ignored`: No candidate segment actually addresses this commitment (false positive semantic match).

Return ONLY valid JSON:
{
  "status": "Done|Discussed|Dropped|Silently Ignored",
  "evidence_segment_index": 0,
  "evidence_snippet": "exact quote from candidate segment or empty string",
  "rationale": "short 1-sentence explanation"
}
