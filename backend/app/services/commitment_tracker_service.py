import re
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.prompts import load_prompt
from app.models.commitment import Commitment
from app.models.meeting import Meeting
from app.providers.factory import get_llm_provider
from app.providers.llm_base import LLMProvider
from app.schemas.commitment_tracker import (
    CommitmentClarityLLMResult,
    CommitmentExtractionPayload,
    FollowupCheckResponse,
    FollowupCheckResultItem,
    FollowupVerifyLLMResult,
)
from app.services.embedding_service import EmbeddingService
from app.services.extraction_service import format_segments_for_prompt
from app.services.grounding_service import GroundingService


_VAGUE_PHRASES = (
    "look into",
    "check on",
    "explore",
    "maybe",
    "try to",
    "if i have time",
    "think about",
    "soon",
    "asap",
    "stuff",
    "things",
    "follow up on it",
)


def compute_rule_clarity(
    owner: str | None,
    deadline: str | None,
    deliverable: str,
    source_quote: str,
) -> dict:
    """Rule-based component of the Commitment Clarity Score (0-70 pts before penalty).

    Formula:
        rule_score = (25 if owner_present) + (25 if deadline_present)
                     + (20 if concrete_deliverable else 5)
        vagueness_penalty = 15 if hedging/vague phrase detected else 0
        final_clarity = clamp(0, 100, rule_score + llm_specificity_score - vagueness_penalty)
    """
    owner_present = bool(
        owner and owner.strip() and owner.strip().lower() not in ("unassigned", "tbd", "someone", "none", "null")
    )
    deadline_present = bool(
        deadline and deadline.strip() and deadline.strip().lower() not in ("tbd", "none", "null", "soon", "eventually")
    )

    low_combined = f"{deliverable} {source_quote}".lower()
    matched_vague = [p for p in _VAGUE_PHRASES if p in low_combined]
    content_words = [w for w in re.findall(r"[a-z0-9]+", deliverable.lower()) if len(w) > 2]
    concrete_deliverable = len(content_words) >= 3 and not matched_vague

    rule_score = (
        (25.0 if owner_present else 0.0)
        + (25.0 if deadline_present else 0.0)
        + (20.0 if concrete_deliverable else 5.0)
    )
    vagueness_penalty = 15.0 if matched_vague else 0.0

    return {
        "owner_present": owner_present,
        "deadline_present": deadline_present,
        "concrete_deliverable": concrete_deliverable,
        "matched_vague_phrases": matched_vague,
        "rule_score": rule_score,
        "vagueness_penalty": vagueness_penalty,
    }


class CommitmentTrackerService:
    """Extracts structured commitments, scores clarity, and verifies cross-meeting follow-through."""

    def __init__(
        self,
        llm: LLMProvider | None = None,
        embedder: EmbeddingService | None = None,
    ):
        self.llm = llm or get_llm_provider()
        self.embedder = embedder or EmbeddingService()
        self.grounding = GroundingService()

    async def extract_commitments(
        self, db: AsyncSession, meeting: Meeting, replace_existing: bool = True
    ) -> list[Commitment]:
        if not meeting.segments:
            return []

        if replace_existing:
            await db.execute(delete(Commitment).where(Commitment.meeting_id == meeting.id))
            await db.flush()

        formatted = format_segments_for_prompt(meeting.segments)
        prompt = load_prompt("commitment_extraction_v1.md", transcript=formatted)
        extracted = await self.llm.generate_json(prompt, CommitmentExtractionPayload, retries=2)

        created: list[Commitment] = []
        for item in extracted.commitments:
            g = self.grounding.verify_quote(item.source_quote, meeting.segments, item.segment_index)

            # Clarity scoring: rule-based (0-70) + LLM specificity (0-30) - vagueness penalty
            rule_info = compute_rule_clarity(
                item.owner, item.deadline, item.deliverable, item.source_quote
            )
            clarity_prompt = load_prompt(
                "commitment_clarity_v1.md",
                task=item.task,
                owner=item.owner or "None",
                deadline=item.deadline or "None",
                deliverable=item.deliverable,
                source_quote=item.source_quote,
            )
            llm_clarity = await self.llm.generate_json(
                clarity_prompt, CommitmentClarityLLMResult, retries=1
            )

            raw_score = (
                rule_info["rule_score"]
                + float(llm_clarity.specificity_score)
                - rule_info["vagueness_penalty"]
            )
            clarity_score = round(max(0.0, min(100.0, raw_score)), 1)
            is_vague = bool(
                clarity_score < 65.0
                or llm_clarity.is_vague
                or rule_info["matched_vague_phrases"]
            )

            vague_reason = llm_clarity.reason
            if is_vague and not vague_reason:
                if not rule_info["owner_present"]:
                    vague_reason = "Missing explicit commitment owner."
                elif not rule_info["deadline_present"]:
                    vague_reason = "Missing explicit deadline."
                else:
                    vague_reason = "Deliverable lacks concrete completion criteria."

            suggested_rewrite = llm_clarity.suggested_rewrite if is_vague else None
            if is_vague and not suggested_rewrite:
                who = item.owner or "Owner"
                when = item.deadline or "by Friday 5pm"
                suggested_rewrite = f"{who} will deliver {item.deliverable} {when}."

            linked_decision_id = self._find_related_decision_id(meeting, g.matched_segment_index, item.task)
            emb = await self.embedder.embed_text(f"{item.task} | {item.deliverable}")

            commitment = Commitment(
                meeting_id=meeting.id,
                series_id=meeting.series_id,
                decision_id=linked_decision_id,
                task=item.task,
                owner=item.owner,
                deadline=item.deadline,
                deliverable=item.deliverable,
                source_timestamp=g.timestamp_start,
                source_quote=item.source_quote,
                segment_index=g.matched_segment_index,
                clarity_score=clarity_score,
                clarity_breakdown={
                    **rule_info,
                    "llm_specificity_score": llm_clarity.specificity_score,
                    "formula": "clamp(0, 100, rule_score(0..70) + llm_specificity(0..30) - vagueness_penalty(15))",
                },
                is_vague=is_vague,
                vague_reason=vague_reason,
                suggested_rewrite=suggested_rewrite,
                status="Open",
                embedding=emb,
            )
            db.add(commitment)
            created.append(commitment)

        await db.flush()
        return created

    async def run_followup_check(
        self, db: AsyncSession, meeting: Meeting
    ) -> FollowupCheckResponse:
        if not meeting.series_id:
            raise ValueError("Meeting must belong to a series to run cross-meeting follow-up check")

        threshold = float(get_settings().FOLLOWUP_SIMILARITY_THRESHOLD)

        open_stmt = (
            select(Commitment)
            .where(Commitment.series_id == meeting.series_id)
            .where(Commitment.meeting_id != meeting.id)
            .where(Commitment.status.in_(["Open", "Discussed", "Silently Ignored"]))
            .order_by(Commitment.created_at.asc())
        )
        open_commitments = list((await db.execute(open_stmt)).scalars().all())
        if not open_commitments or not meeting.segments:
            return FollowupCheckResponse(
                meeting_id=meeting.id,
                series_id=meeting.series_id,
                checked_count=len(open_commitments),
                updated_count=0,
                results=[],
            )

        # Precompute embeddings for each transcript segment in the new meeting
        seg_embeddings: list[tuple[object, list[float]]] = []
        for seg in meeting.segments:
            emb = await self.embedder.embed_text(getattr(seg, "text", ""))
            seg_embeddings.append((seg, emb))

        results: list[FollowupCheckResultItem] = []
        updated_count = 0

        for comm in open_commitments:
            comm_emb = comm.embedding or await self.embedder.embed_text(
                f"{comm.task} | {comm.deliverable}"
            )
            if not comm.embedding:
                comm.embedding = comm_emb

            # Score all segments via cosine similarity + light keyword overlap boost
            comm_tokens = set(re.findall(r"[a-z0-9]{3,}", f"{comm.task} {comm.deliverable}".lower()))
            scored: list[tuple[float, object]] = []
            for seg, s_emb in seg_embeddings:
                sim = self.embedder.similarity(comm_emb, s_emb)
                seg_tokens = set(re.findall(r"[a-z0-9]{3,}", getattr(seg, "text", "").lower()))
                overlap = len(comm_tokens & seg_tokens) / max(1, len(comm_tokens))
                combined = max(sim, 0.55 * sim + 0.45 * overlap)
                scored.append((combined, seg))

            scored.sort(key=lambda pair: pair[0], reverse=True)
            top_matches = [(score, seg) for score, seg in scored[:3] if score >= threshold]

            prev_status = comm.status
            if not top_matches:
                comm.status = "Silently Ignored"
                comm.similarity_score = round(scored[0][0], 3) if scored else 0.0
                comm.evidence_snippet = None
                comm.evidence_timestamp = None
                comm.evidence_meeting_id = meeting.id
                comm.followup_rationale = "No segment in the follow-up meeting matched this open commitment."
                updated_count += 1
                results.append(
                    FollowupCheckResultItem(
                        commitment_id=comm.id,
                        task=comm.task,
                        previous_status=prev_status,
                        new_status=comm.status,
                        similarity_score=comm.similarity_score,
                        evidence_snippet=None,
                        evidence_timestamp=None,
                        rationale=comm.followup_rationale,
                    )
                )
                continue

            candidate_segs = [seg for _, seg in top_matches]
            best_sim = round(top_matches[0][0], 3)
            verify_prompt = load_prompt(
                "followup_verify_v1.md",
                task=comm.task,
                owner=comm.owner or "Unassigned",
                deadline=comm.deadline or "None",
                deliverable=comm.deliverable,
                candidate_segments=format_segments_for_prompt(candidate_segs),
            )
            verdict = await self.llm.generate_json(
                verify_prompt, FollowupVerifyLLMResult, retries=1
            )

            seg_by_idx = {int(getattr(s, "segment_index", 0)): s for s in candidate_segs}
            matched_seg = seg_by_idx.get(
                verdict.evidence_segment_index if verdict.evidence_segment_index is not None else -1,
                candidate_segs[0],
            )

            comm.status = verdict.status
            comm.similarity_score = best_sim
            comm.followup_rationale = verdict.rationale
            comm.evidence_meeting_id = meeting.id
            if verdict.status == "Silently Ignored":
                comm.evidence_snippet = None
                comm.evidence_timestamp = None
            else:
                comm.evidence_snippet = verdict.evidence_snippet or getattr(matched_seg, "text", "")
                comm.evidence_timestamp = float(getattr(matched_seg, "start_time", 0.0))

            updated_count += 1
            results.append(
                FollowupCheckResultItem(
                    commitment_id=comm.id,
                    task=comm.task,
                    previous_status=prev_status,
                    new_status=comm.status,
                    similarity_score=best_sim,
                    evidence_snippet=comm.evidence_snippet,
                    evidence_timestamp=comm.evidence_timestamp,
                    rationale=verdict.rationale,
                )
            )

        await db.flush()
        return FollowupCheckResponse(
            meeting_id=meeting.id,
            series_id=meeting.series_id,
            checked_count=len(open_commitments),
            updated_count=updated_count,
            results=results,
        )

    @staticmethod
    def _find_related_decision_id(meeting: Meeting, segment_index: int, task_text: str) -> int | None:
        if not meeting.decisions:
            return None
        task_tokens = set(re.findall(r"[a-z0-9]{3,}", task_text.lower()))
        best_id: int | None = None
        best_score = -1.0
        for d in meeting.decisions:
            d_tokens = set(re.findall(r"[a-z0-9]{3,}", f"{d.topic} {d.statement}".lower()))
            overlap = len(task_tokens & d_tokens) / max(1, len(task_tokens | d_tokens))
            dist_bonus = 0.25 if abs(d.segment_index - segment_index) <= 4 else 0.0
            score = overlap + dist_bonus
            if score > best_score and score >= 0.2:
                best_score = score
                best_id = d.id
        return best_id
