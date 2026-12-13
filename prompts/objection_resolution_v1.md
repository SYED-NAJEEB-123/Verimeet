# VeriMeet Objection Resolution Tracker Prompt (v1.0)
You are auditing whether objections raised during a meeting decision were actually resolved before the meeting moved on.

Decision: "{{decision_statement}}"

Objections raised:
{{objections_json}}

Subsequent discussion segments after each objection:
{{following_segments}}

For each objection (`segment_index`), determine its `resolution_status`:
- `answered`: Explicitly addressed with concrete evidence, fix, or accepted scope change
- `conceded`: Objector explicitly agreed to proceed despite the concern
- `ignored`: Topic moved on or someone declared consensus without resolving the objection

Return ONLY valid JSON:
{
  "resolutions": [
    {
      "objection_segment_index": 0,
      "resolution_status": "answered|conceded|ignored",
      "resolved_by_segment_index": 0,
      "explanation": "brief explanation"
    }
  ]
}
