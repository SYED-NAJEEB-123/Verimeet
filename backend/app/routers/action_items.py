from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.task import Task
from app.models.user import User
from app.repositories.meeting_repo import MeetingRepository
from app.schemas.meeting import ActionItemConfirmIn
from app.schemas.task import TaskOut

router = APIRouter(prefix="/action-items", tags=["action-items"])
repo = MeetingRepository()


@router.post("/{action_item_id}/confirm")
async def confirm_action_item(
    action_item_id: int,
    payload: ActionItemConfirmIn,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = await repo.get_action_item(db, action_item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Action item not found")

    if payload.task_text is not None:
        item.task_text = payload.task_text
    if payload.owner is not None:
        item.owner = payload.owner
    if payload.due_date is not None:
        item.due_date_text = payload.due_date

    if payload.action == "reject":
        item.review_status = "rejected"
        await db.commit()
        return {"action_item_id": item.id, "review_status": "rejected", "task": None}

    if payload.action == "edit":
        await db.commit()
        return {"action_item_id": item.id, "review_status": item.review_status, "task": None}

    # action == "confirm" -> create or return task
    item.review_status = "confirmed"
    if item.task:
        task = item.task
        task.title = item.task_text[:255]
        task.owner_name = item.owner
        task.due_date = item.due_date_text
        task.priority = "High" if item.is_zombie else payload.priority
    else:
        priority = "High" if item.is_zombie else payload.priority
        task = Task(
            action_item_id=item.id,
            meeting_id=item.meeting_id,
            assignee_id=payload.assignee_id,
            owner_name=item.owner,
            title=item.task_text[:255],
            description=f"Evidence ({item.timestamp_start:.1f}s): \"{item.source_quote}\"",
            status="Todo",
            priority=priority,
            due_date=item.due_date_text,
            is_zombie=item.is_zombie,
            occurrence_count=item.occurrence_count,
            commitment_type=item.commitment_type,
            commitment_confidence=item.confidence,
        )
        db.add(task)

    await db.commit()
    await db.refresh(task)
    return {
        "action_item_id": item.id,
        "review_status": item.review_status,
        "task": TaskOut.model_validate(task),
    }
