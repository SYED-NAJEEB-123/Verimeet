from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.task import Task


class TaskRepository:
    async def list_tasks(
        self,
        db: AsyncSession,
        status: str | None = None,
        owner: str | None = None,
        zombie_only: bool = False,
    ) -> list[Task]:
        stmt = select(Task).order_by(Task.is_zombie.desc(), Task.created_at.desc())
        if status:
            stmt = stmt.where(Task.status == status)
        if owner:
            stmt = stmt.where(Task.owner_name.ilike(f"%{owner}%"))
        if zombie_only:
            stmt = stmt.where(Task.is_zombie.is_(True))
        return list((await db.execute(stmt)).scalars().all())

    async def get_by_id(self, db: AsyncSession, task_id: int) -> Task | None:
        res = await db.execute(select(Task).where(Task.id == task_id))
        return res.scalar_one_or_none()
