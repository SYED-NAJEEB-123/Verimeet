from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.decision import Decision, DecisionFlag


class DecisionRepository:
    async def get_by_id(self, db: AsyncSession, decision_id: int) -> Decision | None:
        stmt = (
            select(Decision)
            .options(
                selectinload(Decision.meeting),
                selectinload(Decision.stance_tags),
                selectinload(Decision.objections),
                selectinload(Decision.flags),
            )
            .where(Decision.id == decision_id)
        )
        res = await db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_drift_flags(self, db: AsyncSession) -> list[DecisionFlag]:
        stmt = (
            select(DecisionFlag)
            .options(
                selectinload(DecisionFlag.decision).selectinload(Decision.meeting),
                selectinload(DecisionFlag.prior_decision).selectinload(Decision.meeting),
            )
            .order_by(DecisionFlag.created_at.desc())
        )
        return list((await db.execute(stmt)).scalars().all())

    async def list_decisions_at_risk(self, db: AsyncSession) -> list[Decision]:
        stmt = (
            select(Decision)
            .options(
                selectinload(Decision.meeting),
                selectinload(Decision.objections),
                selectinload(Decision.stance_tags),
                selectinload(Decision.flags),
            )
            .where(Decision.consensus_label.in_(["FALSE_CONSENSUS", "CONTESTED"]))
            .order_by(Decision.consensus_score.asc())
        )
        return list((await db.execute(stmt)).scalars().all())
