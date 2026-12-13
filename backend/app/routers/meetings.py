from datetime import datetime, timezone
from pathlib import Path
import uuid
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse, PlainTextResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.meeting import Meeting
from app.models.series import Series
from app.models.user import User
from sqlalchemy import select
from app.repositories.meeting_repo import MeetingRepository
from app.schemas.meeting import (
    DecisionOut,
    DecisionReviewUpdate,
    MeetingListItemOut,
    MeetingReviewOut,
    MeetingStatusOut,
)
from app.services.audio_service import AudioService
from app.services.export_service import ExportService
from app.services.transcript_parser import TranscriptParserService
from app.workers.meeting_worker import process_meeting_job

router = APIRouter(prefix="/meetings", tags=["meetings"])
repo = MeetingRepository()

ALLOWED_EXTENSIONS = (
    AudioService.SUPPORTED_EXTENSIONS | TranscriptParserService.SUPPORTED_EXTENSIONS
)


@router.get("", response_model=list[MeetingListItemOut])
async def list_meetings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meetings = await repo.list_meetings(db)
    items: list[MeetingListItemOut] = []
    for m in meetings:
        scores = [d.consensus_score for d in m.decisions]
        fc_count = sum(1 for d in m.decisions if d.consensus_label == "FALSE_CONSENSUS")
        items.append(
            MeetingListItemOut(
                id=m.id,
                title=m.title,
                meeting_date=m.meeting_date,
                source_type=m.source_type,
                duration_seconds=m.duration_seconds,
                status=m.status,
                progress=m.progress,
                series_id=m.series_id,
                tags=[t.name for t in m.tags],
                decision_count=len(m.decisions),
                action_item_count=len(m.action_items),
                avg_consensus_score=round(sum(scores) / len(scores), 1) if scores else 0.0,
                false_consensus_count=fc_count,
            )
        )
    return items


@router.post("/upload", response_model=MeetingStatusOut, status_code=status.HTTP_202_ACCEPTED)
async def upload_meeting(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    tags: str = Form(""),
    meeting_date: str | None = Form(None),
    series_id: int | None = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    settings = get_settings()
    filename = Path(file.filename or "upload.txt").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB upload limit",
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{filename}"
    dest_path = upload_dir / safe_name
    dest_path.write_bytes(content)

    source_type = "audio" if ext in AudioService.SUPPORTED_EXTENSIONS else "transcript"
    parsed_date = datetime.now(timezone.utc)
    if meeting_date:
        try:
            parsed_date = datetime.fromisoformat(meeting_date.replace("Z", "+00:00"))
        except ValueError:
            pass

    if series_id is not None:
        ser = (await db.execute(select(Series).where(Series.id == series_id))).scalar_one_or_none()
        if not ser:
            raise HTTPException(status_code=404, detail="Series not found")

    meeting = Meeting(
        title=title.strip() or filename,
        meeting_date=parsed_date,
        source_type=source_type,
        original_filename=filename,
        file_path=str(dest_path),
        series_id=series_id,
        status="queued",
        progress=5,
        status_message="Queued for transcription and audit",
        created_by_id=current_user.id,
    )
    tag_names = [t.strip() for t in tags.split(",") if t.strip()]
    if tag_names:
        meeting.tags = await repo.get_or_create_tags(db, tag_names)

    db.add(meeting)
    await db.flush()
    if source_type == "audio":
        meeting.audio_url = f"/meetings/{meeting.id}/audio"
    await db.commit()
    await db.refresh(meeting)

    background_tasks.add_task(process_meeting_job, meeting.id)

    return MeetingStatusOut(
        id=meeting.id,
        title=meeting.title,
        status=meeting.status,
        progress=meeting.progress,
        status_message=meeting.status_message,
        error_message=meeting.error_message,
    )


@router.get("/{meeting_id}/status", response_model=MeetingStatusOut)
async def get_meeting_status(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return MeetingStatusOut(
        id=meeting.id,
        title=meeting.title,
        status=meeting.status,
        progress=meeting.progress,
        status_message=meeting.status_message,
        error_message=meeting.error_message,
    )


@router.get("/{meeting_id}/review", response_model=MeetingReviewOut)
async def get_meeting_review(
    meeting_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    from app.routers.commitments import _to_commitment_out

    return MeetingReviewOut(
        id=meeting.id,
        title=meeting.title,
        meeting_date=meeting.meeting_date,
        source_type=meeting.source_type,
        audio_url=meeting.audio_url,
        duration_seconds=meeting.duration_seconds,
        status=meeting.status,
        progress=meeting.progress,
        status_message=meeting.status_message,
        series_id=meeting.series_id,
        tags=[t.name for t in meeting.tags],
        summary=meeting.summary,
        segments=meeting.segments,
        decisions=meeting.decisions,
        action_items=meeting.action_items,
        commitments=[_to_commitment_out(c) for c in meeting.commitments],
    )


@router.patch("/{meeting_id}/decisions/{decision_id}", response_model=DecisionOut)
async def update_decision_review(
    meeting_id: int,
    decision_id: int,
    payload: DecisionReviewUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    target = next((d for d in meeting.decisions if d.id == decision_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Decision not found")
    if payload.statement:
        target.statement = payload.statement
    if payload.topic:
        target.topic = payload.topic
    target.review_status = payload.review_status
    await db.commit()
    await db.refresh(target)
    return target


@router.get("/{meeting_id}/audio")
async def stream_meeting_audio(meeting_id: int, db: AsyncSession = Depends(get_db)):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting or not meeting.file_path or not Path(meeting.file_path).exists():
        raise HTTPException(status_code=404, detail="Audio file not available")
    return FileResponse(meeting.file_path)


@router.get("/{meeting_id}/export")
async def export_meeting(
    meeting_id: int,
    format: str = Query("md", pattern="^(md|pdf)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    meeting = await repo.get_by_id(db, meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    exporter = ExportService()
    if format == "pdf":
        pdf_bytes = exporter.to_pdf(meeting)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="verimeet_{meeting_id}.pdf"'},
        )
    md_text = exporter.to_markdown(meeting)
    return PlainTextResponse(
        content=md_text,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="verimeet_{meeting_id}.md"'},
    )
