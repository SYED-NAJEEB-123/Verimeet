from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.action_item import ActionItem
from app.models.commitment import Commitment
from app.models.decision import Decision
from app.models.meeting import Meeting, Tag


class MeetingRepository:
    async def get_by_id(self, db: AsyncSession, meeting_id: int) -> Meeting | None:
        stmt = (
            select(Meeting)
            .execution_options(populate_existing=True)
            .options(
                selectinload(Meeting.tags),
                selectinload(Meeting.summary),
                selectinload(Meeting.segments),
                selectinload(Meeting.decisions).selectinload(Decision.stance_tags),
                selectinload(Meeting.decisions).selectinload(Decision.objections),
                selectinload(Meeting.decisions).selectinload(Decision.flags),
                selectinload(Meeting.action_items),
                selectinload(Meeting.commitments).selectinload(Commitment.evidence_meeting),
                selectinload(Meeting.minutes),
            )
            .where(Meeting.id == meeting_id)
        )
        res = await db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_meetings(self, db: AsyncSession) -> list[Meeting]:
        stmt = (
            select(Meeting)
            .options(
                selectinload(Meeting.tags),
                selectinload(Meeting.decisions),
                selectinload(Meeting.action_items),
            )
            .order_by(Meeting.meeting_date.desc())
        )
        return list((await db.execute(stmt)).scalars().all())

    async def get_or_create_tags(self, db: AsyncSession, names: list[str]) -> list[Tag]:
        tags: list[Tag] = []
        for raw_name in names:
            name = raw_name.strip()
            if not name:
                continue
            res = await db.execute(select(Tag).where(Tag.name == name))
            tag = res.scalar_one_or_none()
            if not tag:
                tag = Tag(name=name)
                db.add(tag)
                await db.flush()
            tags.append(tag)
        return tags

    async def get_action_item(self, db: AsyncSession, action_item_id: int) -> ActionItem | None:
        res = await db.execute(
            select(ActionItem)
            .execution_options(populate_existing=True)
            .options(selectinload(ActionItem.task))
            .where(ActionItem.id == action_item_id)
        )
        return res.scalar_one_or_none()
