from dataclasses import dataclass
import re
from typing import Sequence
from app.core.config import load_consensus_config


@dataclass
class CommitmentAssessment:
    commitment_type: str  # FIRM | SOFT | ASSIGNED-BY-OTHERS
    confidence: float
    needs_clarification: bool
    signals: dict


_FIRM_MODALS = (
    "i'll", "i will", "will deliver", "will send", "will update", "will complete",
    "will ship", "commit to", "guaranteed", "definitely", "by ", "on it", "i'm on it",
)
_SOFT_HEDGES = (
    "might", "maybe", "try to", "if i have time", "hopefully", "probably",
    "could", "we should", "someone should", "we need to", "perhaps", "look into",
    "if possible", "not sure", "no promises",
)
_ACCEPTANCE_CUES = (
    "i'll do it", "got it", "sounds good", "yes, i'll", "on it", "confirmed",
    "will do", "i can handle", "i'll take", "count on it",
)


class CommitmentService:
    """Feature B: Commitment Strength Classifier & Confidence Scorer."""

    def assess(
        self,
        task_text: str,
        owner: str | None,
        due_date: str | None,
        source_quote: str,
        speaker: str | None,
        segment_index: int,
        segments: Sequence[object],
    ) -> CommitmentAssessment:
        cfg = load_consensus_config().get("commitment_weights", {})
        w_owner = float(cfg.get("explicit_owner", 25))
        w_due = float(cfg.get("explicit_deadline", 25))
        w_modal = float(cfg.get("firm_modal_verb", 25))
        w_accept = float(cfg.get("owner_acceptance_in_transcript", 25))
        hedge_penalty = float(cfg.get("soft_hedge_penalty", 20))
        clarify_threshold = float(cfg.get("needs_clarification_threshold", 60))

        low_quote = source_quote.lower()
        low_task = task_text.lower()
        combined = f"{low_quote} {low_task}"

        has_owner = bool(owner and owner.strip() and owner.strip().lower() not in ("unassigned", "tbd", "someone"))
        has_due = bool(due_date and due_date.strip()) or bool(
            re.search(r"\b(by\s+(?:monday|tuesday|wednesday|thursday|friday|tomorrow|eow|end of week|next week|q[1-4]|\d{4}-\d{2}-\d{2})|today|tomorrow)\b", combined)
        )
        has_firm_modal = any(m in combined for m in _FIRM_MODALS)
        has_hedge = any(h in combined for h in _SOFT_HEDGES)

        # Check whether the owner spoke the commitment themselves or accepted in a later segment
        owner_lower = owner.strip().lower() if owner else ""
        speaker_lower = speaker.strip().lower() if speaker else ""
        self_committed = bool(has_owner and speaker_lower and owner_lower in speaker_lower)

        owner_accepted = self_committed
        assigned_by_other = bool(has_owner and speaker_lower and owner_lower not in speaker_lower)

        if assigned_by_other and segments:
            # Look ahead up to 5 segments for owner acceptance
            for seg in segments:
                seg_idx = getattr(seg, "segment_index", 0)
                if segment_index < seg_idx <= segment_index + 5:
                    seg_spk = getattr(seg, "speaker", "").lower()
                    seg_txt = getattr(seg, "text", "").lower()
                    if owner_lower in seg_spk and any(c in seg_txt for c in _ACCEPTANCE_CUES):
                        owner_accepted = True
                        break

        score = 0.0
        if has_owner:
            score += w_owner
        if has_due:
            score += w_due
        if has_firm_modal and not has_hedge:
            score += w_modal
        elif has_firm_modal and has_hedge:
            score += w_modal * 0.4
        if owner_accepted:
            score += w_accept
        if has_hedge:
            score -= hedge_penalty

        score = round(max(0.0, min(100.0, score)), 1)

        if assigned_by_other and not owner_accepted:
            ctype = "ASSIGNED-BY-OTHERS"
        elif score >= clarify_threshold and not has_hedge and has_owner:
            ctype = "FIRM"
        else:
            ctype = "SOFT"

        needs_clarification = (ctype != "FIRM") or (score < clarify_threshold)

        return CommitmentAssessment(
            commitment_type=ctype,
            confidence=score,
            needs_clarification=needs_clarification,
            signals={
                "explicit_owner": has_owner,
                "explicit_deadline": has_due,
                "firm_modal_verb": has_firm_modal,
                "hedging_detected": has_hedge,
                "owner_accepted": owner_accepted,
                "assigned_by_other": assigned_by_other,
            },
        )
