# VeriMeet Commitment Extraction Prompt (v1.0)
Extract every explicit or implicit commitment made during the meeting transcript below.
Return ONLY valid JSON matching the exact schema.

Rules:
1. Each commitment MUST have: `task`, `owner` (string or null), `deadline` (string or null), `deliverable` (concrete artifact/outcome or vague phrase if unclear), `source_timestamp` (float seconds), `source_quote` (exact substring from transcript), and `segment_index` (int).
2. Do NOT invent owners or deadlines that are not stated; use `null` if missing.
3. Return ONLY valid JSON with no markdown fences or extra text.

Required JSON schema:
{
  "commitments": [
    {
      "task": "string",
      "owner": "string or null",
      "deadline": "string or null",
      "deliverable": "string",
      "source_timestamp": 0.0,
      "source_quote": "exact substring from transcript",
      "segment_index": 0
    }
  ]
}

Transcript:
{{transcript}}
