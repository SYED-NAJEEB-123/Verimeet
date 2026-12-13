from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["search"])


@router.get("")
async def search_meetings(
    q: str = Query(""),
    owner: str | None = Query(None),
    status: str | None = Query(None),
    tag: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await SearchService().search(
        db=db,
        q=q,
        owner=owner,
        status=status,
        tag=tag,
        date_from=date_from,
        date_to=date_to,
    )
