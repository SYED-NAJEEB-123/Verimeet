from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.commitment import Commitment
from app.models.decision import Decision
from app.models.meeting import Meeting
from app.models.series import Series
from app.models.user import User
from app.repositories.meeting_repo import MeetingRepository
from app.schemas.commitment_tracker import (
    CommitmentOut,
    DecisionFollowThroughOut,
    FollowupCheckResponse,
    SeriesCommitmentsResponse,
    SeriesCreateIn,
    SeriesOut,
)
from app.services.commitment_tracker_service import CommitmentTrackerService

router = APIRouter(tags=["commitments"])
meeting_repo = MeetingRepository()


def _to_commitment_out(c: Commitment) -> CommitmentOut:
    return CommitmentOut(
        id=c.id,
        meeting_id=c.meeting_id,
        meeting_title=c.meeting.title if c.meeting else None,
        series_id=c.series_id,
        decision_id=c.decision_id,
        task=c.task,
        owner=c.owner,
        deadline=c.deadline,
        deliverable=c.deliverable,
        source_timestamp=c.source_timestamp,
        source_quote=c.source_quote,
        segment_index=c.segment_index,
        clarity_score=c.clarity_score,
        clarity_breakdown=c.clarity_breakdown,
        is_vague=c.is_vague,
        vague_reason=c.vague_reason,
        suggested_rewrite=c.suggested_rewrite,
        status=c.status,
        evidence_snippet=c.evidence_snippet,
        evidence_timestamp=c.evidence_timestamp,
        evidence_meeting_id=c.evidence_meeting_id,
        evidence_meeting_title=c.evidence_meeting.title if c.evidence_meeting else None,
        similarity_score=c.similarity_score,
        followup_rationale=c.followup_rationale,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


@router.get("/series", response_model=list[SeriesOut])
async def list_series(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    series_list = list(
        (
            await db.execute(
                select(Series)
                .options(selectinload(Series.meetings), selectinload(Series.commitments))
                .order_by(Series.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    out: list[SeriesOut] = []
    for s in series_list:
        total = len(s.commitments)
        done = sum(1 for c in s.commitments if c.status == "Done")
        rate = round((done / total) * 100.0, 1) if total else 0.0
        out.append(
            SeriesOut(
                id=s.id,
                name=s.name,
                description=s.description,
                created_at=s.created_at,
                meeting_count=len(s.meetings),
                commitment_count=total,
                follow_through_rate=rate,
            )
        )
    return out


@router.post("/series", response_model=SeriesOut, status_code=status.HTTP_201_CREATED)
async def create_series(
    payload: SeriesCreateIn,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = (
        await db.execute(select(Series).where(Series.name == payload.name.strip()))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="A series with this name already exists")
    s = Series(name=payload.name.strip(), description=payload.description.strip())
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return SeriesOut(
        id=s.id,
        name=s.name,
        description=s.description,
        created_at=s.created_at,
        meeting_count=0,
        commitment_count=0,
        follow_through_rate=0.0,
    )


@router.post("/meetings/{meeting_id}/commitments/extract", response_model=list[CommitmentOut])
async def extract_meeting_commitments(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await meeting_repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if not meeting.segments:
        raise HTTPException(status_code=400, detail="Meeting has no transcript segments yet")

    tracker = CommitmentTrackerService()
    created = await tracker.extract_commitments(db, meeting, replace_existing=True)
    await db.commit()

    stmt = (
        select(Commitment)
        .options(selectinload(Commitment.meeting), selectinload(Commitment.evidence_meeting))
        .where(Commitment.meeting_id == meeting_id)
        .order_by(Commitment.source_timestamp.asc())
    )
    rows = list((await db.execute(stmt)).scalars().all())
    return [_to_commitment_out(c) for c in rows]


@router.get("/series/{series_id}/commitments", response_model=SeriesCommitmentsResponse)
async def get_series_commitments(
    series_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    series = (
        await db.execute(
            select(Series)
            .options(selectinload(Series.meetings))
            .where(Series.id == series_id)
        )
    ).scalar_one_or_none()
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")

    c_stmt = (
        select(Commitment)
        .options(selectinload(Commitment.meeting), selectinload(Commitment.evidence_meeting))
        .where(Commitment.series_id == series_id)
        .order_by(Commitment.created_at.desc(), Commitment.source_timestamp.asc())
    )
    commitments = list((await db.execute(c_stmt)).scalars().all())

    status_counts = {"Open": 0, "Done": 0, "Discussed": 0, "Dropped": 0, "Silently Ignored": 0}
    for c in commitments:
        status_counts[c.status] = status_counts.get(c.status, 0) + 1

    total = len(commitments)
    done_count = status_counts.get("Done", 0)
    follow_through_rate = round((done_count / total) * 100.0, 1) if total else 0.0

    # Combine with Consensus Integrity Analysis for all decisions in this series
    d_stmt = (
        select(Decision)
        .join(Meeting, Decision.meeting_id == Meeting.id)
        .options(selectinload(Decision.meeting))
        .where(Meeting.series_id == series_id)
        .order_by(Meeting.meeting_date.desc())
    )
    decisions = list((await db.execute(d_stmt)).scalars().all())
    by_decision: dict[int, list[CommitmentOut]] = {}
    by_meeting: dict[int, list[CommitmentOut]] = {}
    for c in commitments:
        out_c = _to_commitment_out(c)
        if c.decision_id:
            by_decision.setdefault(c.decision_id, []).append(out_c)
        by_meeting.setdefault(c.meeting_id, []).append(out_c)

    decisions_out: list[DecisionFollowThroughOut] = []
    for d in decisions:
        linked = by_decision.get(d.id) or by_meeting.get(d.meeting_id, [])
        if not linked:
            ft_status = "No Commitments Extracted"
        elif all(c.status == "Done" for c in linked):
            ft_status = "Followed Through"
        elif any(c.status == "Done" for c in linked):
            ft_status = "Partially Followed Through"
        elif any(c.status == "Silently Ignored" for c in linked):
            ft_status = "Silently Ignored"
        elif any(c.status == "Dropped" for c in linked):
            ft_status = "Dropped"
        elif any(c.status == "Discussed" for c in linked):
            ft_status = "In Discussion"
        else:
            ft_status = "Open"

        decisions_out.append(
            DecisionFollowThroughOut(
                decision_id=d.id,
                meeting_id=d.meeting_id,
                meeting_title=d.meeting.title if d.meeting else f"Meeting #{d.meeting_id}",
                topic=d.topic,
                statement=d.statement,
                consensus_label=d.consensus_label,
                consensus_score=d.consensus_score,
                agreement_was_real=d.consensus_label in ("EXPLICIT", "IMPLICIT"),
                followed_through_status=ft_status,
                linked_commitments=linked,
            )
        )

    series_out = SeriesOut(
        id=series.id,
        name=series.name,
        description=series.description,
        created_at=series.created_at,
        meeting_count=len(series.meetings),
        commitment_count=total,
        follow_through_rate=follow_through_rate,
    )

    return SeriesCommitmentsResponse(
        series=series_out,
        follow_through_rate=follow_through_rate,
        status_counts=status_counts,
        commitments=[_to_commitment_out(c) for c in commitments],
        decisions_with_followthrough=decisions_out,
    )


@router.post("/meetings/{meeting_id}/followup-check", response_model=FollowupCheckResponse)
async def run_meeting_followup_check(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await meeting_repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if not meeting.series_id:
        raise HTTPException(
            status_code=400,
            detail="Meeting is not assigned to a series; cannot run cross-meeting follow-up check",
        )
    if not meeting.segments:
        raise HTTPException(status_code=400, detail="Meeting has no transcript segments")

    tracker = CommitmentTrackerService()
    res = await tracker.run_followup_check(db, meeting)
    await db.commit()
    return res
