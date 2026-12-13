import re
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import load_consensus_config
from app.core.prompts import load_prompt
from app.models.decision import Decision, DecisionFlag
from app.models.meeting import Meeting
from app.providers.factory import get_llm_provider
from app.providers.llm_base import LLMProvider, cosine_similarity
from app.schemas.extraction import DriftExplanationPayload


_NEGATION_WORDS = {"cancel", "cancelled", "delay", "delayed", "postpone", "postponed", "revert", "reverted", "reverse", "stop", "drop", "pause", "instead", "not", "never", "halt", "abort"}
_AFFIRM_WORDS = {"launch", "ship", "approve", "approved", "confirm", "confirmed", "proceed", "go-live", "enable", "keep"}


def detect_polarity_flip(prior_text: str, new_text: str) -> bool:
    p_tokens = set(re.findall(r"[a-z0-9-]+", prior_text.lower()))
    n_tokens = set(re.findall(r"[a-z0-9-]+", new_text.lower()))
    p_neg = bool(p_tokens & _NEGATION_WORDS)
    n_neg = bool(n_tokens & _NEGATION_WORDS)
    if p_neg != n_neg:
        return True
    # Also detect date/budget/numeric shifts that contradict an earlier locked date/number
    p_days = set(re.findall(r"\b(monday|tuesday|wednesday|thursday|friday|q[1-4])\b", prior_text.lower()))
    n_days = set(re.findall(r"\b(monday|tuesday|wednesday|thursday|friday|q[1-4])\b", new_text.lower()))
    if p_days and n_days and p_days != n_days and ("move" in n_tokens or "push" in n_tokens or "delay" in n_tokens or "switch" in n_tokens):
        return True
    return False


class DriftService:
    """Feature C: Cross-Meeting Decision Drift, Repeat, and Reversal Detector."""

    def __init__(self, llm: LLMProvider | None = None):
        self.llm = llm or get_llm_provider()

    async def evaluate_meeting_decisions(
        self, db: AsyncSession, meeting: Meeting
    ) -> list[DecisionFlag]:
        cfg = load_consensus_config().get("drift_thresholds", {})
        repeat_sim = float(cfg.get("repeat_similarity", 0.86))
        drift_sim = float(cfg.get("drift_similarity", 0.62))

        prior_stmt = (
            select(Decision)
            .join(Meeting, Decision.meeting_id == Meeting.id)
            .options(selectinload(Decision.meeting))
            .where(Decision.meeting_id != meeting.id)
            .where(Meeting.meeting_date <= meeting.meeting_date)
        )
        prior_decisions = list((await db.execute(prior_stmt)).scalars().all())
        created_flags: list[DecisionFlag] = []

        for decision in meeting.decisions:
            if not decision.embedding:
                decision.embedding = await self.llm.embed(
                    f"{decision.topic}: {decision.statement}"
                )

            best_prior: Decision | None = None
            best_sim = 0.0
            for prior in prior_decisions:
                if not prior.embedding:
                    continue
                sim = cosine_similarity(decision.embedding, prior.embedding)
                # Topic match bonus
                if prior.topic.lower() == decision.topic.lower():
                    sim = min(1.0, sim + 0.12)
                if sim > best_sim:
                    best_sim = sim
                    best_prior = prior

            if not best_prior or best_sim < drift_sim:
                continue

            if detect_polarity_flip(best_prior.statement, decision.statement):
                flag_type = "REVERSAL"
            elif best_sim >= repeat_sim and not self._has_numeric_change(best_prior.statement, decision.statement):
                flag_type = "REPEAT"
            else:
                flag_type = "DRIFT"

            explanation = await self._explain_drift(
                flag_type=flag_type,
                earlier_decision=best_prior,
                newer_decision=decision,
                newer_meeting=meeting,
            )

            flag = DecisionFlag(
                decision_id=decision.id,
                prior_decision_id=best_prior.id,
                flag_type=flag_type,
                similarity_score=round(best_sim, 3),
                explanation=explanation,
            )
            db.add(flag)
            created_flags.append(flag)

        await db.flush()
        return created_flags

    async def _explain_drift(
        self,
        flag_type: str,
        earlier_decision: Decision,
        newer_decision: Decision,
        newer_meeting: Meeting,
    ) -> str:
        earlier_meeting_title = (
            earlier_decision.meeting.title if earlier_decision.meeting else f"Meeting #{earlier_decision.meeting_id}"
        )
        earlier_date = (
            earlier_decision.meeting.meeting_date.strftime("%Y-%m-%d")
            if earlier_decision.meeting
            else "Earlier"
        )
        prompt = load_prompt(
            "drift_explanation_v1.md",
            flag_type=flag_type,
            earlier_date=earlier_date,
            earlier_meeting=earlier_meeting_title,
            earlier_statement=earlier_decision.statement,
            newer_date=newer_meeting.meeting_date.strftime("%Y-%m-%d"),
            newer_meeting=newer_meeting.title,
            newer_statement=newer_decision.statement,
        )
        res = await self.llm.generate_json(prompt, DriftExplanationPayload, retries=1)
        return res.explanation

    @staticmethod
    def _has_numeric_change(a: str, b: str) -> bool:
        nums_a = re.findall(r"\$?\d+[kKmMbB%]?", a)
        nums_b = re.findall(r"\$?\d+[kKmMbB%]?", b)
        return bool(nums_a and nums_b and nums_a != nums_b)
