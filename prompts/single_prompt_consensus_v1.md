# VeriMeet Single-Prompt Consensus Baseline (v1.0)
Given a meeting decision and its surrounding discussion window, classify consensus into one of:
EXPLICIT, IMPLICIT, CONTESTED, FALSE_CONSENSUS
and give a confidence score from 0 to 100.

Decision: "{{decision_statement}}"
Discussion window:
{{window_segments}}

Return ONLY valid JSON:
{
  "consensus_label": "EXPLICIT|IMPLICIT|CONTESTED|FALSE_CONSENSUS",
  "consensus_score": 0.0,
  "rationale": "short explanation"
}
