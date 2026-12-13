import time
from fastapi import APIRouter

from app.providers.factory import get_llm_provider
from app.schemas.consensus import DemoAuditRequest, DemoAuditResponse
from app.services.commitment_service import CommitmentService
from app.services.consensus_service import ConsensusService
from app.services.extraction_service import ExtractionService
from app.services.grounding_service import GroundingService
from app.services.transcript_parser import TranscriptParserService

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/audit", response_model=DemoAuditResponse)
async def audit_demo_transcript(payload: DemoAuditRequest):
    """Public no-login endpoint for the landing page 'Try it now' X-Ray audit."""
    t0 = time.perf_counter()
    parser = TranscriptParserService()
    segments = parser.parse_text(payload.transcript, fmt="txt")
    llm = get_llm_provider()
    extraction = await ExtractionService(llm).extract(segments)

    grounding_svc = GroundingService()
    consensus_svc = ConsensusService(llm)
    commitment_svc = CommitmentService()

    audited_decisions = []
    for dec in extraction.decisions:
        g = grounding_svc.verify_quote(dec.source_quote, segments, dec.segment_index)
        c = await consensus_svc.analyze_decision(
            decision_statement=dec.statement,
            decision_segment_index=g.matched_segment_index,
            segments=segments,
            method=payload.method,
        )
        audited_decisions.append(
            {
                "topic": dec.topic,
                "statement": dec.statement,
                "source_quote": dec.source_quote,
                "timestamp_start": g.timestamp_start,
                "grounding_score": g.grounding_score,
                "possible_hallucination": g.possible_hallucination,
                "consensus_label": c.consensus_label,
                "consensus_score": c.consensus_score,
                "breakdown": c.breakdown,
                "unresolved_objections": [
                    o for o in c.objections if o["resolution_status"] == "ignored"
                ],
                "objections": c.objections,
                "stances": c.stances,
            }
        )

    audited_actions = []
    for ai in extraction.action_items:
        g = grounding_svc.verify_quote(ai.source_quote, segments, ai.segment_index)
        cm = commitment_svc.assess(
            task_text=ai.task,
            owner=ai.owner,
            due_date=ai.due_date,
            source_quote=ai.source_quote,
            speaker=ai.speaker,
            segment_index=g.matched_segment_index,
            segments=segments,
        )
        audited_actions.append(
            {
                "task": ai.task,
                "owner": ai.owner,
                "due_date": ai.due_date,
                "source_quote": ai.source_quote,
                "timestamp_start": g.timestamp_start,
                "grounding_score": g.grounding_score,
                "possible_hallucination": g.possible_hallucination,
                "commitment_type": cm.commitment_type,
                "confidence": cm.confidence,
                "needs_clarification": cm.needs_clarification,
                "signals": cm.signals,
            }
        )

    latency_ms = int((time.perf_counter() - t0) * 1000)
    return DemoAuditResponse(
        summary=extraction.summary,
        key_topics=extraction.key_topics,
        decisions=audited_decisions,
        action_items=audited_actions,
        method_used=payload.method,
        latency_ms=latency_ms,
    )
