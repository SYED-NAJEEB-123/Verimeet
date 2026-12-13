# VeriMeet Stance Tagging Prompt (v1.0)
You are analyzing a discussion window around a meeting decision.
Decision statement: "{{decision_statement}}"

For each segment in the window, assign ONE stance label from:
- PROPOSE: Introduces or frames the proposal/decision
- AGREE: Expresses support, sign-off, or confirmation
- OBJECT: Raises a blocker, disagreement, risk, or counter-proposal
- QUESTION: Asks for clarification or raises an open uncertainty
- DEFER: Suggests postponing or delegating the decision
- NEUTRAL: Procedural, off-topic, or purely informational

Also estimate `hedging_score` (0.0 = completely certain, 1.0 = heavily hedged like "maybe", "I guess", "sort of").

Return ONLY valid JSON:
{
  "stances": [
    {
      "segment_index": 0,
      "speaker": "string",
      "stance": "PROPOSE|AGREE|OBJECT|QUESTION|DEFER|NEUTRAL",
      "hedging_score": 0.0,
      "rationale": "short 1-sentence reason"
    }
  ]
}

Discussion window segments:
{{window_segments}}
