"""Found internships listing."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..deps import get_current_user
from ..models import Internship, User
from ..schemas import InternshipOut

router = APIRouter(prefix="/api/internships", tags=["internships"])


@router.get("", response_model=list[InternshipOut])
async def list_internships(
    status: str | None = None,
    site: str | None = None,
    run_id: int | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    stmt = select(Internship).where(Internship.user_id == user.id)
    if status:
        stmt = stmt.where(Internship.status == status)
    if site:
        stmt = stmt.where(Internship.site == site)
    if run_id:
        stmt = stmt.where(Internship.run_id == run_id)
    stmt = stmt.order_by(Internship.id.desc())
    result = await session.execute(stmt)
    return [InternshipOut.model_validate(i) for i in result.scalars().all()]
