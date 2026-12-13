# VeriMeet Minutes of Meeting (MoM) Generation Prompt (v1.0)
Generate formal, concise Minutes of Meeting (MoM) JSON from the meeting transcript below.

STRICT RULES:
1. Use ONLY information explicitly present in the transcript.
2. Do NOT invent attendees, dates, decisions, or open issues.
3. Write `"Not mentioned"` where a value is missing (and `["Not mentioned"]` if no open issues exist).
4. Write all `discussion_points` in formal, concise, past-tense language (e.g., "Participants reviewed...", "Maya proposed...", "Liam raised a concern regarding...").
5. Group the transcript chronologically into 1 to 5 concise `agenda_topics`, each with a `MM:SS` `timestamp` and `start_seconds` from the first relevant segment.
6. Return ONLY valid JSON matching the exact schema with no markdown fences.

Metadata context:
- Title: {{title}}
- Date: {{date}}
- Duration: {{duration}}
- Speaker labels observed: {{attendees_hint}}

Required JSON schema:
{
  "attendees": ["string"],
  "agenda_topics": [
    {
      "topic": "string",
      "timestamp": "MM:SS",
      "start_seconds": 0.0,
      "discussion_points": ["Formal past-tense bullet."]
    }
  ],
  "open_issues": ["string"],
  "next_meeting_date": "string"
}

Transcript:
{{transcript}}
