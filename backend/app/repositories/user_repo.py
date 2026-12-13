from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User


class UserRepository:
    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        res = await db.execute(select(User).where(User.email == email))
        return res.scalar_one_or_none()

    async def get_by_id(self, db: AsyncSession, user_id: int) -> User | None:
        res = await db.execute(select(User).where(User.id == user_id))
        return res.scalar_one_or_none()

    async def list_all(self, db: AsyncSession) -> list[User]:
        res = await db.execute(select(User).order_by(User.id.asc()))
        return list(res.scalars().all())

    async def create(
        self, db: AsyncSession, email: str, full_name: str, hashed_password: str, role: str
    ) -> User:
        user = User(
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
            role=role,
        )
        db.add(user)
        await db.flush()
        return user
