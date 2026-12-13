from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.minutes import MinutesOfMeeting
from app.models.user import User
from app.repositories.meeting_repo import MeetingRepository
from app.schemas.minutes import MinutesContent, MinutesOut
from app.services.minutes_service import MinutesService

router = APIRouter(prefix="/meetings", tags=["minutes"])
repo = MeetingRepository()


@router.post("/{meeting_id}/minutes/generate", response_model=MinutesOut)
async def generate_meeting_minutes(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    if not meeting.segments:
        raise HTTPException(
            status_code=400, detail="Meeting has no transcript segments yet"
        )

    record = await MinutesService().generate_minutes(db, meeting)
    await db.commit()
    await db.refresh(record)
    return MinutesOut(
        id=record.id,
        meeting_id=record.meeting_id,
        content=MinutesContent.model_validate(record.content),
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.put("/{meeting_id}/minutes", response_model=MinutesOut)
async def update_meeting_minutes(
    meeting_id: int,
    payload: MinutesContent,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    record = (
        await db.execute(
            select(MinutesOfMeeting).where(MinutesOfMeeting.meeting_id == meeting_id)
        )
    ).scalar_one_or_none()
    if record:
        record.content = payload.model_dump()
    else:
        record = MinutesOfMeeting(meeting_id=meeting_id, content=payload.model_dump())
        db.add(record)
    await db.commit()
    await db.refresh(record)
    return MinutesOut(
        id=record.id,
        meeting_id=record.meeting_id,
        content=MinutesContent.model_validate(record.content),
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.get("/{meeting_id}/minutes")
async def get_meeting_minutes(
    meeting_id: int,
    format: str = Query("json", pattern="^(json|pdf|docx)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    record = (
        await db.execute(
            select(MinutesOfMeeting).where(MinutesOfMeeting.meeting_id == meeting_id)
        )
    ).scalar_one_or_none()

    svc = MinutesService()
    if not record:
        if not meeting.segments:
            raise HTTPException(status_code=404, detail="Minutes not generated yet")
        record = await svc.generate_minutes(db, meeting)
        await db.commit()
        await db.refresh(record)

    content = MinutesContent.model_validate(record.content)
    if format == "pdf":
        pdf_bytes = svc.render_pdf(content)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="verimeet_mom_{meeting_id}.pdf"'
            },
        )
    if format == "docx":
        docx_bytes = svc.render_docx(content)
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f'attachment; filename="verimeet_mom_{meeting_id}.docx"'
            },
        )

    return MinutesOut(
        id=record.id,
        meeting_id=record.meeting_id,
        content=content,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )
