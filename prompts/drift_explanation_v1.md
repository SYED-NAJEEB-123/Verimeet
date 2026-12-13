# VeriMeet Decision Drift Explanation Prompt (v1.0)
Compare an earlier decision and a newer decision on a related topic.
Flag type detected: {{flag_type}} (REVERSAL, REPEAT, or DRIFT).

Earlier decision ({{earlier_date}} - {{earlier_meeting}}):
"{{earlier_statement}}"

Newer decision ({{newer_date}} - {{newer_meeting}}):
"{{newer_statement}}"

Write a crisp 2-sentence explanation of what changed and why it matters operationally.
Return ONLY valid JSON:
{
  "explanation": "string"
}
