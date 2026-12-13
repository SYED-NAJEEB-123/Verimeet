from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.repositories.decision_repo import DecisionRepository
from app.repositories.meeting_repo import MeetingRepository
from app.schemas.consensus import DecisionConsensusOut
from app.schemas.drift import DriftEventOut, TopicTimelineNode, TopicTimelineOut
from app.services.consensus_service import ConsensusService

router = APIRouter(prefix="/decisions", tags=["decisions"])
decision_repo = DecisionRepository()
meeting_repo = MeetingRepository()


@router.get("/drift")
async def get_decision_drift(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    flags = await decision_repo.list_drift_flags(db)
    events: list[DriftEventOut] = []
    flag_by_decision: dict[int, object] = {}

    for fl in flags:
        flag_by_decision[fl.decision_id] = fl
        d = fl.decision
        prior = fl.prior_decision
        events.append(
            DriftEventOut(
                flag_id=fl.id,
                flag_type=fl.flag_type,
                similarity_score=fl.similarity_score,
                explanation=fl.explanation,
                decision_id=d.id,
                decision_statement=d.statement,
                decision_topic=d.topic,
                meeting_id=d.meeting_id,
                meeting_title=d.meeting.title if d.meeting else "",
                meeting_date=d.meeting.meeting_date if d.meeting else d.created_at,
                consensus_label=d.consensus_label,
                consensus_score=d.consensus_score,
                prior_decision_id=prior.id if prior else None,
                prior_statement=prior.statement if prior else None,
                prior_meeting_title=prior.meeting.title if (prior and prior.meeting) else None,
                prior_meeting_date=prior.meeting.meeting_date if (prior and prior.meeting) else None,
            )
        )

    # Build per-topic timelines across all meetings
    meetings = await meeting_repo.list_meetings(db)
    topic_map: dict[str, list[TopicTimelineNode]] = defaultdict(list)
    for m in sorted(meetings, key=lambda x: x.meeting_date):
        for d in m.decisions:
            fl = flag_by_decision.get(d.id)
            topic_map[d.topic].append(
                TopicTimelineNode(
                    decision_id=d.id,
                    meeting_id=m.id,
                    meeting_title=m.title,
                    meeting_date=m.meeting_date,
                    statement=d.statement,
                    consensus_label=d.consensus_label,
                    consensus_score=d.consensus_score,
                    flag_type=fl.flag_type if fl else None,
                    explanation=fl.explanation if fl else None,
                )
            )

    timelines = [
        TopicTimelineOut(topic=topic, nodes=nodes)
        for topic, nodes in sorted(topic_map.items())
    ]
    return {"events": events, "timelines": timelines}


@router.get("/at-risk")
async def get_decisions_at_risk(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    decisions = await decision_repo.list_decisions_at_risk(db)
    return [
        {
            "decision_id": d.id,
            "meeting_id": d.meeting_id,
            "meeting_title": d.meeting.title if d.meeting else "",
            "meeting_date": d.meeting.meeting_date.isoformat() if d.meeting else None,
            "topic": d.topic,
            "statement": d.statement,
            "source_quote": d.source_quote,
            "timestamp_start": d.timestamp_start,
            "consensus_label": d.consensus_label,
            "consensus_score": d.consensus_score,
            "unresolved_objections": [
                {
                    "id": o.id,
                    "speaker": o.speaker,
                    "quote": o.quote,
                    "timestamp_start": o.timestamp_start,
                    "resolution_status": o.resolution_status,
                    "explanation": o.explanation,
                }
                for o in d.objections
                if o.resolution_status == "ignored"
            ],
        }
        for d in decisions
    ]


@router.get("/{decision_id}/consensus", response_model=DecisionConsensusOut)
async def get_decision_consensus(
    decision_id: int,
    method: str | None = Query(None, pattern="^(verimeet_full|rule_based|single_prompt_llm)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    decision = await decision_repo.get_by_id(db, decision_id)
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found")

    if method and method != "verimeet_full":
        meeting = await meeting_repo.get_by_id(db, decision.meeting_id)
        segs = meeting.segments if meeting else []
        live = await ConsensusService().analyze_decision(
            decision_statement=decision.statement,
            decision_segment_index=decision.segment_index,
            segments=segs,
            method=method,
        )
        return DecisionConsensusOut(
            decision_id=decision.id,
            meeting_id=decision.meeting_id,
            meeting_title=decision.meeting.title if decision.meeting else None,
            topic=decision.topic,
            statement=decision.statement,
            source_quote=decision.source_quote,
            timestamp_start=decision.timestamp_start,
            consensus_label=live.consensus_label,
            consensus_score=live.consensus_score,
            breakdown=live.breakdown,
            stance_tags=[],
            objections=[],
            unresolved_objections=[],
        )

    unresolved = [o for o in decision.objections if o.resolution_status == "ignored"]
    return DecisionConsensusOut(
        decision_id=decision.id,
        meeting_id=decision.meeting_id,
        meeting_title=decision.meeting.title if decision.meeting else None,
        topic=decision.topic,
        statement=decision.statement,
        source_quote=decision.source_quote,
        timestamp_start=decision.timestamp_start,
        consensus_label=decision.consensus_label,
        consensus_score=decision.consensus_score,
        breakdown=decision.consensus_breakdown or {},
        stance_tags=decision.stance_tags,
        objections=decision.objections,
        unresolved_objections=unresolved,
    )
